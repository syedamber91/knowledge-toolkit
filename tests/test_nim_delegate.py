"""Offline tests for scripts/nim_delegate.py (no network, no key needed)."""
import importlib.util
import pathlib
import urllib.error

import pytest

SCRIPT = pathlib.Path(__file__).parent.parent / "scripts" / "nim_delegate.py"
spec = importlib.util.spec_from_file_location("nim_delegate", SCRIPT)
nim = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nim)


def fake_reply(text):
    return {"choices": [{"message": {"content": text}}]}


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(nim.time, "sleep", lambda _s: None)


def test_first_model_answers():
    model, text = nim.delegate("light", "hi", "key", sender=lambda req: fake_reply(" ok "))
    assert model == nim.TIERS["light"][0]
    assert text == "ok"


def test_falls_back_when_first_model_fails():
    seen = []

    def sender(req):
        seen.append(req.data)
        if nim.TIERS["medium"][0].encode() in req.data:
            raise urllib.error.URLError("down")
        return fake_reply("from backup")

    model, text = nim.delegate("medium", "hi", "key", sender=sender)
    assert model == nim.TIERS["medium"][1]
    assert text == "from backup"


def test_empty_answer_counts_as_failure():
    with pytest.raises(RuntimeError, match="all models failed"):
        nim.delegate("heavy", "hi", "key", sender=lambda req: fake_reply(""))


def test_bad_tier_and_missing_key(monkeypatch):
    with pytest.raises(ValueError):
        nim.delegate("giant", "hi", "key")
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="NVIDIA_API_KEY"):
        nim.delegate("light", "hi")


def test_key_goes_in_header_not_body():
    req = nim.build_request("m", "secret prompt", "nvapi-abc")
    assert req.get_header("Authorization") == "Bearer nvapi-abc"
    assert b"nvapi-abc" not in req.data


def test_timeout_falls_back_to_next_model():
    import socket

    def sender(req):
        if nim.TIERS["heavy"][0].encode() in req.data:
            raise socket.timeout("slow")
        return fake_reply("backup")

    assert nim.delegate("heavy", "hi", "key", sender=sender)[1] == "backup"


# --- the benchmark's own checkers must be right, or its scores mean nothing ---
spec_b = importlib.util.spec_from_file_location("nim_benchmark", SCRIPT.parent / "nim_benchmark.py")
bench = importlib.util.module_from_spec(spec_b)
spec_b.loader.exec_module(bench)


def test_tag_checker():
    assert bench.check_tag('{"tags": ["leverage-risk", "capital-allocation"]}')
    assert not bench.check_tag('{"tags": ["debt"]}')  # not in the fixed list
    assert not bench.check_tag('{"tags": ["valuation"]}')  # misses the obvious tag
    assert not bench.check_tag("no json here")


def test_extract_checker_accepts_strings_and_numbers():
    good = '{"revenue_cr": "4520", "revenue_growth_pct": 18, "ebitda_margin_pct": 21.4,' \
           ' "prior_ebitda_margin_pct": "23.0", "net_debt_cr": 610}'
    assert bench.check_extract(good)
    assert not bench.check_extract(good.replace("610", "600"))
    assert not bench.check_extract('{"revenue_cr": "4,520"}')


def test_code_checker():
    right = (
        "```python\ndef merge_intervals(iv):\n    out = []\n"
        "    for s, e in sorted(iv):\n        if out and s <= out[-1][1]:\n"
        "            out[-1][1] = max(out[-1][1], e)\n        else:\n"
        "            out.append([s, e])\n    return out\n```"
    )
    assert bench.check_code(right)
    assert not bench.check_code(right.replace("s <= out", "s < out"))  # touching bug
