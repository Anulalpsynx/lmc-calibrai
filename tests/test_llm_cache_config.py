import json

import pytest
from pydantic import BaseModel

from factory import llm as llm_mod
from factory.cache import LLMCache, request_key
from factory.config import FactoryConfig, ModelSpec, Profile


class Out(BaseModel):
    value: int


def _profile():
    a = ModelSpec(backend="openai_compatible", model="primary", base_url="http://x", requests_per_minute=10000)
    b = ModelSpec(backend="openai_compatible", model="fallback", base_url="http://x", requests_per_minute=10000)
    return Profile(name="t", tiers={"fast": [a, b], "strong": [a, b]})


def test_extract_json_variants():
    assert llm_mod.extract_json('{"a": 1}') == {"a": 1}
    assert llm_mod.extract_json('text\n```json\n{"a": 2}\n```\nmore') == {"a": 2}
    assert llm_mod.extract_json('noise {"a": 3} noise') == {"a": 3}
    with pytest.raises(ValueError):
        llm_mod.extract_json("no json here")


def test_cache_is_content_addressed(tmp_path):
    c = LLMCache(tmp_path)
    k = request_key({"b": 1, "a": [1, 2]})
    assert k == request_key({"a": [1, 2], "b": 1})
    c.put(k, {"x": 1})
    assert c.get(k) == {"x": 1}


def test_fallback_validation_retry_and_cache(tmp_path, monkeypatch):
    calls = []

    def fake(self, spec, messages):
        calls.append(spec.model)
        if spec.model == "primary":
            raise llm_mod.BackendError("429 quota per day", quota_exhausted=True)
        if len([c for c in calls if c == "fallback"]) == 1:
            return "not json at all", {}
        return '```json\n{"value": 7}\n```', {"input_tokens": 3, "output_tokens": 2}

    monkeypatch.setattr(llm_mod.LLM, "_call", fake)
    monkeypatch.setattr(llm_mod.time, "sleep", lambda s: None)
    L = llm_mod.LLM(_profile(), tmp_path / "cache", tmp_path / "usage.jsonl", usage_cap=10)
    out = L.complete([{"role": "user", "content": "x"}], Out, "fast", "s")
    assert out.value == 7
    assert calls[0] == "primary" and calls.count("fallback") == 2
    # second call is served from cache, and replay mode works without any backend
    R = llm_mod.LLM(_profile(), tmp_path / "cache", tmp_path / "usage2.jsonl", replay=True)
    assert R.complete([{"role": "user", "content": "x"}], Out, "fast", "s").value == 7
    with pytest.raises(llm_mod.ReplayMiss):
        R.complete([{"role": "user", "content": "other"}], Out, "fast", "s")
    log = [json.loads(ln) for ln in (tmp_path / "usage.jsonl").read_text().splitlines()]
    assert any(r["status"] == "invalid_json" for r in log)


def test_usage_cap(tmp_path, monkeypatch):
    monkeypatch.setattr(llm_mod.LLM, "_call", lambda self, s, m: ('{"value": 1}', {}))
    L = llm_mod.LLM(_profile(), tmp_path / "c", tmp_path / "u.jsonl", usage_cap=1)
    L.complete([{"role": "user", "content": "a"}], Out, "fast", "s")
    with pytest.raises(llm_mod.UsageCapReached):
        L.complete([{"role": "user", "content": "b"}], Out, "fast", "s")


def test_config_validation(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("focus_areas: [parameter_types]\nnum_tasks: 5\n")
    cfg = FactoryConfig.load(p, seed=3)
    assert cfg.seed == 3 and cfg.focus_areas == ["parameter_types"]
    p.write_text("focus_areas: [nonsense]\n")
    with pytest.raises(Exception):
        FactoryConfig.load(p)
    p.write_text("num_tasks: 2\n")
    with pytest.raises(Exception):
        FactoryConfig.load(p)


def test_profiles_parse():
    from pathlib import Path

    for f in sorted(Path(__file__).parents[1].glob("profiles/*.yaml")):
        Profile.load(f)
