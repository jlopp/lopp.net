#!/usr/bin/env python3
"""Per-file segmentation with dynamic speaker-label support.

Preserves 100% of non-whitespace characters and exact word sequence:
only whitespace positions may change during reassembly.
"""

import re
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg as base_seg

ABBR = base_seg.ABBR
is_standalone_heading_line = base_seg.is_standalone_heading_line
read_raw = base_seg.read_raw
encode_out = base_seg.encode_out

# Common English words that can start a "Word: something" line without being a person's name
NON_NAME_WORDS = {
    "a", "an", "the", "this", "that", "it", "so", "and", "but", "if", "when", "in", "on", "for", "to",
    "what", "why", "how", "you", "i", "we", "they", "he", "she", "my", "our", "one", "two", "three",
    "there", "here", "all", "any", "some", "no", "yes", "well", "okay", "ok", "right", "first", "second",
    "now", "then", "because", "like", "as", "at", "with", "from", "of", "bottom", "worst-case", "major",
    "question", "answer", "note", "note:", "ps", "p.s", "crypto", "bitcoin", "btc", "lightning",
    "thing", "things", "way", "ways", "point", "points", "problem", "problems", "reason", "reasons",
    "idea", "fact", "truth", "reality", "key", "main", "big", "good", "bad", "real", "hard", "simple",
    "short", "long", "best", "next", "other", "another", "little", "common", "most", "more", "less",
    "very", "just", "also", "even", "still", "actually", "basically", "literally", "honestly",
    "look", "see", "think", "know", "say", "said", "let", "let's", "here's", "there's", "it's",
    "that's", "don't", "do", "does", "did", "is", "are", "was", "were", "be", "been", "have", "has",
    "had", "will", "would", "can", "could", "should", "may", "might", "must", "part", "example",
    "case", "sense", "mean", "means", "matter", "fact", "end", "start", "beginning", "step",
    "takeaway", "summary", "issue", "issues", "number", "kind", "sort", "type", "types", "piece",
    "bit", "lot", "bunch", "couple", "few", "many", "much", "enough", "whole", "entire", "same",
    "different", "important", "interesting", "crazy", "funny", "true", "sure", "certainly", "definitely",
}

GENERIC_LABEL_RE = re.compile(
    r"(?<!\S)(Speaker\s+\d+|Host|Guest|Interviewer|Moderator|Jameson(?:\s+Lopp)?|Knut|Luke|Nate\s+Hagens|Jeff\s+Lerner|Daniel\s+Zeiss|Preston\s+Pysh|Trevor\s+Burrus):(?=\s)"
)


def build_file_label_regex(raw_text):
    """Build a file-specific speaker-label regex.
    - Always accept 'Speaker N:' / 'Host:' / 'Jameson:' style known labels and Speaker N labels.
    - Dynamically detect other proper-name prefixes that appear at the START of >=2 lines in the file
      (or >=3 times inline+line-start), filtering out ordinary sentence-initial words.
    """
    extra_names = set()
    counts = {}
    for line in raw_text.split("\n"):
        s = line.strip()
        m = re.match(r"^([A-Z][A-Za-z0-9_'-]{1,20}(?:\s+[A-Z][A-Za-z0-9_'-]{1,20}){0,2}):\s+", s)
        if m:
            nm = m.group(1)
            parts = nm.split()
            if parts[0].lower() in NON_NAME_WORDS:
                continue
            # Avoid "Introduction" or chapter-title-like prefixes? A 1-word label repeated >=2 times is fine if capitalized name-like
            counts[nm] = counts.get(nm, 0) + 1
    for nm, c in counts.items():
        if c >= 2:
            # Must not end with '.' inside words (e.g. "U.S.") — basic sanity
            extra_names.add(nm)

    known = [
        r"Speaker\s+\d+",
        r"Host",
        r"Guest",
        r"Interviewer",
        r"Moderator",
        r"Jameson(?:\s+Lopp)?",
        r"Knut",
        r"Luke",
        r"Nate\s+Hagens",
        r"Jeff\s+Lerner",
        r"Daniel\s+Zeiss",
        r"Preston\s+Pysh",
        r"Trevor\s+Burrus",
    ]
    alts = sorted(known + [re.escape(x) for x in extra_names], key=lambda x: -len(x))
    pattern = r"(?<!\S)(" + "|".join(alts) + r"):(?=\s)"
    return re.compile(pattern), sorted(extra_names)


def unit_label(u, label_re):
    m = label_re.match(u)
    if m:
        return m.group(1)
    return None


def split_units_for_text(raw_text):
    label_re, extra_names = build_file_label_regex(raw_text)
    # Use base segmentation's original standalone heading detector (before any monkeypatches)
    _orig_hdg_fn = base_seg.is_standalone_heading_line

    lines = raw_text.split("\n")
    n = len(lines)
    segments = []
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
        if label_re.fullmatch(s.rstrip()) or (s.endswith(":") and label_re.match(s + " ")):
            flush_cur()
            segments.append((s, "label"))
            continue
        # If line starts with an explicit label, flush previous accumulation so label stays at unit start.
        # Never treat a line beginning with `Name:` as a heading — even short ones like `Jameson: Introduction`
        # are labeled speaker text/fragments (model decides whether to keep with adjacent units).
        has_label = bool(label_re.match(s))
        if has_label and cur:
            flush_cur()
        prev_blank = (i == 0 or not lines[i - 1].strip())
        next_blank = (i + 1 == n or not lines[i + 1].strip())
        next_lbl = (i + 1 < n and bool(label_re.match(lines[i + 1].lstrip())))
        next_s = lines[i + 1].strip() if i + 1 < n else ""
        next_is_short_title = bool(next_s) and (next_blank or next_lbl)
        if not has_label and base_seg.is_standalone_heading_line(s) and prev_blank and (next_blank or next_lbl):
            flush_cur()
            segments.append((s, "heading"))
            continue
        # Or a heading line immediately preceding a speaker-label line (e.g. 'Backups.\nLuke: ...' or 'Introduction to Casa\nKnut: ...')
        if not has_label and prev_blank and next_lbl and 1 <= len(s.split()) <= 10 and len(s) <= 70 and not s.startswith("- "):
            # Only if it looks title-ish (Title Case, or single capitalized word)
            words = [w for w in s.split() if w[0].isalpha()]
            if words:
                cap_r = sum(1 for w in words if w[0].isupper()) / len(words)
                if cap_r >= 0.6 or len(words) == 1:
                    flush_cur()
                    segments.append((s, "heading"))
                    continue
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

        # Split by explicit inline labels (keeping label attached to start of following turn piece)
        parts = []
        last = 0
        for lm in label_re.finditer(norm):
            if lm.start() > last:
                parts.append(norm[last:lm.start()])
            last = lm.start()
        parts.append(norm[last:])
        parts = [p.strip() for p in parts if p.strip()]

        for p in parts:
            for s in base_seg.split_sentences_in_norm(p):
                sub_p = []
                st = 0
                for m in re.finditer(r"\s+-\s+(?=\S)", s):
                    h_idx = s.find("-", m.start())
                    if h_idx > st:
                        # Splitting before '-' is 100% lossless under space-join ("..." + " " + "- ...").
                        sub_p.append(s[st:h_idx].strip())
                        st = h_idx
                sub_p.append(s[st:])
                for sp in sub_p:
                    sp = sp.strip()
                    if not sp:
                        continue
                    for lp in base_seg.split_long_piece(sp):
                        out.append((lp, "speech"))

    # Merge label-only units into the next unit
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
    assert orig_nows == new_nows, "Non-whitespace invariant violated in seg_v2!"
    assert raw_text.split() == " ".join(merged).split(), "Word sequence changed in seg_v2!"

    # Attach label metadata per unit
    labels = []
    cur_lbl = None
    for u in merged:
        m = label_re.match(u)
        if m:
            cur_lbl = m.group(1)
        labels.append(cur_lbl)
    explicit = [bool(label_re.match(u)) for u in merged]

    # Identify heading units explicitly (from kind == 'heading' metadata or standalone label-preceding title lines)
    heading_flags = [False] * len(merged)
    # Track which merged units came from kind == 'heading' by rebuilding alongside merge loop
    merged_with_kind = []
    i = 0
    while i < len(out):
        txt, kind = out[i]
        if kind == "label" and i + 1 < len(out):
            merged_with_kind.append((txt + " " + out[i + 1][0], "speech"))
            i += 2
        else:
            merged_with_kind.append((txt, kind))
            i += 1
    for i, (txt, kind) in enumerate(merged_with_kind):
        if kind == "heading":
            heading_flags[i] = True
    return merged, explicit, labels, label_re, extra_names, heading_flags
