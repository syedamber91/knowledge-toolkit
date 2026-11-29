"""Offline tests for scripts/nim_delegate.py (no network, no key needed)."""
import importlib.util
import json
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


# --- open items 1-3 (2026-11-28): longer wait on 429, per-tier timeout, medium default ---
def too_many(retry_after=None):
    """A fake HTTP 429, optionally carrying a Retry-After header."""
    headers = {"Retry-After": retry_after} if retry_after else {}
    return urllib.error.HTTPError(nim.API_URL, 429, "Too Many Requests", headers, None)


def replies_from(items):
    """A fake sender that raises or returns the given items in order."""
    items = iter(items)

    def sender(req):
        item = next(items)
        if isinstance(item, Exception):
            raise item
        return item
    return sender


def test_429_waits_the_retry_after_seconds(monkeypatch):
    waits = []
    monkeypatch.setattr(nim.time, "sleep", waits.append)
    assert nim.ask_one_model("m", "hi", "key", replies_from([too_many("17"), fake_reply("ok")])) == "ok"
    assert waits == [17]


def test_429_without_header_backs_off_longer_each_time(monkeypatch):
    waits = []
    monkeypatch.setattr(nim.time, "sleep", waits.append)
    with pytest.raises(RuntimeError, match="429"):
        nim.ask_one_model("m", "hi", "key", replies_from([too_many()] * nim.RETRIES_PER_MODEL))
    assert len(waits) == nim.RETRIES_PER_MODEL - 1
    assert waits[0] > nim.WAIT_SECONDS              # longer than a normal retry
    assert waits == sorted(waits)                    # and growing
    assert max(waits) <= nim.MAX_WAIT_SECONDS


def test_a_huge_retry_after_is_capped(monkeypatch):
    waits = []
    monkeypatch.setattr(nim.time, "sleep", waits.append)
    nim.ask_one_model("m", "hi", "key", replies_from([too_many("100000"), fake_reply("ok")]))
    assert waits == [nim.MAX_WAIT_SECONDS]


def test_each_tier_sends_its_own_timeout(monkeypatch):
    seen = {}

    def fake_send(req, timeout):
        seen["timeout"] = timeout
        return fake_reply("ok")

    monkeypatch.setattr(nim, "send", fake_send)
    for tier in nim.TIERS:
        nim.delegate(tier, "hi", "key")
        assert seen["timeout"] == nim.TIMEOUTS[tier]
    assert nim.TIMEOUTS["heavy"] >= 360  # the slow heavy backup needs about 360 s


def test_medium_is_the_default_tier():
    model, _ = nim.delegate(None, "hi", "key", sender=lambda req: fake_reply("ok"))
    assert nim.DEFAULT_TIER == "medium"
    assert model == nim.TIERS["medium"][0]


def test_cli_without_a_tier_uses_medium(monkeypatch, tmp_path):
    prompt = tmp_path / "p.txt"
    prompt.write_text("hi")
    used = []

    def fake_delegate(tier, text):
        used.append(tier)
        return "m", "ok"

    monkeypatch.setattr(nim, "delegate", fake_delegate)
    assert nim.main(["nim_delegate.py", str(prompt)]) == 0
    assert used == ["medium"]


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


# --- hard jobs: each checker must accept a right answer and reject the traps ---
hard = bench.hard


def test_long_report_is_long_and_has_every_planted_fact():
    assert len(hard.LONG_REPORT) > 15000
    for _, fact in hard.PLANTED:
        assert fact in hard.LONG_REPORT


def test_long_extract_checker_catches_traps():
    right = {"latest_fy26_revenue_guidance_cr": 4870, "pune_utilisation_pct": 72,
             "latest_order_book_cr": "2,340".replace(",", ""), "latest_order_book_date": "31 December"}
    assert hard.check_long_extract(json.dumps(right))
    for key, trap in [("latest_fy26_revenue_guidance_cr", 5100),  # old guidance
                      ("pune_utilisation_pct", 81),               # peer company
                      ("latest_order_book_cr", 2100)]:            # old order book
        assert not hard.check_long_extract(json.dumps(dict(right, **{key: trap})))


def test_summary_checker():
    good = ("- FY26 revenue guidance was cut to Rs 4,870 crore after a slowdown.\n"
            "- The Pune plant ran at 72% utilisation in Q3.\n"
            "- The order book reached Rs 2,340 crore by 31 December.")
    assert hard.check_summary(good)
    assert not hard.check_summary(good.replace("cut", "very much cut"))  # banned word
    assert not hard.check_summary(good + "\n- extra bullet")              # 4 bullets
    assert not hard.check_summary(good.replace("4,870", "5,100"))         # old figure
    long_line = "- " + " ".join(["word"] * 21)
    assert not hard.check_summary("\n".join([long_line] + good.splitlines()[1:]))


def test_multihop_checker():
    assert hard.check_multihop('{"roce_pct": 20.0, "interest_cover": 4.3, "passes": true}')
    # classic mistakes: closing CE instead of average, EBITDA instead of EBIT
    assert not hard.check_multihop('{"roce_pct": 19.1, "interest_cover": 4.3, "passes": true}')
    assert not hard.check_multihop('{"roce_pct": 25.6, "interest_cover": 5.5, "passes": true}')
    assert not hard.check_multihop('{"roce_pct": 20.0, "interest_cover": 4.3, "passes": "yes"}')


def test_bugfix_checker_rejects_the_buggy_original_and_accepts_a_fix():
    assert not hard.check_bugfix("```python\n" + hard.BUGGY + "```")
    fixed = (hard.BUGGY
             .replace("int(h) * 60 +", "int(h) * 3600 +")
             .replace("[A-Z]{3,6}", "[A-Z][A-Z0-9]{2,5}")
             .replace("secs(b)))", "secs(b or a)))"))
    assert hard.check_bugfix("```python\n" + fixed + "```")


GOOD_CALC = '''
def calc(expr):
    tokens = [c for c in expr if c != " "]
    pos = [0]
    def peek():
        return tokens[pos[0]] if pos[0] < len(tokens) else None
    def take():
        pos[0] += 1
        return tokens[pos[0] - 1]
    def number():
        start = pos[0]
        while peek() is not None and (peek().isdigit() or peek() == "."):
            take()
        return float("".join(tokens[start:pos[0]]))
    def factor():
        if peek() == "-":
            take()
            return -factor()
        if peek() == "(":
            take()
            value = expr_()
            take()
            return value
        return number()
    def term():
        value = factor()
        while peek() in ("*", "/"):
            value = value * factor() if take() == "*" else value / factor()
        return value
    def expr_():
        value = term()
        while peek() in ("+", "-"):
            value = value + term() if take() == "+" else value - term()
        return value
    return expr_()
'''


def test_hard_code_checker():
    assert hard.check_hard_code("```python\n" + GOOD_CALC + "```")
    assert not hard.check_hard_code("```python\ndef calc(e):\n    return eval(e)\n```")
    assert not hard.check_hard_code("```python\ndef calc(e):\n    while True: pass\n```")  # timeout
