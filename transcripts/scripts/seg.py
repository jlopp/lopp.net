"""Deterministic, lossless unit segmentation for paragraph break selection.

Invariant: for any file text t and units u = split_units(t),
re.sub(r"\\s+", "", "".join(u)) == re.sub(r"\\s+", "", t)
(100% non-whitespace character identity; only whitespace is ever changed).
"""

import re

ABBR = {
    "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st", "vs", "etc", "e.g", "i.e", "eg", "ie",
    "u.s", "u.k", "u.n", "inc", "ltd", "corp", "co", "no", "nos", "fig", "vol", "pp", "ed", "approx",
    "dept", "est", "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec",
}

LABEL_NAMES = (
    "Speaker 1", "Speaker 2", "Speaker 3", "Speaker 4",
    "Jameson", "Knut", "Luke",
    "Nate Hagens", "Jeff Lerner", "Jameson Lopp", "Daniel Zeiss",
)
LABEL_RE = re.compile(
    r"(?<!\S)(" + "|".join(re.escape(n) for n in LABEL_NAMES) + r"):(?=\s)"
)
LABEL_ONLY_RE = re.compile(
    r"^(?:" + "|".join(re.escape(n) for n in LABEL_NAMES) + r"):$"
)

BOUNDARY_RE = re.compile(r'[.!?]+["\')\]]?\s+(?=["\(\[]?[A-Z0-9"\'“-])')
CLAUSE_RE = re.compile(r"(?<=[,;—–])\s+")


def read_raw(path):
    b = open(path, "rb").read()
    if b.startswith(b"\xff\xfe") or b.startswith(b"\xfe\xff"):
        t = b.decode("utf-16")
        enc = "utf-16"
    else:
        t = b.decode("utf-8")
        enc = "utf-8"
    had_crlf = "\r\n" in t
    t = t.replace("\r\n", "\n").replace("\r", "\n")
    ends_nl = t.endswith("\n")
    return t, enc, had_crlf, ends_nl


def encode_out(out_text, enc, had_crlf):
    if had_crlf:
        out_text = out_text.replace("\n", "\r\n")
    if enc == "utf-16":
        return b"\xff\xfe" + out_text.encode("utf-16-le")
    return out_text.encode("utf-8")


def is_standalone_heading_line(s):
    s = s.strip()
    if not s:
        return False
    if "♪" in s and len(s) <= 80:
        return True
    words = s.split()
    if not (2 <= len(words) <= 12):
        return False
    if s[-1] in ".!?,":
        return False
    if s[0].islower():
        return False
    alpha_words = [w for w in words if w[0].isalpha()]
    if not alpha_words:
        return False
    cap_ratio = sum(1 for w in alpha_words if w[0].isupper()) / len(alpha_words)
    return cap_ratio >= 0.7 and ":" not in s


def split_sentences_in_norm(norm):
    sents = []
    prev = 0
    for m in BOUNDARY_RE.finditer(norm):
        # m.start() is index of first '.', '!', or '?' in the boundary run.
        # Find end of non-whitespace run starting at m.start() to include trailing punctuation/quotes.
        e = m.start()
        while e < len(norm) and not norm[e].isspace():
            e += 1
        seg_to_punct = norm[prev:e]
        sp = seg_to_punct.rfind(" ")
        tok = seg_to_punct[sp + 1:] if sp >= 0 else seg_to_punct
        last_tok = tok.rstrip("\"')]}")
        clean_tok = last_tok.rstrip(".!?").lower()

        next_word_end = norm.find(" ", e)
        next_word = norm[e:next_word_end if next_word_end != -1 else len(norm)]

        # Initial like "J. Lopp" -> don't split before a capitalized word
        if last_tok.endswith(".") and re.fullmatch(r"[A-Z]\.", last_tok):
            if next_word[:1].isupper() and len(next_word) > 1:
                continue
        if clean_tok in ABBR:
            continue
        seg = norm[prev:e].strip()
        if seg:
            sents.append(seg)
        prev = e
    tail = norm[prev:].strip()
    if tail:
        sents.append(tail)
    return sents


def split_long_piece(p, max_w=56, target_w=38):
    ws = p.split()
    if len(ws) <= max_w:
        return [p]
    subs = []
    cur = ""
    for part in CLAUSE_RE.split(p):
        if cur and len((cur + " " + part).split()) > target_w:
            subs.append(cur.strip())
            cur = part
        else:
            cur = (cur + " " + part).strip() if cur else part
    if cur.strip():
        subs.append(cur.strip())
    if len(subs) >= 2 and len(subs[-1].split()) < 10 and len((subs[-2] + " " + subs[-1]).split()) <= max_w + 8:
        subs[-2] = subs[-2] + " " + subs[-1]
        subs.pop()
    final_subs = []
    for s in subs:
        sw = s.split()
        if len(sw) > max_w + 10:
            for i in range(0, len(sw), 35):
                chunk = sw[i:i + 35]
                if i > 0 and len(chunk) < 8 and final_subs:
                    final_subs[-1] = final_subs[-1] + " " + " ".join(chunk)
                else:
                    final_subs.append(" ".join(chunk))
        else:
            final_subs.append(s)
    return final_subs


def split_units(raw_text):
    lines = raw_text.split("\n")
    n = len(lines)
    segments = []  # (text, kind)
    cur = []

    def flush_cur():
        if cur:
            txt = " ".join(x.strip() for x in cur if x.strip()).strip()
            if txt:
                segments.append((txt, "speech"))
            cur.clear()

    for i, l in enumerate(lines):
        s = l.strip()
        if not s:
            flush_cur()
            continue
        if any(s == nm + ":" for nm in LABEL_NAMES):
            flush_cur()
            segments.append((s, "label"))
            continue
        prev_blank = (i == 0 or not lines[i - 1].strip())
        next_blank = (i + 1 == n or not lines[i + 1].strip())
        next_spk_label = (i + 1 < n and any(lines[i + 1].lstrip().startswith(nm + ":") for nm in LABEL_NAMES))
        if is_standalone_heading_line(s) and prev_blank and (next_blank or next_spk_label):
            flush_cur()
            segments.append((s, "heading"))
            continue
        # Subtitle turn marker: original line starts with '- '
        if s.startswith("- ") and cur:
            flush_cur()
        cur.append(s)
    flush_cur()

    out = []
    for txt, kind in segments:
        norm = re.sub(r"\s+", " ", txt).strip()
        if kind != "speech":
            out.append((norm, kind))
            continue

        # Split by explicit inline speaker labels first (keeping label with its turn)
        parts = []
        last = 0
        for lm in LABEL_RE.finditer(norm):
            if lm.start() > last:
                parts.append(norm[last:lm.start()])
            last = lm.start()
        parts.append(norm[last:])
        parts = [p.strip() for p in parts if p.strip()]

        for p in parts:
            for s in split_sentences_in_norm(p):
                # Split at inline " - " after sentence punctuation (keep '-' char in next piece)
                sub_p = []
                st = 0
                for m in re.finditer(r"\s+-\s+(?=\S)", s):
                    bi = m.start() - 1
                    while bi >= 0 and s[bi].isspace():
                        bi -= 1
                    bc = s[bi] if bi >= 0 else ""
                    h_idx = s.find("-", m.start())
                    if bc in ".!?" and h_idx >= 0 and h_idx > st:
                        sub_p.append(s[st:m.start()])
                        st = h_idx
                sub_p.append(s[st:])
                for sp in sub_p:
                    sp = sp.strip()
                    if not sp:
                        continue
                    for lp in split_long_piece(sp):
                        out.append((lp, "speech"))

    # Merge label-only units into the next unit so a speaker label never stands alone
    merged = []
    i = 0
    while i < len(out):
        txt, kind = out[i]
        if kind == "label" and i + 1 < len(out):
            merged.append(txt + " " + out[i + 1][0])
            i += 2
        else:
            merged.append(txt)
            i += 1

    orig_nows = re.sub(r"\s+", "", raw_text)
    new_nows = re.sub(r"\s+", "", "".join(merged))
    assert orig_nows == new_nows, f"Non-whitespace mismatch! len {len(orig_nows)} vs {len(new_nows)}"
    return merged


if __name__ == "__main__":
    import glob, time, statistics
    t0 = time.time()
    files = sorted(glob.glob("/home/jameson/code/lopp.net/transcripts/**/*.txt", recursive=True))
    tot_u = 0
    lens = []
    for f in files:
        raw, _, _, _ = read_raw(f)
        u = split_units(raw)
        tot_u += len(u)
        for x in u:
            lens.append(len(x.split()))
    lens.sort()
    print(f"OK on {len(files)} files in {time.time()-t0:.2f}s. Total units={tot_u}, mean={statistics.mean(lens):.1f}w, p50={lens[len(lens)//2]}w, p99={lens[int(len(lens)*0.99)]}w, max={lens[-1]}w")

    for f in [
        "/home/jameson/code/lopp.net/transcripts/interviews/Bitcoin_Infinity_Show-136_Future_of_Bitcoin_Security.txt",
        "/home/jameson/code/lopp.net/transcripts/interviews/Robin_Seyr-Bitcoin_Core_vs_Knots.txt",
        "/home/jameson/code/lopp.net/transcripts/podcasts/What_Bitcoin_Did_609.txt",
    ]:
        raw, _, _, _ = read_raw(f)
        u = split_units(raw)
        print("\n---", f, "first 20 units ---")
        for i, x in enumerate(u[:20]):
            print(f"  [{i}] {x}")
