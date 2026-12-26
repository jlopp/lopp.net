#!/usr/bin/env python3
"""Clean Venice API wrapper with global token-bucket rate limiting and robust 429/5xx retry.
- Disables Venice's default system prompt (include_venice_system_prompt=False) so task prompts stay clean.
- Disables reasoning/thinking tokens to minimize latency and cost.
- Enforces a process-wide request rate ceiling (default 14 req/s) to stay well clear of Cloudflare 1015 IP bans.
"""

import json
import os
import threading
import time
import urllib.error
import urllib.request

API_KEY = os.environ.get("VENICE_API_KEY") or os.environ.get("LLM_API_KEY")
API_URL = "https://api.venice.ai/api/v1/chat/completions"


class RateLimiter:
    def __init__(self, rps):
        self.rps = rps
        self.lock = threading.Lock()
        self.next_t = time.time()

    def set_rps(self, rps):
        with self.lock:
            self.rps = rps

    def acquire(self):
        with self.lock:
            now = time.time()
            t = max(now, self.next_t)
            self.next_t = t + 1.0 / self.rps
        wait = t - time.time()
        if wait > 0:
            time.sleep(wait)


GLOBAL_RL = RateLimiter(14.0)
STATS_LOCK = threading.Lock()
STATS = {
    "requests": 0,
    "retries_429": 0,
    "retries_other": 0,
    "errors_raised": 0,
    "prompt_tokens": 0,
    "cached_tokens": 0,
    "completion_tokens": 0,
    "cost_usd": 0.0,
}


def get_stats():
    with STATS_LOCK:
        return dict(STATS)


def call_api(model, user_p, sys_p=None, fewshot=None, max_tokens=4000, extra=None):
    if sys_p is None or fewshot is None:
        import speaker_pass as _sp
        if sys_p is None:
            sys_p = _sp.SYS_SP
        if fewshot is None:
            fewshot = _sp.FEWSHOT_SP

    msgs = [{"role": "system", "content": sys_p}]
    msgs.extend(fewshot)
    msgs.append({"role": "user", "content": user_p})

    payload = {
        "model": model,
        "messages": msgs,
        "temperature": 0.0,
        "max_tokens": max_tokens,
        "venice_parameters": {
            "include_venice_system_prompt": False,
            "disable_thinking": True,
        },
        "reasoning": {"effort": "none"},
    }
    if extra:
        vp = extra.get("venice_parameters")
        for k, v in extra.items():
            if k != "venice_parameters":
                payload[k] = v
        if vp:
            payload["venice_parameters"].update(vp)

    data = json.dumps(payload).encode("utf-8")
    last_err = None
    for attempt in range(12):
        GLOBAL_RL.acquire()
        req = urllib.request.Request(
            API_URL,
            data=data,
            headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                raw_b = resp.read()
            body = json.loads(raw_b.decode("utf-8"))
            with STATS_LOCK:
                STATS["requests"] += 1
                u = body.get("usage") or {}
                STATS["prompt_tokens"] += u.get("prompt_tokens", 0)
                STATS["completion_tokens"] += u.get("completion_tokens", 0)
                pd = u.get("prompt_tokens_details") or {}
                if pd.get("cached_tokens"):
                    STATS["cached_tokens"] += pd["cached_tokens"]
                c = body.get("cost") or {}
                if c.get("usd"):
                    STATS["cost_usd"] += c["usd"]

            choice = (body.get("choices") or [{}])[0]
            msg = choice.get("message") or {}
            content = msg.get("content") or ""
            if not content.strip():
                last_err = RuntimeError(f"Empty content (finish_reason={choice.get('finish_reason')})")
                time.sleep(1.0)
                continue
            return content, 0.0
        except urllib.error.HTTPError as e:
            body_txt = e.read().decode(errors="replace")
            last_err = RuntimeError(f"HTTP {e.code}: {body_txt[:160]}")
            if e.code == 429:
                with STATS_LOCK:
                    STATS["retries_429"] += 1
                ra = e.headers.get("Retry-After")
                try:
                    wait = float(ra)
                except Exception:
                    wait = min(60.0, (2.0 ** attempt) * 1.5)
                # Brief global slowdown on 429 to let Cloudflare cooldown clear
                GLOBAL_RL.set_rps(max(6.0, GLOBAL_RL.rps * 0.85))
                time.sleep(max(2.0, wait) + 0.5)
                continue
            elif e.code >= 500 or e.code == 408:
                with STATS_LOCK:
                    STATS["retries_other"] += 1
                time.sleep(min(30.0, 1.5 ** attempt))
                continue
            else:
                # 400 etc. — don't retry pointlessly, raise immediately
                with STATS_LOCK:
                    STATS["errors_raised"] += 1
                raise RuntimeError(f"HTTP {e.code}: {body_txt[:200]}") from None
        except Exception as e:
            last_err = e
            with STATS_LOCK:
                STATS["retries_other"] += 1
            time.sleep(min(30.0, 1.5 ** attempt))

    # Gradually restore rate limiter on outer caller? Keep conservative 10 rps after persistent trouble
    GLOBAL_RL.set_rps(10.0)
    with STATS_LOCK:
        STATS["errors_raised"] += 1
    raise last_err or RuntimeError("call_api failed after retries")
