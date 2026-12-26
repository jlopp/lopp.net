#!/usr/bin/env python3
"""Lossless segmentation v3 with syntactically natural break positions.

Principles:
- Never slice at fixed word counts or arbitrary hard-wrap column line breaks.
- Continuous text blocks are joined and split ONLY on genuine sentence boundaries
  (verified against abbreviations/initials) or, for long (>48w) run-ons, at clause
  punctuation (`,` `;` `—` `–`). Extremely long comma-less run-ons stay whole rather
  than being cut mid-clause.
- Hard turn boundaries are respected: standalone headings, `Name:` speaker labels
  (dynamic per-file detection), YouTube `>>` speaker markers, and subtitle `- ` lines
  when the file has subtitle-style `- ` turn prefixes.
"""

import re
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg as base_seg
import seg_v2

read_raw = base_seg.read_raw
encode_out = base_seg.encode_out

ELLIPSIS_RE = re.compile(r'(\.\.\.|…)["\')\]”’]*$')

HANGING_PREV_LAST = {
    "a", "an", "the", "of", "to", "in", "on", "at", "for", "with", "by", "from", "into", "onto",
    "upon", "about", "and", "or", "nor", "so", "yet", "but", "that", "which", "who", "whom", "whose",
    "because", "as", "if", "than", "when", "while", "since", "though", "although", "whether", "unless",
    "am", "is", "are", "was", "were", "be", "been", "being", "have", "has", "had", "do", "does", "did",
    "will", "would", "shall", "should", "can", "could", "may", "might", "must",
    "its", "their", "his", "her", "my", "our", "your", "this", "these", "those",
}

# Words that, when LOWERCASE at the start of a candidate unit, indicate mid-sentence continuation
# even when the previous unit ended with punctuation or a comma.
# NOTE: "and", "but", "so" are intentionally ALLOWED — spoken discourse routinely begins a new
# sentence/thought with them, especially on unpunctuated caption transcripts.
CONTINUATION_LOWER_START = {
    "which", "whom", "whose", "because", "if", "than", "though", "although",
    "while", "unless", "to", "of", "in", "on", "for", "with", "at", "by", "from", "into", "or",
}


def is_sent_end(s):
    t = s.rstrip()
    if not t:
        return False
    if t.endswith((".", "?", "!")) or re.search(r'[.!?]["\')\]”’]+$', t):
        m = re.search(r'([A-Za-z.]+)[.!?]+["\')\]”’]*$', t)
        if m:
            core = m.group(1).lower().rstrip(".")
            if core in base_seg.ABBR:
                return False
            if re.fullmatch(r"[a-zA-Z]", core):
                return False
        return True
    return bool(ELLIPSIS_RE.search(t))


def _norm(s):
    return re.sub(r"\s+", " ", s).strip()


def _split_inline_arrows(text):
    """Split text before each '>>' marker losslessly (join with single space)."""
    out = []
    pos = 0
    for m in re.finditer(r">>", text):
        a, _ = m.span()
        if a <= pos:
            continue
        before = text[pos:a].strip()
        if before:
            out.append(before)
        pos = a
    rest = text[pos:].strip()
    if rest:
        out.append(rest)
    return [_norm(x) for x in out if x]


def _split_clause_punct(sent, max_w=52, target_w=34):
    """Split a long sentence at clause punctuation ONLY (never mid-clause)."""
    ws = sent.split()
    if len(ws) <= max_w:
        return [sent]
    raw_subs = re.split(r'(?<=[,;:,\u2014\u2013])\s+', sent)
    pieces = []
    cur = []
    for sp in raw_subs:
        if not sp:
            continue
        if cur and len((" ".join(cur) + " " + sp).split()) > target_w:
            pieces.append(" ".join(cur).strip())
            cur = [sp]
        else:
            cur.append(sp)
    if cur:
        pieces.append(" ".join(cur).strip())
    if len(pieces) >= 2 and len(pieces[-1].split()) < 8 and len((pieces[-2] + " " + pieces[-1]).split()) <= max_w + 6:
        pieces[-2] = pieces[-2] + " " + pieces[-1]
        pieces.pop()
    # If splitting at punctuation produced 1 giant piece (> 95 words) with internal conjunctions,
    # split ONLY before coordinating conjunctions at natural boundaries.
    out = []
    for pc in pieces:
        if len(pc.split()) > 95:
            sub = re.split(r'\s+(?=(?:and|but|so|because)\s+(?:I|we|you|it|they|there|this|that|if)\b)', pc)
            sub = [x.strip() for x in sub if x.strip()]
            # Pack into ~35-50w chunks
            cb = []
            cw = 0
            for s2 in sub:
                w2 = len(s2.split())
                if cb and cw >= 26 and cw + w2 > 46:
                    out.append(" ".join(cb).strip())
                    cb, cw = [], 0
                cb.append(s2)
                cw += w2
            if cb:
                out.append(" ".join(cb).strip())
        else:
            out.append(pc)
    return out


def compute_breakable_before(units, labels, explicit, is_h, sent_end, arrow_cue, i, strict=True):
    """Can a paragraph OR speaker turn cleanly START at unit i?"""
    n = len(units)
    if i <= 0 or i >= n:
        return False
    if is_h[i] or is_h[i - 1] or arrow_cue[i] or explicit[i]:
        return True
    s = units[i].strip()
    if s.startswith("- "):
        return True

    prev = units[i - 1].strip()
    prev_clean = prev.rstrip('"\'\u201d\u2019)] ')
    prev_last_m = re.search(r"([A-Za-z0-9'-]+)$", prev_clean)
    prev_last = prev_last_m.group(1).lower() if prev_last_m else ""

    if prev_last in HANGING_PREV_LAST:
        return False

    s_clean = re.sub(r'^[\s"\'\u201c\u2018\'\(\[\u2014\u2013\-]+', "", s)
    first_tok = s_clean.split(" ")[0] if s_clean else ""
    alpha = re.sub(r"[^A-Za-z]", "", first_tok)

    if strict:
        # Primary breaks: clean capitalized/new-sentence starts (or "I" / numbers), never lowercase mid-clause.
        if not alpha:
            return bool(first_tok[:1].isdigit())
        if alpha.lower() == "i" and len(alpha) == 1:
            return True
        return alpha[0].isupper()

    # Relaxed fallback (only used to split over-long unpunctuated stretches): allow discourse connectors
    # or content words at non-hanging boundaries, reject tight subordinate attachments.
    if alpha and alpha[0].islower() and alpha.lower() in CONTINUATION_LOWER_START:
        return False
    return True


def split_units_for_text(raw_text):
    label_re, extra_names = seg_v2.build_file_label_regex(raw_text)
    lines = raw_text.split("\n")
    n = len(lines)

    # Segment list: (text, kind) where kind in {'heading', 'label', 'speech'}
    segs = []
    buf = []

    def flush_buf():
        nonlocal buf
        if not buf:
            return
        text = _norm(" ".join(buf))
        buf = []
        if text:
            _push_speech_text(text)

    def _push_speech_text(text):
        # 1) split by inline explicit labels (keep label on following part)
        parts = []
        last = 0
        for lm in label_re.finditer(text):
            if lm.start() > last:
                pre = text[last:lm.start()].strip()
                if pre:
                    parts.append(pre)
            last = lm.start()
        tail = text[last:].strip()
        if tail:
            parts.append(tail)
        for pt in parts:
            # 2) split before '>>' markers
            for ap in _split_inline_arrows(pt):
                # 3) split on genuine sentence boundaries
                sents = base_seg.split_sentences_in_norm(ap)
                for s in sents:
                    s = _norm(s)
                    if not s:
                        continue
                    # If this piece ends mid-sentence (tail of block without terminal period),
                    # keep it whole UNLESS > max_w and we have clause punctuation.
                    for sp in _split_clause_punct(s):
                        segs.append((_norm(sp), "speech"))

    # Detect if file is subtitle-dash style (many original lines starting with '- ')
    dash_lines = sum(1 for l in lines if l.strip().startswith("- "))
    is_dash_file = dash_lines >= 8 and dash_lines >= 0.08 * max(1, sum(1 for l in lines if l.strip()))

    for i, l in enumerate(lines):
        s = l.strip()
        if not s:
            flush_buf()
            continue
        # Standalone label-only line like "Jameson:"
        if label_re.fullmatch(s.rstrip()) or (s.endswith(":") and label_re.match(s + " ")):
            flush_buf()
            segs.append((_norm(s), "label"))
            continue
        has_label = bool(label_re.match(s))
        if has_label and buf:
            flush_buf()
        prev_blank = (i == 0 or not lines[i - 1].strip())
        next_blank = (i + 1 == n or not lines[i + 1].strip())
        next_lbl = (i + 1 < n and bool(label_re.match(lines[i + 1].lstrip())))

        if not has_label and base_seg.is_standalone_heading_line(s) and prev_blank and (next_blank or next_lbl):
            flush_buf()
            segs.append((_norm(s), "heading"))
            continue
        if not has_label and prev_blank and next_lbl and 1 <= len(s.split()) <= 10 and len(s) <= 70 and not s.startswith("- "):
            words = [w for w in s.split() if w[0].isalpha()]
            if words:
                cap_r = sum(1 for w in words if w[0].isupper()) / len(words)
                if cap_r >= 0.6 or len(words) == 1:
                    flush_buf()
                    segs.append((_norm(s), "heading"))
                    continue

        if is_dash_file and s.startswith("- ") and buf:
            flush_buf()
        buf.append(s)
    flush_buf()

    # Merge label-only segments into the next unit so label stays attached to its turn start
    merged = []
    merged_kind = []
    i = 0
    while i < len(segs):
        txt, kind = segs[i]
        if kind == "label" and i + 1 < len(segs):
            merged.append(txt + " " + segs[i + 1][0])
            merged_kind.append("speech")
            i += 2
        elif kind == "label":
            merged.append(txt)
            merged_kind.append("speech")
            i += 1
        else:
            merged.append(txt)
            merged_kind.append(kind)
            i += 1

    orig_nows = re.sub(r"\s+", "", raw_text)
    new_nows = re.sub(r"\s+", "", "".join(merged))
    assert orig_nows == new_nows, "Non-whitespace invariant violated in seg_v3!"
    assert raw_text.split() == " ".join(merged).split(), "Word sequence changed in seg_v3!"

    labels = []
    cur_lbl = None
    explicit = []
    arrow_cue = []
    heading_flags = []
    sent_end_flags = []
    for u, kind in zip(merged, merged_kind):
        m = label_re.match(u)
        if m:
            cur_lbl = m.group(1)
            explicit.append(True)
        else:
            explicit.append(False)
        labels.append(cur_lbl)
        arrow_cue.append(u.lstrip().startswith(">>"))
        heading_flags.append(kind == "heading")
        sent_end_flags.append(is_sent_end(u) or u.rstrip().endswith("..."))

    non_break = [False] + [
        compute_breakable_before(merged, labels, explicit, heading_flags, sent_end_flags, arrow_cue, i, strict=True)
        for i in range(1, len(merged))
    ]
    non_break[0] = True
    non_break_relax = [False] + [
        compute_breakable_before(merged, labels, explicit, heading_flags, sent_end_flags, arrow_cue, i, strict=False)
        for i in range(1, len(merged))
    ]
    non_break_relax[0] = True

    return merged, explicit, labels, label_re, extra_names, heading_flags, sent_end_flags, arrow_cue, non_break, non_break_relax
