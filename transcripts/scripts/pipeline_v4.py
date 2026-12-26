#!/usr/bin/env python3
"""Pipeline v4 — breakability-constrained speaker-turn & subtopic paragraphing.

Key improvements over v3:
- Uses seg_v3's syntactically natural units (no fixed-width mid-sentence chops).
- Every turn boundary and paragraph break is snapped/filtered to clean break positions
  (`non_break[k] == True`), eliminating mid-sentence paragraph starts on unpunctuated captions.
- Prompts de-biased against hallucinated host names and anchored "same speaker" assumptions.
- Only whitespace changes. Exact word sequence & non-whitespace identity verified.
"""

import concurrent.futures
import os
import json
import re
import sys
import time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api_clean
import subtopic_prompts as sv
import global_speaker_tagger as gst
from interior_resolve import parse_int_ids, discover_interior_breaks

gst.call_api = api_clean.call_api

CAND_MODEL = "deepseek-v4-flash"
SUB_MODEL = "deepseek-v4-flash"

SYS_SUB_V4 = sv.SYS_SUB2 + """
CRITICAL BOUNDARY CONSTRAINT:
- An explicit `<allowed_break_ids>` list may be provided in the user prompt. You MUST ONLY choose break IDs from `<allowed_break_ids>`! Breaking at any other segment would split a sentence in half."""


def _words(units, a, b):
    return sum(len(units[i].split()) for i in range(a, b))


def nearest_breakable(b, non_break, units, lo_bound, hi_bound, max_w_dist=42):
    """Find nearest breakable index b' in (lo_bound, hi_bound) within max_w_dist words of b."""
    if lo_bound < b < hi_bound and non_break[b]:
        return b
    n = len(units)
    best = None
    best_d = 10 ** 9
    # Search candidates around b within word budget
    wl = 0
    for k in range(b - 1, max(0, b - 12), -1):
        wl += len(units[k].split())
        if wl > max_w_dist:
            break
        if k > lo_bound and k < hi_bound and non_break[k]:
            if wl < best_d:
                best, best_d = k, wl
    wr = 0
    for k in range(b, min(n - 1, b + 12)):
        if k > b:
            wr += len(units[k - 1].split())
        if wr > max_w_dist:
            break
        if k > lo_bound and k < hi_bound and non_break[k]:
            if wr < best_d:
                best, best_d = k, wr
    return best


def build_turn_breaks_v4(units, is_h, maj, non_break, arrow_cue):
    """Convert per-unit speaker tags into turn break indices, all on clean breakable boundaries.
    Also handles YouTube '>>' turns cleanly.
    """
    n = len(units)
    tags = list(maj)

    # Smooth isolated single-unit non-heading blips of generic backchannels sandwiched by same speaker,
    # EXCEPT when marked with '>>' (explicit YouTube speaker-change cue) or when unit is a real statement/question.
    for i in range(1, n - 1):
        if is_h[i] or tags[i] == "HDG" or arrow_cue[i]:
            continue
        if tags[i - 1] == tags[i + 1] and tags[i - 1] != "HDG" and tags[i] != tags[i - 1]:
            w = units[i].strip().lower()
            if w in {"yeah.", "yeah", "okay.", "ok.", "um,", "um.", "mm-hmm.", "hmm.", "right.", "right"} and len(w.split()) <= 2:
                tags[i] = tags[i - 1]

    # Also merge isolated 1-unit NON-backchannel flips that do NOT sit on a clean breakable boundary
    # (likely a mid-sentence tag flicker on unpunctuated text)
    for i in range(1, n - 1):
        if is_h[i] or tags[i] == "HDG" or arrow_cue[i]:
            continue
        if tags[i - 1] == tags[i + 1] and tags[i - 1] != "HDG" and tags[i] != tags[i - 1]:
            if not non_break[i]:
                tags[i] = tags[i - 1]

    br = {0}
    for i in range(n):
        if is_h[i]:
            br.add(i)
            if i + 1 < n:
                br.add(i + 1)
        elif i > 0 and tags[i] != tags[i - 1]:
            if is_h[i] or is_h[i - 1] or tags[i] == "HDG" or tags[i - 1] == "HDG":
                br.add(i)
            elif non_break[i]:
                br.add(i)
            else:
                # Try snapping this tag change slightly to a nearby clean boundary
                lo = max(0, i - 10)
                hi = min(n, i + 10)
                cand = nearest_breakable(i, non_break, units, lo, hi, max_w_dist=30)
                if cand is not None and not is_h[cand]:
                    br.add(cand)
                # Otherwise: no clean boundary nearby -> don't break mid-sentence
    return sorted(br), tags


def _split_turn_windows(units, st, en, is_h, window_target_words, non_break):
    ranges_to_split = []
    s = st
    for i in range(st, en):
        if is_h[i]:
            if s < i:
                ranges_to_split.append((s, i))
            ranges_to_split.append((i, i + 1))
            s = i + 1
    if s < en:
        ranges_to_split.append((s, en))
    wins = []
    for a, b in ranges_to_split:
        i = a
        while i < b:
            j = i
            ww = 0
            last_good_j = None
            while j < b:
                uw = len(units[j].split())
                if ww + uw > window_target_words and j > i:
                    break
                ww += uw
                j += 1
                if j == b or (j < len(non_break) and non_break[j]):
                    last_good_j = j
            # Prefer window edge at a breakable unit start so windows don't split mid-clause unnecessarily
            if last_good_j is not None and last_good_j > i and last_good_j < b and ww > window_target_words * 0.7:
                j = last_good_j
            wins.append((i, j))
            i = j
    return wins


def subtopic_breaks_v4(units, speaker_breaks, is_h, non_break, model=SUB_MODEL,
                       max_single_words=138, window_target_words=330, target_para_words=105, workers=12):
    n = len(units)
    sb = sorted(set([0] + [b for b in speaker_breaks if 0 < b < n]))
    out_breaks = set(sb)
    errs = 0

    jobs = []
    for ti in range(len(sb)):
        st = sb[ti]
        en = sb[ti + 1] if ti + 1 < len(sb) else n
        wins = _split_turn_windows(units, st, en, is_h, window_target_words, non_break)
        if len(wins) >= 2:
            la, lb = wins[-1]
            pa, pb_ = wins[-2]
            lw = _words(units, la, lb)
            pw_ = _words(units, pa, pb_)
            if lw < 135 and pw_ + lw <= window_target_words * 1.45:
                wins[-2] = (pa, lb)
                wins.pop()
        for wa, wb in wins:
            ww = _words(units, wa, wb)
            kt = max(1, round(ww / target_para_words))
            if ww <= max_single_words:
                kt = 1
            elif kt < 2 and ww > max_single_words + 15:
                kt = 2
            # Allowed internal break IDs strictly inside (wa, wb)
            allowed = [k for k in range(wa + 1, wb) if non_break[k] and not is_h[k]]
            if kt >= 2 and allowed:
                jobs.append((st, en, wa, wb, ww, kt, allowed))

    def run_job(job):
        st, en, wa, wb, ww, kt, allowed = job
        cb = wa
        cw = 0
        while cb > st and cw < 80:
            cb -= 1
            cw += len(units[cb].split())
        ca = wb
        cw = 0
        while ca < en and cw < 80:
            cw += len(units[ca].split())
            ca += 1
        parts = []
        if cb < wa:
            parts.append("<ctx_before>\n" + "\n".join(f'<S id="{k}">{units[k]}</S>' for k in range(cb, wa)) + "\n</ctx_before>")
        allowed_txt = ", ".join(str(x) for x in allowed)
        parts.append(
            f"Target length: {ww} words. Aim for {kt} paragraphs inside <target> (so approximately {max(0, kt-1)} internal breaks).\n"
            f"<allowed_break_ids> {allowed_txt} </allowed_break_ids>\n"
            f"<target>\n"
            + "\n".join(f'<S id="{k}">{units[k]}</S>' for k in range(wa, wb)) + "\n</target>"
        )
        if wb < ca:
            parts.append("<ctx_after>\n" + "\n".join(f'<S id="{k}">{units[k]}</S>' for k in range(wb, ca)) + "\n</ctx_after>")
        user_p = "\n".join(parts)
        for _ in range(4):
            try:
                raw, _ = api_clean.call_api(model, user_p, sys_p=SYS_SUB_V4, fewshot=sv.FEWSHOT_SUB2, max_tokens=1500)
                s = raw.strip()
                if s.startswith("```"):
                    s = re.sub(r"^```(?:json)?\s*", "", s)
                    s = re.sub(r"\s*```$", "", s)
                p1, p2_ = s.find("["), s.rfind("]")
                if p1 != -1 and p2_ != -1:
                    s = s[p1:p2_ + 1]
                arr = json.loads(s)
                allowed_set = set(allowed)
                raw_brks = sorted(set(parse_int_ids(arr)))
                # Keep only valid allowed breaks; snap invalid proposals to nearest allowed within 40w
                chosen = []
                for x in raw_brks:
                    if wa < x < wb and x in allowed_set:
                        chosen.append(x)
                    elif wa < x < wb:
                        c = nearest_breakable(x, non_break, units, wa, wb, max_w_dist=36)
                        if c is not None and c in allowed_set:
                            chosen.append(c)
                brks = sorted(set(chosen))
                max_allowed = max(1, min(kt + 1, (ww // 50) if ww >= 50 else 1))
                while len(brks) > max_allowed:
                    bnds = [wa] + brks + [wb]
                    best_drop = None
                    best_score = 1e18
                    for pi in range(1, len(bnds) - 1):
                        pw = _words(units, bnds[pi - 1], bnds[pi])
                        if pw < best_score:
                            best_score = pw
                            best_drop = bnds[pi]
                    if best_drop is None:
                        break
                    brks.remove(best_drop)
                return brks, None
            except Exception as e:
                err = e
        return [], err

    turn_internal = {sb[ti]: set() for ti in range(len(sb))}
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [(jobs[i][0], ex.submit(run_job, jobs[i])) for i in range(len(jobs))]
        for st, fut in futs:
            brks, err = fut.result()
            if err is not None:
                errs += 1
            turn_internal[st].update(brks)

    # Per-turn fragment cleanup (<30 words merged into neighbor, keeping <=235w)
    for ti in range(len(sb)):
        st = sb[ti]
        en = sb[ti + 1] if ti + 1 < len(sb) else n
        bnds = sorted(set([st] + [x for x in turn_internal[st] if st < x < en and non_break[x]] + [en]))
        changed = True
        while changed and len(bnds) > 2:
            changed = False
            for k in range(len(bnds) - 1):
                a, b = bnds[k], bnds[k + 1]
                pw = _words(units, a, b)
                is_cue = is_h[a] or (units[a].strip().startswith(("(", "[")) and len(units[a]) < 60)
                if pw < 30 and not is_cue:
                    can_prev = k > 0 and _words(units, bnds[k - 1], b) <= 235
                    can_next = k < len(bnds) - 2 and _words(units, a, bnds[k + 2]) <= 235
                    if not can_prev and not can_next:
                        continue
                    if can_next and (not can_prev or b - a < 14):
                        bnds.pop(k + 1)
                    else:
                        bnds.pop(k)
                    changed = True
                    break
        out_breaks.update(bnds[1:-1])

    for i in range(n):
        if is_h[i]:
            out_breaks.add(i)
            if i + 1 < n:
                out_breaks.add(i + 1)
    return sorted(out_breaks), errs


SYS_SPLIT_V4 = """You split a long single-speaker passage into 2 or 3 balanced, coherent paragraphs.
Return ONLY a JSON array of segment IDs inside the passage where a new paragraph starts.
STRICT RULES:
- Choose ONLY from <allowed_break_ids>!
- Do NOT include the first segment ID of the passage.
- Aim for roughly equal paragraph lengths (each ~half or ~third of total words), at natural topic transitions.
- Never return fewer than K-1 breaks if valid choices exist."""


def rescue_long_ranges_v4(units, ranges, is_h, non_break, model=SUB_MODEL, max_words=200, workers=16):
    long_items = []
    for ri, (a, b) in enumerate(ranges):
        if b - a <= 2 or any(is_h[i] for i in range(a, b)):
            continue
        w = _words(units, a, b)
        if w > max_words:
            allowed = [k for k in range(a + 1, b) if non_break[k] and not is_h[k]]
            if allowed:
                k = 2 if w < 300 else 3
                long_items.append((ri, a, b, w, k, allowed))

    extra_breaks = set()

    def run_one(item):
        ri, a, b, w, k, allowed = item
        sub_txt = "\n".join(f'<S id="{j}">{units[j]}</S>' for j in range(a, b))
        allowed_set = set(allowed)
        allowed_txt = ", ".join(str(x) for x in allowed)
        user_p = (
            f"Length: {w} words. Split into {k} natural paragraphs (so {k - 1} internal break IDs).\n"
            f"<allowed_break_ids> {allowed_txt} </allowed_break_ids>\n"
            + sub_txt
        )
        for _ in range(3):
            try:
                raw, _ = api_clean.call_api(model, user_p, sys_p=SYS_SPLIT_V4, fewshot=[], max_tokens=800)
                t = raw.strip()
                if t.startswith("```"):
                    t = re.sub(r"^```(?:json)?\s*", "", t)
                    t = re.sub(r"\s*```$", "", t)
                p1, p2 = t.find("["), t.rfind("]")
                if p1 != -1 and p2 != -1:
                    t = t[p1:p2 + 1]
                arr = json.loads(t)
                brs = []
                for x in parse_int_ids(arr):
                    gx = x if x in allowed_set else (a + x if (a + x) in allowed_set else None)
                    if gx is not None and gx not in brs:
                        brs.append(gx)
                brs.sort()
                # Verify piece sizes: no piece < 18w, prefer splits that actually reduce max width below w
                if brs:
                    bnds = [a] + brs + [b]
                    sizes = [_words(units, bnds[i], bnds[i + 1]) for i in range(len(bnds) - 1)]
                    if all(s >= 18 for s in sizes) and max(sizes) < w:
                        return brs
            except Exception:
                pass
        # Deterministic fallback: pick best allowed break near midpoint(s)
        if k == 2:
            mid_w = w / 2
            best_k_pt = min(allowed, key=lambda x: abs(_words(units, a, x) - mid_w))
            if 18 <= _words(units, a, best_k_pt) and 18 <= _words(units, best_k_pt, b):
                return [best_k_pt]
        return []

    if long_items:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            for brs in ex.map(run_one, long_items):
                extra_breaks.update(brs)

    # Recompute ranges and run a second pass on any still > 220w
    all_b = sorted(set([r[0] for r in ranges] + list(extra_breaks)))
    n = len(units)
    new_ranges = []
    for i, a in enumerate(all_b):
        b = all_b[i + 1] if i + 1 < len(all_b) else n
        new_ranges.append((a, b))
    still = []
    for a, b in new_ranges:
        w = _words(units, a, b)
        if w > 215 and b - a >= 4 and not any(is_h[i] for i in range(a, b)):
            allowed = [k for k in range(a + 1, b) if non_break[k] and not is_h[k]]
            if allowed:
                mid_w = w / 2
                best_pt = min(allowed, key=lambda x: abs(_words(units, a, x) - mid_w))
                if 20 <= _words(units, a, best_pt) and 20 <= _words(units, best_pt, b):
                    still.append(best_pt)
    extra_breaks.update(still)
    return sorted(extra_breaks), 0


def _augment_long_unbreakable_spans(units, breaks, non_break, non_break_relax, is_h, max_span_words=205):
    """For spans between forced/turn/topic breaks that exceed max_span_words without enough
    strict breakable points, add relaxed breakable points so walls are split at phrase boundaries."""
    n = len(units)
    bnds = sorted(set(b for b in breaks if 0 <= b < n))
    added = []
    for idx in range(len(bnds)):
        a = bnds[idx]
        b = bnds[idx + 1] if idx + 1 < len(bnds) else n
        w = _words(units, a, b)
        if w <= max_span_words or any(is_h[j] for j in range(a, b)):
            continue
        if w < max_span_words * 1.25:
            continue  # Prefer a slightly larger clean paragraph over an ugly mid-clause fragment
        k = max(1, round(w / 135))
        # Tier A: strict breakable; Tier B: non_break_relax starting with uppercase or number; Tier C: any non_break_relax
        rel_b_all = [x for x in range(a + 2, b - 1) if non_break_relax[x]]
        rel_cap = []
        for x in rel_b_all:
            s_clean = re.sub(r'^[\s"\'\u201c\u2018\'\(\[\u2014\u2013\-]+', "", units[x].strip())
            ft = s_clean.split(" ")[0] if s_clean else ""
            al = re.sub(r"[^A-Za-z]", "", ft)
            if (al and al[0].isupper()) or ft == "I" or ft[:1].isdigit():
                rel_cap.append(x)
        strict_pts = [x for x in range(a + 2, b - 1) if non_break[x]]
        cand_pool = strict_pts + rel_cap if (strict_pts or rel_cap) else rel_b_all
        chosen = []
        for frac_idx in range(1, k + 1):
            target_w = w * frac_idx / (k + 1)
            if not cand_pool:
                break
            best_pt = min(cand_pool, key=lambda x: abs(_words(units, a, x) - target_w))
            trial = sorted(set(chosen + [best_pt]))
            full_b = [a] + trial + [b]
            if all(_words(units, full_b[j], full_b[j + 1]) >= 42 for j in range(len(full_b) - 1)):
                chosen = trial
        added.extend(chosen)
    return added


def run_pipeline_v4(units, explicit, labels, heading_flags, sent_end_flags, arrow_cue, non_break, non_break_relax=None,
                    model=None, workers=12):
    if non_break_relax is None:
        non_break_relax = non_break
    t0 = time.time()
    n = len(units)
    if n == 0:
        return [], {"words": 0, "paras": 0, "errs": 0}
    model = model or CAND_MODEL
    errs = 0
    is_h = list(heading_flags)

    forced = {0}
    for i in range(n):
        if is_h[i]:
            forced.add(i)
            if i + 1 < n:
                forced.add(i + 1)
        # Also keep short standalone audio cues like "(upbeat music)" on their own
        s = units[i].strip()
        if not is_h[i] and "♪" not in s and 1 <= len(s.split()) <= 6:
            if re.fullmatch(r"[\(\[](?:upbeat\s+|intro\s+|outro\s+|theme\s+)?(?:music|applause|cheering|laughter)\.?[\)\]]", s, re.I):
                prev = units[i - 1].strip() if i > 0 else ""
                if i == 0 or is_h[i - 1] or prev.endswith((".", "?", "!")):
                    is_h[i] = True
                    forced.add(i)
                    if i + 1 < n:
                        forced.add(i + 1)

    roster, cues, is_monologue = gst.discover_roster(units, is_h, explicit, labels, model=model)
    t1 = time.time()

    if is_monologue and len(roster) == 1:
        maj = ["A" if not is_h[i] else "HDG" for i in range(n)]
    else:
        maj, conf, _, e1 = gst.tag_units_global(
            units, is_h, explicit, labels, roster, cues, is_monologue,
            model=model, win_units=40, stride=28, ctx_units=8, workers=workers,
        )
        errs += e1
    t2 = time.time()

    br_turn, tags = build_turn_breaks_v4(units, is_h, maj, non_break, arrow_cue)

    # Interior speaker-change discovery inside long turns (also run on monologues with roster >= 2
    # so audience Q&A / co-presenter sections aren't missed; skip only pure 1-speaker solo talks)
    interior_added = []
    if not (is_monologue and len(roster) <= 1):
        interior_added, e_ir = discover_interior_breaks(
            units, is_h, br_turn, tags, roster, cues, model=model, min_turn_words=65,
            win_units=28, stride=18, ctx_units=6, workers=workers, breakable=non_break,
        )
        errs += e_ir
        if interior_added:
            br_turn = sorted(set(br_turn) | set(interior_added))

    sb_final, e2 = subtopic_breaks_v4(
        units, br_turn, is_h, non_break, SUB_MODEL,
        max_single_words=138, window_target_words=330, target_para_words=105, workers=workers,
    )
    errs += e2
    t3 = time.time()

    br_all = sorted(set(sb_final) | forced)
    ranges = []
    for i, a in enumerate(br_all):
        b = br_all[i + 1] if i + 1 < len(br_all) else n
        ranges.append((a, b))
    extra_rescue = rescue_long_ranges_v4(units, ranges, is_h, non_break, model=SUB_MODEL, max_words=200, workers=workers)
    extra_breaks = extra_rescue[0] if isinstance(extra_rescue, tuple) else extra_rescue
    errs += extra_rescue[1] if isinstance(extra_rescue, tuple) else 0

    # Also merge relaxed-breakable points into non_break set ONLY where needed for long unbreakable spans
    # so final paragraph filtering keeps them.
    pre_b = sorted(set(r[0] for r in ranges) | set(extra_breaks) | forced)
    added_relax = _augment_long_unbreakable_spans(units, pre_b, non_break, non_break_relax, is_h, max_span_words=195)
    if added_relax:
        non_break = list(non_break)
        for p in added_relax:
            non_break[p] = True
        extra_breaks = list(set(extra_breaks) | set(added_relax))

    final_breaks = sorted(set(r[0] for r in ranges) | set(extra_breaks) | forced)
    # Guarantee every non-heading paragraph break is on a clean breakable boundary.
    # (Turn breaks from build_turn_breaks_v4 / interior_resolve are already breakable, except
    # explicit label starts which are also breakable.)
    clean_final = []
    for b in final_breaks:
        if b == 0:
            continue
        if is_h[b] or is_h[b - 1] or non_break[b]:
            clean_final.append(b)
    final_breaks = [0] + sorted(set(clean_final))

    paras = []
    for i, a in enumerate(final_breaks):
        b = final_breaks[i + 1] if i + 1 < len(final_breaks) else n
        paras.append(" ".join(units[a:b]))

    pw = sorted(len(p.split()) for p in paras)
    tag_counts = Counter(tags)
    stats = {
        "words": sum(len(u.split()) for u in units),
        "units": n,
        "roster": [(r["tag"], r["role"], r["name"], r["labels"]) for r in roster],
        "monologue": is_monologue,
        "turns": len(br_turn),
        "interior_added": len(interior_added),
        "paras": len(paras),
        "pw_p10": pw[int(len(pw) * 0.10)] if pw else 0,
        "pw_p50": pw[len(pw) // 2] if pw else 0,
        "pw_p90": pw[int(len(pw) * 0.90)] if pw else 0,
        "pw_max": pw[-1] if pw else 0,
        "gt220": sum(1 for w in pw if w > 220),
        "tag_counts": dict(tag_counts),
        "errs": errs,
        "dt_roster": round(t1 - t0, 1),
        "dt_spk": round(t2 - t1, 1),
        "dt_sub": round(t3 - t2, 1),
        "dt": round(time.time() - t0, 1),
    }
    return paras, stats, final_breaks, tags, br_turn
