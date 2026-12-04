"""One adapter for every model backend.

`LLM.complete(messages, schema, tier, stage)` returns a validated Pydantic object. It handles the
content-addressed cache, usage accounting and the usage cap, rate limiting, backoff on 429/5xx, an
ordered fallback chain per tier, and JSON repair (retry with the validation error appended, and
extraction from fenced blocks).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Type, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from .cache import LLMCache, request_key
from .config import ModelSpec, Profile

T = TypeVar("T", bound=BaseModel)


class UsageCapReached(RuntimeError):
    pass


class ReplayMiss(RuntimeError):
    pass


class BackendError(RuntimeError):
    def __init__(self, msg: str, retryable: bool = True, quota_exhausted: bool = False):
        super().__init__(msg)
        self.retryable = retryable
        self.quota_exhausted = quota_exhausted


_FENCE = re.compile(r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```", re.S)


def extract_json(text: str):
    """Parse JSON from a model answer: whole text, fenced block, or outermost braces."""
    text = text.strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    for m in _FENCE.finditer(text):
        try:
            return json.loads(m.group(1))
        except Exception:
            continue
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        return json.loads(text[start : end + 1])
    raise ValueError("no JSON object found in model output")


class LLM:
    def __init__(
        self,
        profile: Profile,
        cache_dir: str | Path,
        usage_log: str | Path,
        usage_cap: int = 300,
        replay: bool = False,
    ):
        self.profile = profile
        self.cache = LLMCache(cache_dir)
        self.usage_log = Path(usage_log)
        self.usage_log.parent.mkdir(parents=True, exist_ok=True)
        self.usage_cap = usage_cap
        self.replay = replay
        self.calls_made = 0
        self._last_call: dict[str, float] = {}
        self._dead: set[str] = set()  # models whose daily quota is exhausted this run
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ public
    def complete(
        self,
        messages: list[dict],
        schema: Type[T],
        tier: str,
        stage: str,
        max_attempts: int = 3,
    ) -> T:
        request = {
            "stage": stage,
            "tier": tier,
            "profile": self.profile.name,
            "messages": messages,
            "schema": schema.__name__,
            "schema_def": schema.model_json_schema(),
        }
        key = request_key(request)
        cached = self.cache.get(key)
        if cached is not None:
            self._log(stage, tier, cached.get("backend"), cached.get("model"), True, cached.get("usage", {}), 0.0, "ok")
            return schema.model_validate(cached["parsed"])
        if self.replay:
            raise ReplayMiss(f"replay mode: no cached answer for stage={stage} key={key[:12]}")

        schema_hint = json.dumps(schema.model_json_schema(), separators=(",", ":"))
        convo = list(messages)
        convo[-1] = {
            "role": convo[-1]["role"],
            "content": convo[-1]["content"]
            + "\n\nReturn ONLY one JSON object (no prose) that validates against this JSON Schema:\n"
            + schema_hint,
        }
        last_err = ""
        for attempt in range(max_attempts):
            text, spec, usage, latency = self._call_chain(convo, tier, stage)
            try:
                parsed = schema.model_validate(extract_json(text))
            except (ValidationError, ValueError, json.JSONDecodeError) as e:
                last_err = str(e)[:2000]
                self._log(stage, tier, spec.backend, spec.model, False, usage, latency, "invalid_json")
                convo = convo + [
                    {"role": "assistant", "content": text[:20000]},
                    {
                        "role": "user",
                        "content": "Your answer did not validate: "
                        + last_err
                        + "\nReturn the corrected JSON object only.",
                    },
                ]
                continue
            record = {
                "key": key,
                "stage": stage,
                "tier": tier,
                "backend": spec.backend,
                "model": spec.model,
                "usage": usage,
                "request": request,
                "response_text": text,
                "parsed": parsed.model_dump(mode="json"),
            }
            self.cache.put(key, record)
            return parsed
        raise BackendError(f"{stage}: no valid JSON after {max_attempts} attempts: {last_err}", retryable=False)

    # ----------------------------------------------------------------- private
    def _call_chain(self, messages: list[dict], tier: str, stage: str):
        chain = self.profile.tiers.get(tier) or self.profile.tiers["fast"]
        errors = []
        for spec in chain:
            ident = f"{spec.backend}:{spec.model}"
            if ident in self._dead:
                continue
            for attempt in range(4):
                with self._lock:
                    if self.calls_made >= self.usage_cap:
                        raise UsageCapReached(f"usage cap of {self.usage_cap} model calls reached")
                    self.calls_made += 1
                self._throttle(spec)
                t0 = time.time()
                try:
                    text, usage = self._call(spec, messages)
                    latency = time.time() - t0
                    self._log(stage, tier, spec.backend, spec.model, False, usage, latency, "ok")
                    return text, spec, usage, latency
                except BackendError as e:
                    latency = time.time() - t0
                    self._log(stage, tier, spec.backend, spec.model, False, {}, latency, f"error: {str(e)[:200]}")
                    errors.append(f"{ident}: {e}")
                    if e.quota_exhausted:
                        self._dead.add(ident)
                        break
                    if not e.retryable:
                        break
                    time.sleep(min(60, 5 * 2**attempt))
        raise BackendError("all models in tier failed: " + " | ".join(errors[-6:]), retryable=False)

    def _throttle(self, spec: ModelSpec) -> None:
        ident = f"{spec.backend}:{spec.model}"
        gap = 60.0 / max(spec.requests_per_minute, 1)
        with self._lock:
            last = self._last_call.get(ident, 0.0)
            wait = last + gap - time.time()
            self._last_call[ident] = max(time.time(), last + gap)
        if wait > 0:
            time.sleep(wait)

    def _call(self, spec: ModelSpec, messages: list[dict]) -> tuple[str, dict]:
        if spec.backend == "openai_compatible":
            return self._openai(spec, messages)
        if spec.backend == "claude_code":
            return self._claude_code(spec, messages)
        if spec.backend == "anthropic_api":
            return self._anthropic(spec, messages)
        raise BackendError(f"unknown backend {spec.backend}", retryable=False)

    def _openai(self, spec: ModelSpec, messages: list[dict]) -> tuple[str, dict]:
        key = os.environ.get(spec.api_key_env or "", "") if spec.api_key_env else "none"
        if spec.api_key_env and not key:
            raise BackendError(f"env var {spec.api_key_env} is not set", retryable=False, quota_exhausted=True)
        body = {
            "model": spec.model,
            "messages": messages,
            "temperature": spec.temperature,
            "max_tokens": spec.max_tokens,
        }
        if spec.json_mode:
            body["response_format"] = {"type": "json_object"}
        try:
            r = httpx.post(
                spec.base_url.rstrip("/") + "/chat/completions",
                headers={"Authorization": f"Bearer {key}"},
                json=body,
                timeout=600,
            )
        except httpx.HTTPError as e:
            raise BackendError(f"transport: {e}")
        if r.status_code == 429:
            # Daily (or zero) quotas mark the model dead for this run; per-minute limits are retried.
            txt = r.text
            daily = "PerDay" in txt or "per day" in txt.lower() or "limit: 0," in txt
            m = re.search(r'"retryDelay":\s*"(\d+)', txt)
            if m and not daily:
                time.sleep(min(90, int(m.group(1)) + 1))
            qid = ",".join(sorted(set(re.findall(r'"quotaId":\s*"([^"]+)"', txt)))) or "unknown"
            raise BackendError(f"429 quota={qid} daily={daily}", quota_exhausted=daily)
        if r.status_code >= 500:
            raise BackendError(f"{r.status_code} {r.text[:300]}")
        if r.status_code >= 400:
            raise BackendError(f"{r.status_code} {r.text[:300]}", retryable=False, quota_exhausted=r.status_code == 404)
        try:
            data = r.json()
            text = data["choices"][0]["message"]["content"] or ""
        except Exception as e:  # malformed / empty answer
            raise BackendError(f"bad response: {e}: {r.text[:300]}")
        if not text.strip():
            raise BackendError("empty answer")
        u = data.get("usage") or {}
        return text, {"input_tokens": u.get("prompt_tokens", 0), "output_tokens": u.get("completion_tokens", 0)}

    def _claude_code(self, spec: ModelSpec, messages: list[dict]) -> tuple[str, dict]:
        exe = shutil.which("claude")
        if not exe:
            raise BackendError("claude CLI not found", retryable=False, quota_exhausted=True)
        if not (os.environ.get("CLAUDE_CODE_OAUTH_TOKEN") or os.environ.get("ANTHROPIC_API_KEY")):
            raise BackendError("no CLAUDE_CODE_OAUTH_TOKEN / ANTHROPIC_API_KEY", retryable=False, quota_exhausted=True)
        system = "\n".join(m["content"] for m in messages if m["role"] == "system")
        convo = "\n\n".join(
            ("USER: " if m["role"] == "user" else "ASSISTANT: ") + m["content"] for m in messages if m["role"] != "system"
        )
        cmd = [exe, "-p", "--output-format", "json", "--model", spec.model, "--tools", ""]
        if system:
            cmd += ["--system-prompt", system]
        p = subprocess.run(cmd, input=convo, capture_output=True, text=True, timeout=1200)
        try:
            data = json.loads(p.stdout)
        except Exception:
            raise BackendError(f"claude -p failed rc={p.returncode}: {p.stderr[:300]}")
        if data.get("is_error") or data.get("terminal_reason") == "api_error":
            msg = str(data.get("result", ""))[:300]
            raise BackendError(f"claude error: {msg}", quota_exhausted="limit" in msg.lower())
        u = data.get("usage") or {}
        return data.get("result", ""), {"input_tokens": u.get("input_tokens", 0), "output_tokens": u.get("output_tokens", 0)}

    def _anthropic(self, spec: ModelSpec, messages: list[dict]) -> tuple[str, dict]:
        key = os.environ.get(spec.api_key_env or "ANTHROPIC_API_KEY", "")
        if not key:
            raise BackendError("ANTHROPIC_API_KEY not set", retryable=False, quota_exhausted=True)
        system = "\n".join(m["content"] for m in messages if m["role"] == "system")
        body = {
            "model": spec.model,
            "max_tokens": spec.max_tokens,
            "system": system,
            "messages": [m for m in messages if m["role"] != "system"],
        }
        r = httpx.post(
            (spec.base_url or "https://api.anthropic.com") + "/v1/messages",
            headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
            json=body,
            timeout=600,
        )
        if r.status_code in (429, 529) or r.status_code >= 500:
            raise BackendError(f"{r.status_code} {r.text[:300]}")
        if r.status_code >= 400:
            raise BackendError(f"{r.status_code} {r.text[:300]}", retryable=False)
        data = r.json()
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
        u = data.get("usage") or {}
        return text, {"input_tokens": u.get("input_tokens", 0), "output_tokens": u.get("output_tokens", 0)}

    def _log(self, stage, tier, backend, model, cached, usage, latency, status) -> None:
        rec = {
            "ts": round(time.time(), 1),
            "stage": stage,
            "tier": tier,
            "backend": backend,
            "model": model,
            "cached": cached,
            "input_tokens": (usage or {}).get("input_tokens", 0),
            "output_tokens": (usage or {}).get("output_tokens", 0),
            "latency_s": round(latency, 2),
            "status": status,
        }
        with self._lock, self.usage_log.open("a") as f:
            f.write(json.dumps(rec) + "\n")
