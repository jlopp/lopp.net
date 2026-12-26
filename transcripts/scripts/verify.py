#!/usr/bin/env python3
"""Verify that a formatted transcript directory matches a pristine original directory
in file set, word sequence, non-whitespace characters, encoding, and line endings."""

import argparse
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg_v3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orig", required=True, help="Pristine original transcripts directory")
    ap.add_argument("--cur", required=True, help="Formatted transcripts directory")
    args = ap.parse_args()

    orig_files = sorted(glob.glob(os.path.join(args.orig, "**", "*.txt"), recursive=True))
    cur_files = sorted(glob.glob(os.path.join(args.cur, "**", "*.txt"), recursive=True))
    orig_rels = {os.path.relpath(p, args.orig) for p in orig_files}
    cur_rels = {os.path.relpath(p, args.cur) for p in cur_files}
    if orig_rels != cur_rels:
        print(f"FAIL: file sets differ! missing={orig_rels - cur_rels} extra={cur_rels - orig_rels}")
        sys.exit(1)

    failures = []
    for op in orig_files:
        rel = os.path.relpath(op, args.orig)
        cp = os.path.join(args.cur, rel)
        t0, enc0, crlf0, ends0 = seg_v3.read_raw(op)
        try:
            t1, enc1, crlf1, ends1 = seg_v3.read_raw(cp)
        except Exception as e:
            failures.append((rel, f"decode error {e}"))
            continue
        if t0.split() != t1.split():
            failures.append((rel, "word sequence changed"))
        if re.sub(r"\s+", "", t0) != re.sub(r"\s+", "", t1):
            failures.append((rel, "non-whitespace characters changed"))
        if (enc0, crlf0, ends0) != (enc1, crlf1, ends1):
            failures.append((rel, f"encoding/eol changed {(enc0, crlf0, ends0)} -> {(enc1, crlf1, ends1)}"))

    if failures:
        print(f"FAIL ({len(failures)} files):")
        for r, w in failures[:20]:
            print(" ", r, w)
        sys.exit(1)
    print(f"PASS: all {len(orig_files)} files preserve exact words, characters, encoding, and line endings.")


if __name__ == "__main__":
    main()
