#!/usr/bin/env python3
"""Run Pipeline v4 paragraphing + speaker-turn separation on transcript .txt files.

Examples:
  # Re-run in place on all transcripts/ in the repo (reads current repo files):
  python3 run.py

  # Re-run from a pristine snapshot directory into the repo:
  python3 run.py --src /path/to/pristine/transcripts

  # Test on 5 files into a scratch output folder (leaves repo untouched):
  python3 run.py --limit 5 --out /tmp/test_paragraphs

Requires VENICE_API_KEY (or LLM_API_KEY) in the environment.
Guarantees exact word sequence and non-whitespace character identity.
"""

import argparse
import concurrent.futures
import glob
import hashlib
import json
import os
import re
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import api_clean
import seg_v3
import pipeline_v4

# This script lives in <repo>/transcripts/scripts/run.py
def default_repo_transcripts():
    candidate = os.path.abspath(os.path.join(HERE, ".."))
    if os.path.isdir(candidate):
        return candidate
    return os.path.join(os.getcwd(), "transcripts")


LOG_LOCK = threading.Lock()


def log_msg(msg, prog_path=None):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    with LOG_LOCK:
        print(line, flush=True)
        if prog_path:
            with open(prog_path, "a", encoding="utf-8") as f:
                f.write(line + "\n")


def rate_restorer(stop_evt):
    while not stop_evt.wait(20.0):
        cur = api_clean.GLOBAL_RL.rps
        if cur < 14.0:
            api_clean.GLOBAL_RL.set_rps(min(14.0, cur + 1.0))


def process_one(rel_path, src_dir, out_dir, outer_attempts=4, workers=10):
    orig_path = os.path.join(src_dir, rel_path)
    dest_path = os.path.join(out_dir, rel_path)
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)

    t, enc, had_crlf, ends_nl = seg_v3.read_raw(orig_path)
    last_exc = None
    for att in range(1, outer_attempts + 1):
        try:
            t0 = time.time()
            u, ex, lb, lr, en, hf, sef, ac, nb, nbr = seg_v3.split_units_for_text(t)
            paras, stats, *_ = pipeline_v4.run_pipeline_v4(u, ex, lb, hf, sef, ac, nb, nbr, workers=workers)

            out_norm = "\n\n".join(paras)
            if out_norm.split() != t.split():
                raise RuntimeError("Word sequence invariant violated!")
            if re.sub(r"\s+", "", out_norm) != re.sub(r"\s+", "", t):
                raise RuntimeError("Non-whitespace character invariant violated!")

            out_bytes = seg_v3.encode_out(out_norm + ("\n" if ends_nl else ""), enc, had_crlf)
            tmp_path = dest_path + f".tmp_{os.getpid()}"
            with open(tmp_path, "wb") as f:
                f.write(out_bytes)
            os.replace(tmp_path, dest_path)

            return {"rel": rel_path, "ok": True, "stats": stats, "wall_s": round(time.time() - t0, 1)}
        except Exception as e:
            last_exc = e
            if isinstance(e, (FileNotFoundError, AssertionError)) and "invariant" not in str(e).lower():
                break
            time.sleep(min(30.0, 4.0 * (2 ** (att - 1))))

    return {"rel": rel_path, "ok": False, "error": f"{type(last_exc).__name__}: {last_exc}"}


def main():
    ap = argparse.ArgumentParser(description="Paragraph & speaker-separate transcripts losslessly.")
    ap.add_argument("--src", default=None, help="Source directory containing transcripts (default: repo transcripts/)")
    ap.add_argument("--out", default=None, help="Output directory (default: same as --src, i.e. in-place)")
    ap.add_argument("--limit", type=int, default=0, help="Only process first N files (for testing)")
    ap.add_argument("--workers", type=int, default=6, help="Number of files to process concurrently (default: 6)")
    args = ap.parse_args()

    if not (os.environ.get("VENICE_API_KEY") or os.environ.get("LLM_API_KEY")):
        sys.exit("ERROR: Set VENICE_API_KEY (or LLM_API_KEY) in your environment first.")

    src_dir = os.path.abspath(args.src) if args.src else default_repo_transcripts()
    out_dir = os.path.abspath(args.out) if args.out else src_dir

    files = sorted(
        os.path.relpath(p, src_dir)
        for p in glob.glob(os.path.join(src_dir, "**", "*.txt"), recursive=True)
    )
    if args.limit > 0:
        files = files[:args.limit]

    # Resume support when doing in-place batch runs via JSONL sidecar (only used if IN_PLACE_RESUME=1)
    prog_path = os.path.join(out_dir, "_paragraph_pass_progress.log")
    log_msg(f"START paragraph pass: src={src_dir} out={out_dir} files={len(files)}", prog_path)

    stop_evt = threading.Event()
    restorer = threading.Thread(target=rate_restorer, args=(stop_evt,), daemon=True)
    restorer.start()

    t_start = time.time()
    ok_count = 0
    fail_count = 0
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(process_one, rel, src_dir, out_dir): rel for rel in files}
            for fut in concurrent.futures.as_completed(futs):
                rec = fut.result()
                if rec.get("ok"):
                    ok_count += 1
                    st = rec["stats"]
                    el = time.time() - t_start
                    eta_min = (len(files) - ok_count - fail_count) / max(ok_count / max(el, 1), 1e-6) / 60.0
                    log_msg(
                        f"OK [{ok_count + fail_count}/{len(files)}] {rec['rel']} | "
                        f"w={st['words']} paras={st['paras']} turns={st['turns']} p50={st['pw_p50']}w "
                        f"max={st['pw_max']}w | elapsed={el/60:.1f}m eta={eta_min:.1f}m",
                        prog_path,
                    )
                else:
                    fail_count += 1
                    log_msg(f"FAIL {rec['rel']}: {rec['error']}", prog_path)
    finally:
        stop_evt.set()

    st_api = api_clean.get_stats()
    log_msg(f"DONE ok={ok_count} fail={fail_count} api_cost=${st_api.get('cost_usd', 0):.2f} 429s={st_api.get('retries_429', 0)}", prog_path)
    if fail_count:
        sys.exit(1)


if __name__ == "__main__":
    main()
