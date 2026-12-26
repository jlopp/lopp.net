#!/usr/bin/env python3
"""Two-phase global speaker turn detection:
Phase 1: Discover a canonical speaker roster for the transcript (who are the distinct people speaking).
Phase 2: Slide overlapping windows over ALL units in parallel, labeling EVERY target unit with a tag
         from that fixed global roster. Aggregate votes per unit -> speaker-change boundaries.

Key properties:
- Every unit boundary can be a turn boundary (no blind spots).
- All windows share the same speaker identities ("A" = host, "B" = guest...), so votes align cleanly.
- Format cues (dash cue ratio, explicit label names) are computed deterministically in Python.
- Explicit speaker labels are passed as structured hints per unit and mapped to roster tags.
"""

import json
import re
import sys
import os
import concurrent.futures
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api_clean

SYS_ROSTER = """You identify the distinct PEOPLE speaking in a speech-to-text transcript.

You are given:
- <format_info>: deterministic stats on how often `Name:` prefixes or `- ` dash prefixes appear.
- <excerpt 1>, <excerpt 2>, ...: excerpts from different parts of the transcript.

Return ONLY a JSON object of this exact shape:
{
  "speakers": [
    {"tag": "A", "role": "role description here", "name": "", "desc": "brief description of this person's role in the transcript"},
    {"tag": "B", "role": "role description here", "name": "", "desc": "brief description of second person's role"}
  ],
  "is_mostly_monologue": true/false
}

Rules for building the speaker roster:
- Include each DISTINCT person who speaks regularly (hosts, co-hosts, guests, panelists, co-presenters). Include an "Audience / questioners" tag (last tag letter) if audience Q&A occurs.
- NEVER invent or hallucinate a person's name (do not assume any podcast host's name unless it literally appears in the excerpts). Set "name" to the person's name ONLY if stated in the excerpts or explicit `Name:` labels; otherwise leave "name": "" and describe their role in "role"/"desc" (e.g. "host/interviewer", "guest Jameson Lopp" only if Jameson is mentioned, "panelist", "co-presenter").
- In a standard interview: "A" = host/interviewer (whoever introduces the show or asks questions), "B" = guest/interviewee. If multiple co-hosts or guests speak regularly, add C, D...
- CO-PRESENTERS / PANEL DISCUSSIONS vs EVENT MC: If an MC or host introduces speakers and asks audience Q&A questions, give the MC their own tag (role "moderator/host"), and give EACH co-presenter who delivers talk sections their OWN distinct tag (role "co-presenter" or "panelist"), NOT all lumped under "guest". Distinguish co-presenters by content/focus described in excerpts (e.g. "covers economics/history section", "covers technical/multisig section", "handles Casa business/pricing section"). Do NOT merge two distinct named individuals (e.g. two different first names introduced on stage) into one tag.
- For labels like "Knut:" and "Luke:" alongside "Jameson:", keep Jameson as ONE tag ("B"), and give Knut and Luke separate tags ONLY if they clearly are two distinct co-hosts who speak independently (otherwise map co-hosts to one "host/co-host" tag if interchangeable, or separate tags C, D if clearly distinct speakers with long turns — prefer separate tags if they alternate with each other).
- On panels (3+ people talking), list moderator as "A" and panelists as "B", "C", "D" (e.g. Jameson = "B" when identifiable, others by affiliation/name if mentioned). Add an audience questioners tag at the end if audience Q&A happens.
- For solo presentations/talks/monologues (even with brief audience Q&A), list presenter as "A" (and audience questioners as "B" only if substantial Q&A exists).
- Do NOT create more than 6 speaker tags. Prefer fewer, broader, well-defined identities.
- "name" should be the exact short label used in `Name:` prefixes if present (e.g. "Jameson", "Knut", "Luke", "Speaker 1"), otherwise the person's short first name or role description ("" if unknown).
- Set "is_mostly_monologue": true if >80% of speech is one main speaker (a talk, presentation, solo podcast monologue, or lecture), false for interviews/panels/conversations.
- Output ONLY the JSON object."""


SYS_TAG_WIN = """You label EVERY segment inside <target> with the tag of the PERSON speaking it, using the fixed speaker roster.

Input:
- <roster>: fixed list of people with tags ("A", "B", "C"...), names/roles, and any explicit `Name:` label prefixes associated with them.
- <meta>: deterministic notes on transcript style (explicit `Name:` labels frequency, `- ` subtitle dash cues frequency, monologue vs dialogue).
- <ctx_before>: preceding segments `<S id="N" tag="X">...</S>` (context ONLY — tag="?" means not yet known; never output tags for these).
- <target>: segments `<S id="N">...</S>` to label. Return a tag for EVERY segment ID in <target>.
- <ctx_after>: following segments `<S id="N" tag="X">...</S>` (context ONLY — never output tags for these).

Return ONLY a JSON object mapping EVERY segment ID in <target> (as string keys) to its speaker tag string from <roster>, e.g. {"100":"A","101":"A","102":"B"}.

RULES — READ CAREFULLY:

1. EXPLICIT `Name:` PREFIXES (if present in this file):
   - Segments beginning with a `Name:` prefix belong to the roster tag mapped to that name in <roster> (e.g. `Knut:` -> tag C, `Jameson:` -> tag B).
   - EXCEPTION — NOISY AUTO-LABELS: Some diarization tools insert random labels mid-sentence on short fragments. If a labeled fragment is an obvious continuation of the PREVIOUS segment's unfinished sentence (e.g. previous ends `"If you're, if you're"` and next is `"being"`; or previous ends `"...Russians who have left the country because they're crypto"` and next is `"rich"`), label that fragment with the SAME tag as the preceding sentence's speaker! Also ignore label-only anomalies that clearly interrupt a continuous speech flow for 2-3 words before returning to the same speaker.
   - Segments WITHOUT a `Name:` prefix continue the preceding speaker's turn unless dialogue clearly switches.

2. SUBTITLE DASH CUES (`- ` at start, when <meta> says dash cues are common):
   - In YouTube-style subtitle transcripts, `- ` marks the START of a new speaker turn/caption block by SOME speaker, and immediately following non-dash segments usually continue THAT speaker until the next `- `.
   - HOWEVER, `- ` is over-generated by caption tools (sometimes 2 consecutive `- ` lines are still the same person continuing, e.g. `- Got it.` `- Okay, and next question...` -> same host A!). Use content (question vs answer, address by name, topic continuity) to decide who is A vs B, NOT merely the presence of `- `.
   - Also watch for a `- ` line that is a very short completion of the preceding cut-off sentence (e.g. `Trader—` then `- Coin Trader Nick.` — could be guest interjecting, which IS a new speaker turn, or same person).

3. CORE TURN-TAKING LOGIC (distinguish interviewer vs interviewee, moderator vs panelist):
   - INTERVIEWER / HOST ("A" in standard interviews): asks questions, prompts ("Tell me about...", "What do you think about...?", "And how did that...?"), introduces topics/guests, gives short acknowledgments leading into the next question ("Got it. So...", "Wow, interesting. And what...?", "Right. How...?").
   - GUEST / INTERVIEWEE ("B" in standard interviews, e.g. Jameson Lopp): answers questions, explains concepts, tells personal stories, states technical opinions ("So basically...", "Yeah, when I worked at BitGo...", "Well, multisig is...").
   - OPENER OWNERSHIP (critical for clean paragraph starts): short acknowledgments at the start of a turn belong to the speaker of the sentences that FOLLOW them!
     - `"For sure. But that is..."` answering a question -> GUEST tag (B), because "For sure" + "But..." is one continuous guest answer.
     - `"Yeah. So I..."` starting a story -> whoever speaks "I..." next.
     - `"Got it. What about...?"` -> HOST tag (A), because the question after it is the host's.
     - `"Right. That's true. So..."` continuing an explanation -> the speaker explaining.
   - AMBIGUOUS STANDALONE BACKCHANNELS ("Yeah.", "Right.", "Mm-hmm.", "Wow.", "Smart.", "Interesting."): if sandwiched INSIDE a single speaker's continuous explanation (before and after are clearly that same speaker's ongoing point with no question/topic shift), give it the surrounding speaker's tag so you don't fragment their paragraph! Only tag it as the other person if there is a genuine interactive exchange (host says something complete, guest reacts "Wow", host continues).
   - SELF-ANSWERED QUESTIONS: `"Why didn't they take Bitcoin? Well, because..."` or `"What does that mean? It means..."` within one speaker's monologue has the SAME tag on both question and answer!
   - DO NOT OVER-SPLIT ONE SPEAKER: Consecutive sentences elaborating one person's point stay the same tag even if they start with "And", "So", "But", "Now", "Well", "Because", "Look", "I mean".

4. MONLOGUES & SOLO TALKS:
   - If <meta> says `mostly_monologue=True` (or <roster> has 1 main speaker), tag ALL main-speaker segments with that speaker's tag. Only switch tag for clear audience questions (to the audience tag in <roster>) or genuinely different speakers — NEVER split one speaker's talk just because of a topic change (subtopic paragraphing handles topic breaks later!).

5. HEADINGS & AUDIO CUES:
   - Standalone section headings / chapter titles and audio cues like `"(upbeat music)"` get tag `"HDG"`. If a line like `Jameson: Introduction` is clearly a chapter heading (`Introduction`) rather than speech, tag it `"HDG"`. Only use tag `"HDG"` for genuine headings/cues (typically 2–8 Title Case words with no sentence punctuation, or parenthesized sound descriptions).

6. PANELS / GROUP CONVERSATIONS (3+ people in <roster>):
   - Moderator/host = "A". Give turns to specific panelists ("B", "C", "D"...) when you can identify them (name prompts like `"Muneeb, are you...?"` -> next speaker is Muneeb's tag; self-identification `"I'm Pavel from Trezor"`; affiliation `"From our experience with Trezor"`; or distinct ongoing argument). If you genuinely cannot tell two guests apart on a specific stretch, still assign the MOST plausible roster tag — never use tags not in <roster> (other than "HDG").
   - CO-PRESENTERS: If multiple co-presenters share a talk, label sections according to which person is speaking based on self-references and third-person references to co-presenters (e.g. `"So Jeremy talked about..."` means the speaker NOW is NOT Jeremy!). Do NOT collapse all co-presenters into one tag.
   - Only use tags listed in <roster> plus "HDG".

7. `>>` SPEAKER MARKERS (if present in segments):
   - In YouTube auto-transcripts, `>>` denotes a speaker change. A segment starting with `>>` usually begins a NEW speaker's turn (often alternating between two speakers, or returning to a previous speaker). Use content to decide WHICH tag it belongs to, and strongly prefer a different speaker than the immediately preceding non-`>>` turn when the exchange is back-and-forth.
"""


def compute_format_cues(units, is_h, explicit, labels):
    n = max(1, len(units))
    dash_start = sum(1 for u in units if u.startswith("- ")) / n
    exp_lbl = sum(1 for x in explicit if x) / n
    label_names = sorted(set(l for l, e in zip(labels, explicit) if e))
    # Count distinct lines starting with "- " in raw -> approximate with units starting with "- "
    return {
        "dash_ratio": round(dash_start, 3),
        "has_dash_cues": dash_start >= 0.05,
        "explicit_ratio": round(exp_lbl, 3),
        "has_explicit_labels": exp_lbl >= 0.03,
        "label_names": label_names,
    }


def discover_roster(units, is_h, explicit, labels, model="deepseek-v4-flash"):
    n = len(units)
    cues = compute_format_cues(units, is_h, explicit, labels)
    positions = [0, int(n * 0.2), int(n * 0.4), int(n * 0.6), int(n * 0.8), max(0, n - 35)]
    parts = []
    seen = set()
    for p in positions:
        if p in seen:
            continue
        seen.add(p)
        b = min(n, p + 32)
        lines = []
        for k in range(p, b):
            pre = "[HEADING] " if is_h[k] else ""
            lines.append(f"{pre}{units[k]}")
        parts.append("\n".join(lines))

    fmt_txt = (
        f"dash_prefix_ratio={cues['dash_ratio']}, has_dash_cues={cues['has_dash_cues']}, "
        f"explicit_Name_colon_ratio={cues['explicit_ratio']}, explicit_label_names={cues['label_names']}"
    )
    user_p = f"<format_info>\n{fmt_txt}\n</format_info>\n\n" + "\n\n".join(
        f"<excerpt {i+1}>\n{s}\n</excerpt>" for i, s in enumerate(parts)
    )
    raw, _ = api_clean.call_api(model, user_p, sys_p=SYS_ROSTER, fewshot=[], max_tokens=900)
    t = raw.strip()
    if t.startswith("```"):
        t = re.sub(r"^```(?:json)?\s*", "", t)
        t = re.sub(r"\s*```$", "", t)
    ai, zi = t.find("{"), t.rfind("}")
    obj = json.loads(t[ai:zi + 1])
    spks = obj.get("speakers", []) or []
    clean_spks = []
    seen_tags = set()
    for s in spks[:6]:
        tg = str(s.get("tag", "")).strip()
        if not tg or tg in seen_tags or tg == "HDG":
            continue
        seen_tags.add(tg)
        nm = str(s.get("name", "") or "").strip()
        role = str(s.get("role", "") or "").strip()
        desc = str(s.get("desc", "") or "").strip()
        # Match explicit label names to this speaker by name substring
        matched_labels = []
        for ln in cues["label_names"]:
            ln_l = ln.lower()
            if (nm and (nm.lower() in ln_l or ln_l in nm.lower())) or (desc and ln.lower() in desc.lower()):
                matched_labels.append(ln)
        clean_spks.append({
            "tag": tg,
            "role": role or "speaker",
            "name": nm,
            "desc": desc[:140],
            "labels": matched_labels,
        })
    if not clean_spks:
        clean_spks = [{"tag": "A", "role": "speaker", "name": "", "desc": "main speaker", "labels": cues["label_names"]}]

    # Deterministic fallback for unassigned explicit label names:
    # assign obvious ones (e.g. "Jameson" -> speaker with Lopp/Casa in desc, "Speaker 1" -> A, "Speaker 2" -> B, etc.)
    assigned_labels = {ln for r in clean_spks for ln in r["labels"]}
    for ln in cues["label_names"]:
        if ln in assigned_labels:
            continue
        target = None
        ln_l = ln.lower()
        if re.fullmatch(r"speaker\s+\d+", ln_l):
            num = int(re.findall(r"\d+", ln_l)[0])
            idx = min(len(clean_spks) - 1, max(0, num - 1))
            target = clean_spks[idx]
        elif "jameson" in ln_l or "lopp" in ln_l:
            for r in clean_spks:
                if any(w in (r["desc"] + " " + r["name"]).lower() for w in ("lopp", "jameson", "casa", "guest")):
                    target = r
                    break
        if target is not None:
            target["labels"].append(ln)
        else:
            # Attach to host (first speaker) or least-assigned non-first speaker
            clean_spks[0]["labels"].append(ln)

    return clean_spks, cues, bool(obj.get("is_mostly_monologue", False))


def tag_units_global(units, is_h, explicit, labels, roster, cues, is_monologue,
                     model="deepseek-v4-flash", win_units=32, stride=14, ctx_units=8, workers=12):
    n = len(units)
    roster_tags = {r["tag"] for r in roster}
    valid_tags = roster_tags | {"HDG"}
    label_to_tag = {}
    for r in roster:
        for ln in r["labels"]:
            label_to_tag[ln.lower()] = r["tag"]

    # Build readable roster lines with label prefixes
    r_lines = []
    for r in roster:
        lbl_str = f" (explicit prefixes: {', '.join(x + ':' for x in r['labels'])})" if r["labels"] else ""
        nm_str = f" — {r['name']}" if r["name"] else ""
        r_lines.append(f'- "{r["tag"]}": {r["role"]}{nm_str} — {r["desc"]}{lbl_str}')
    roster_txt = "\n".join(r_lines)

    meta_txt = (
        f"has_explicit_labels={cues['has_explicit_labels']} (fraction of segments starting with Name: = {cues['explicit_ratio']}), "
        f"has_dash_cues={cues['has_dash_cues']} (fraction of segments starting with '- ' = {cues['dash_ratio']}), "
        f"mostly_monologue={is_monologue}"
    )

    # Base context hints: use explicit label mapping (when unambiguous and continuous) and headings for <ctx_*> display
    ctx_lbl = [None] * n
    for i in range(n):
        if is_h[i]:
            ctx_lbl[i] = "HDG"
        elif explicit[i] and labels[i] and labels[i].lower() in label_to_tag:
            ctx_lbl[i] = label_to_tag[labels[i].lower()]

    # Build overlapping window ranges (two staggered passes -> ~2.3 votes per unit)
    ranges = []
    for offset in (0, stride // 2):
        s = offset
        while s < n:
            a = s
            b = min(n, s + win_units)
            if n - b < stride and n > win_units:
                a = max(offset, n - win_units)
            if a < b:
                ranges.append((a, b))
            if b == n:
                break
            s += stride
    ranges = sorted(set(ranges))

    vote_counts = [Counter() for _ in range(n)]

    def run_win(rng):
        a, b = rng
        cb_a = max(0, a - ctx_units)
        ca_b = min(n, b + ctx_units)
        parts = [f"<roster>\n{roster_txt}\n</roster>", f"<meta>\n{meta_txt}\n</meta>"]
        if cb_a < a:
            lines = []
            for k in range(cb_a, a):
                tg = ctx_lbl[k] or "?"
                lines.append(f'<S id="{k}" tag="{tg}">{units[k]}</S>')
            parts.append("<ctx_before>\n" + "\n".join(lines) + "\n</ctx_before>")

        t_lines = []
        for k in range(a, b):
            t_lines.append(f'<S id="{k}">{units[k]}</S>')
        parts.append("<target>\n" + "\n".join(t_lines) + "\n</target>")

        if b < ca_b:
            lines = []
            for k in range(b, ca_b):
                tg = ctx_lbl[k] or "?"
                lines.append(f'<S id="{k}" tag="{tg}">{units[k]}</S>')
            parts.append("<ctx_after>\n" + "\n".join(lines) + "\n</ctx_after>")

        user_p = "\n\n".join(parts)
        for _ in range(4):
            try:
                raw, _ = api_clean.call_api(model, user_p, sys_p=SYS_TAG_WIN, fewshot=[], max_tokens=2200)
                t = raw.strip()
                if t.startswith("```"):
                    t = re.sub(r"^```(?:json)?\s*", "", t)
                    t = re.sub(r"\s*```$", "", t)
                ai, zi = t.find("{"), t.rfind("}")
                obj = json.loads(t[ai:zi + 1])
                if isinstance(obj, dict):
                    for wrap_k in ("tags", "labels", "result"):
                        if wrap_k in obj and isinstance(obj[wrap_k], dict):
                            obj = obj[wrap_k]
                            break
                res = {}
                for k in range(a, b):
                    v = obj.get(str(k), obj.get(k, None)) if isinstance(obj, dict) else None
                    if v is None:
                        raise ValueError(f"Missing key {k}")
                    v = str(v).strip().strip('"').strip("'")
                    if v not in valid_tags:
                        vu = v.upper()
                        if vu in valid_tags:
                            v = vu
                        else:
                            # Map common mistakes like "speaker A", "host", "guest"
                            vl = v.lower()
                            mapped = None
                            for r in roster:
                                if vl == r["role"].lower() or vl == r["name"].lower():
                                    mapped = r["tag"]
                                    break
                            v = mapped or ("HDG" if "hdg" in vl or "heading" in vl else None)
                            if v is None:
                                raise ValueError(f"Invalid tag {v!r} for {k}")
                    res[k] = "HDG" if is_h[k] else v
                return res, None
            except Exception as e:
                err = e
        return None, err

    errs = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(run_win, r) for r in ranges]
        for fut in futs:
            res, err = fut.result()
            if err is not None:
                errs += 1
                continue
            for k, tg in res.items():
                vote_counts[k][tg] += 1

    maj = [None] * n
    conf = [0.0] * n
    for i in range(n):
        if is_h[i]:
            maj[i] = "HDG"
            conf[i] = 1.0
            continue
        c = vote_counts[i]
        if not c:
            # Deterministic fallback: explicit label or previous
            if explicit[i] and labels[i].lower() in label_to_tag:
                maj[i] = label_to_tag[labels[i].lower()]
            else:
                maj[i] = maj[i - 1] if i > 0 and maj[i - 1] else next(iter(roster_tags))
            conf[i] = 0.0
            continue
        ranked = c.most_common()
        top_n = ranked[0][1]
        tops = {tg for tg, cnt in ranked if cnt == top_n}
        prev_tg = maj[i - 1] if i > 0 else None
        if prev_tg in tops:
            chosen = prev_tg
        elif explicit[i] and labels[i].lower() in label_to_tag and label_to_tag[labels[i].lower()] in tops:
            chosen = label_to_tag[labels[i].lower()]
        else:
            chosen = ranked[0][0]
        maj[i] = chosen
        conf[i] = top_n / sum(c.values())

    return maj, conf, vote_counts, errs
