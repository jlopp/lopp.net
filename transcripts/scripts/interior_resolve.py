#!/usr/bin/env python3
"""Stage 1B: Interior speaker-change discovery + exact single-cut resolution.

Step A: In windows inside each long turn (>= 60 words), ask which segment IDs look like
        the START of a different person's turn (vote across overlapping windows).
Step B: Group proposed positions that fall close together (< 35 words apart) into clusters.
        For each cluster, present a local passage and the candidate cut positions in that
        cluster and ask the model to pick the ONE exact first-segment ID of the new speaker
        (or "none" if it's actually the same speaker continuing). This eliminates both
        multi-unit chop (79,80,81 -> 1 cut) and merge-bias false negatives.
"""

import json
import re
import sys
import os
import concurrent.futures
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api_clean

SYS_PROPOSE = """You inspect ONE speech turn currently attributed to a single speaker and propose positions where a DIFFERENT PERSON begins speaking.

Input:
- <speaker_info>: who this turn was attributed to, and the other people in this conversation.
- <ctx_before> / <ctx_after>: surrounding segments (context ONLY — NEVER output their IDs). Note `tag="X"` on context segments shows their currently assigned speaker tag.
- <target>: segments `<S id="N">...</S>` inside this turn. ALL are currently assumed to be one person.

Return ONLY a JSON array of segment IDs from <target>. For EACH genuine speaker transition inside <target>, output ONLY ONE ID: the very FIRST segment spoken by the NEW person. Never output the 2nd, 3rd, etc. segments of that person's turn! Return [] if the entire <target> is spoken continuously by ONE person.

What IS a genuine speaker transition:
- The host/interviewer starts speaking (question, prompt, topic change, reaction) after a guest's explanation — OR a guest starts answering after a question.
- A different panelist / co-host / audience member takes the floor or makes an interjection.
- Someone replies to a question they were asked: e.g. question `"How many guns?"` followed by `"- Oh, dozens."` -> the segment `- Oh, dozens.` IS a new speaker's turn (output its ID only, NOT the next segment).

- A co-presenter or co-host taking over a section of a talk, EVEN IF they are not listed in "Other speakers" (unlisted speakers DO occur — never assume "Other speakers" is exhaustive).
- Two-way back-and-forth exchanges (brief questions and answers, agreements followed by new topic from the other person) even inside what was labeled a long monologue. Also a segment starting with `>>` that shifts perspective.

What is NOT a speaker transition (do NOT output):
- Self-question & self-answer by ONE speaker explaining a topic: `"Why didn't they take Bitcoin? Well, because..."`, `"What is ossification? It is..."` -> SAME person! Output nothing.
- Multi-part questions / prompts by ONE interviewer in a row: `"Tell me about that. What did you think?"` -> ONE interviewer speaking! Only break when the other person actually speaks (the answer).
- Quoted speech or examples of what people say.
- Words that complete a sentence cut off in the previous segment (mid-sentence continuation, especially lowercase starts).
"""


SYS_RESOLVE = """You are given a short passage from a transcript where ONE speaker is speaking at the start, and a suspected speaker change happens near one of the candidate positions listed.

Return ONLY a JSON object:
- {"best": N} if a DIFFERENT person starts speaking at segment ID N (choose ONLY from the listed candidate IDs), where N is the FIRST segment spoken by that new person.
- {"best": 0} if there is NO speaker change here (the whole passage is spoken continuously by the same person).

Guidelines:
- Choose the candidate that BEST aligns with the START of a new speaker's turn (not mid-turn of the new speaker, and not mid-sentence).
- If a person asks a question and another answers, the new speaker starts at the ANSWER's first segment (not the question, which belongs to the previous speaker).
- If an interviewer is asking their own follow-up questions to a guest and the guest hasn't answered yet, there is NO change (best=0).
- Rhetorical questions answered by the speaker themselves ("Why...? Well, because...") have NO change (best=0).
- Short backchannels: if the passage is `"[long point] / Yeah. / [continues same point]"` and it's just 1-3 words of backchannel inside one person's ongoing thought, prefer best=0 UNLESS it's clearly a two-way exchange (like a question with a short answer, or distinct conversational replies from different people).
"""


def parse_int_ids(arr):
    """Robustly convert a list of ints, numeric strings, or {'id': ...} dicts into ints."""
    out = []
    if not isinstance(arr, list):
        return out
    for x in arr:
        if isinstance(x, bool):
            continue
        if isinstance(x, (int, float)):
            try:
                out.append(int(x))
            except Exception:
                pass
        elif isinstance(x, str):
            m = re.search(r"-?\d+", x)
            if m:
                try:
                    out.append(int(m.group(0)))
                except Exception:
                    pass
        elif isinstance(x, dict):
            for v in x.values():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    out.append(int(v))
                    break
                if isinstance(v, str) and re.fullmatch(r"\s*\d+\s*", v):
                    out.append(int(v))
                    break
    return out


def _parse_json_arr(raw):
    s = raw.strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*", "", s)
        s = re.sub(r"\s*```$", "", s)
    p1, p2 = s.find("["), s.rfind("]")
    if p1 != -1 and p2 != -1:
        s = s[p1:p2 + 1]
    return json.loads(s)


def _parse_json_obj(raw):
    s = raw.strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*", "", s)
        s = re.sub(r"\s*```$", "", s)
    ai, zi = s.find("{"), s.rfind("}")
    return json.loads(s[ai:zi + 1])


def discover_interior_breaks(units, is_h, br_turn, tags, roster, cues,
                             model="deepseek-v4-flash", min_turn_words=60, win_units=28, stride=18, ctx_units=6, workers=12,
                             breakable=None):
    n = len(units)
    if breakable is None:
        breakable = [not is_h[k] for k in range(n)]
    tag_desc = {r["tag"]: f'{r["role"]} ({r["name"] or r["desc"]})' for r in roster}
    tag_desc["HDG"] = "heading/cue"

    turns = []
    for i, a in enumerate(br_turn):
        b = br_turn[i + 1] if i + 1 < len(br_turn) else n
        w = sum(len(units[k].split()) for k in range(a, b))
        if is_h[a] or tags[a] == "HDG" or w < min_turn_words or b - a < 5:
            continue
        turns.append((a, b, tags[a]))

    jobs = []
    for ti, (a, b, tg) in enumerate(turns):
        if b - a <= win_units:
            jobs.append((ti, a, b))
        else:
            s = a
            while s < b:
                e = min(b, s + win_units)
                jobs.append((ti, s, e))
                if e == b:
                    break
                s += stride

    votes = [Counter() for _ in range(n)]
    n_votes = [0] * n
    vote_weight = {}  # weighted votes: boundaries proposed inside a window get full weight

    def run_propose(job):
        ti, wa, wb = job
        a, b, tg = turns[ti]
        cb = max(0, wa - ctx_units)
        ca = min(n, wb + ctx_units)
        parts = [
            f"<speaker_info>\nCurrent turn tagged speaker: {tag_desc.get(tg, tg)} (tag {tg}) — treat this tag as a prior hypothesis that may be partially wrong.\nOther known speakers: " +
            "; ".join(f'{t2}={d}' for t2, d in tag_desc.items() if t2 != tg and t2 != "HDG") +
            " (Unlisted co-presenters / co-hosts / panelists may also be speaking inside this turn.)\n</speaker_info>",
        ]
        if cb < wa:
            parts.append("<ctx_before>\n" + "\n".join(f'<S id="{k}" tag="{tags[k]}">{units[k]}</S>' for k in range(cb, wa)) + "\n</ctx_before>")
        parts.append("<target>\n" + "\n".join(f'<S id="{k}">{units[k]}</S>' for k in range(wa, wb)) + "\n</target>")
        if wb < ca:
            parts.append("<ctx_after>\n" + "\n".join(f'<S id="{k}" tag="{tags[k]}">{units[k]}</S>' for k in range(wb, ca)) + "\n</ctx_after>")
        user_p = "\n\n".join(parts)
        for _ in range(3):
            try:
                raw, _ = api_clean.call_api(model, user_p, sys_p=SYS_PROPOSE, fewshot=[], max_tokens=700)
                arr = _parse_json_arr(raw)
                brks = set()
                for k in parse_int_ids(arr):
                    if wa < k < wb and not is_h[k] and breakable[k]:
                        brks.add(k)
                return wa, wb, brks, None
            except Exception as e:
                err = e
        return wa, wb, set(), err

    errs = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for res in ex.map(run_propose, jobs):
            wa, wb, brks, err = res
            if err is not None:
                errs += 1
                continue
            # Full context on both sides for positions >= wa+3 and <= wb-2; partial for near edges
            for k in range(wa + 1, wb):
                w = 1.0
                if k <= wa + 1:
                    w = 0.5
                n_votes[k] += w
            for k in brks:
                w = 1.0 if k > wa + 1 else 0.5
                votes[k][1] += w

    # Collect positions with >= 1.5 vote weight and ratio >= 0.4
    cands = []
    for k in range(1, n):
        if n_votes[k] >= 1.0 and not is_h[k] and breakable[k]:
            ratio = votes[k][1] / n_votes[k]
            if ratio >= 0.40:
                # Mid-sentence lowercase check
                first_w = units[k].lstrip('"-–— ').split(" ")[0] if units[k].lstrip('"-–— ').split(" ") else ""
                alpha = "".join(ch for ch in first_w if ch.isalpha())
                if alpha and alpha[0].islower() and alpha.lower() != "i" and ratio < 0.75:
                    continue
                cands.append((k, ratio))
    cands.sort()

    # Cluster candidates within 32 words (or 3 units) of each other -> each cluster is ONE potential transition
    clusters = []  # list of list of (k, ratio)
    cur = []
    for k, r in cands:
        if cur:
            prev_k = cur[-1][0]
            words_between = sum(len(units[q].split()) for q in range(prev_k, k))
            if k - prev_k <= 3 and words_between <= 38:
                cur.append((k, r))
                continue
        if cur:
            clusters.append(cur)
        cur = [(k, r)]
    if cur:
        clusters.append(cur)

    # For each cluster, resolve exact single cut via local prompt
    br_turn_set = set(br_turn)

    def resolve_cluster(cl):
        lo_k = max(k for k, _ in cl if _ >= 0) if len(cl) == 1 else cl[0][0]
        hi_k = cl[-1][0]
        # local window: 4 units before min candidate to 6 units after max candidate (bounded to not cross existing br_turn unnecessarily for context clarity — allow crossing but label boundary tags)
        wa = max(0, cl[0][0] - 5)
        wb = min(n, cl[-1][0] + 7)
        # Expand slightly so we include a bit of lead-in
        cand_ids = [k for k, _ in cl]
        # Also include neighbors +/-1 of top vote getter so model isn't restricted to slightly shifted window boundaries
        best_k = max(cl, key=lambda x: x[1])[0]
        extra = [k for k in (best_k - 1, best_k + 1) if wa < k < wb and k not in cand_ids and not is_h[k] and k not in br_turn_set and breakable[k]]
        all_opts = sorted(set(cand_ids + extra))

        lines = []
        for k in range(wa, wb):
            marker = ""
            if k in all_opts:
                marker = f" <candidate_cut id=\"{k}\"/>"
            elif k in br_turn_set:
                marker = f" <known_speaker_boundary id=\"{k}\"/>"
            lines.append(f'<S id="{k}">{marker}{units[k]}</S>')
        opts_str = ", ".join(str(k) for k in all_opts)
        user_p = (
            f"<roster>\n" + "\n".join(f"- {r['tag']}: {r['role']} {r['name']}".strip() for r in roster) + "\n</roster>\n\n"
            f"Candidate segment IDs where a new speaker might start (choose exactly one or 0 for no change): [{opts_str}]\n"
            f"Note: `<known_speaker_boundary>` marks places where we ALREADY know a speaker change happens.\n\n"
            + "\n".join(lines)
        )
        for _ in range(3):
            try:
                raw, _ = api_clean.call_api(model, user_p, sys_p=SYS_RESOLVE, fewshot=[], max_tokens=200)
                obj = _parse_json_obj(raw)
                best = int(obj.get("best", 0))
                if best == 0:
                    return set(), None
                if best in all_opts and not is_h[best] and breakable[best]:
                    # Must be strictly inside original turn range (don't duplicate existing turn breaks)
                    if best in br_turn_set:
                        return set(), None
                    return {best}, None
                return set(), None
            except Exception as e:
                err = e
        return set(), err

    added = set()
    if clusters:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            for s, err in ex.map(resolve_cluster, clusters):
                if err is not None:
                    errs += 1
                added |= s
    return sorted(added), errs
