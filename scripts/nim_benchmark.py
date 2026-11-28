"""Which NVIDIA tier can do which kind of job? Measure it, don't guess.

Three job types, each with an answer a SCRIPT can check (no model judges
another model):
  tag     ~ Haiku job  : pick tags from a fixed list
  extract ~ Sonnet job : pull exact numbers out of text into JSON
  code    ~ Opus job   : write a small function that must pass tests

Every model in every tier tries every job. Run it again whenever the model
list changes:   python scripts/nim_benchmark.py
All texts here are made up (public, nothing captured).
"""
import importlib.util
import json
import pathlib
import re
import time

HERE = pathlib.Path(__file__).parent
_spec = importlib.util.spec_from_file_location("nim_delegate", HERE / "nim_delegate.py")
nim = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nim)

TAGS = [
    "valuation", "quality-moat", "forensic", "growth-drivers", "cyclicality",
    "leverage-risk", "capital-allocation", "sector-macro", "technicals-timing",
    "position-sizing-portfolio", "behavioral-psychology", "company-case-study",
]


def first_json(text):
    """Find the first {...} block in a reply and parse it."""
    match = re.search(r"\{.*\}", text, re.S)
    return json.loads(match.group(0)) if match else None


# ---------- job 1: tagging ----------
TAG_TEXT = (
    "The company's debt-to-equity rose to 2.1 while interest cover fell below "
    "1.5x. Management keeps borrowing to fund acquisitions instead of paying "
    "down loans."
)
TAG_PROMPT = (
    "Pick 1 to 3 tags for the text from this list ONLY: %s.\n"
    'Answer as JSON: {"tags": [...]}\n\nText: %s' % (", ".join(TAGS), TAG_TEXT)
)


def check_tag(reply):
    data = first_json(reply) or {}
    tags = data.get("tags", [])
    in_vocab = bool(tags) and len(tags) <= 3 and all(t in TAGS for t in tags)
    return in_vocab and "leverage-risk" in tags


# ---------- job 2: extraction ----------
EXTRACT_TEXT = (
    "In FY25 revenue grew 18% to Rs 4,520 crore. EBITDA margin was 21.4%, "
    "down from 23.0% a year earlier. Net debt stood at Rs 610 crore."
)
EXTRACT_PROMPT = (
    "From the text, return JSON with keys revenue_cr, revenue_growth_pct, "
    "ebitda_margin_pct, prior_ebitda_margin_pct, net_debt_cr. Numbers only, "
    "copied exactly from the text.\n\nText: " + EXTRACT_TEXT
)
EXTRACT_WANT = {
    "revenue_cr": 4520, "revenue_growth_pct": 18, "ebitda_margin_pct": 21.4,
    "prior_ebitda_margin_pct": 23.0, "net_debt_cr": 610,
}


def check_extract(reply):
    data = first_json(reply) or {}
    try:
        return all(float(data[k]) == v for k, v in EXTRACT_WANT.items())
    except (KeyError, TypeError, ValueError):
        return False


# ---------- job 3: code ----------
CODE_PROMPT = (
    "Write a Python function merge_intervals(intervals) that takes a list of "
    "[start, end] pairs (maybe unsorted, maybe touching) and returns the merged "
    "list sorted by start. Touching intervals like [1,2] and [2,3] merge. "
    "Reply with ONLY one ```python code block, no explanation."
)
CODE_CASES = [
    ([], []),
    ([[1, 3]], [[1, 3]]),
    ([[8, 10], [1, 3], [2, 6]], [[1, 6], [8, 10]]),
    ([[1, 2], [2, 3]], [[1, 3]]),
    ([[1, 10], [2, 3], [4, 5]], [[1, 10]]),
    ([[5, 6], [1, 2]], [[1, 2], [5, 6]]),
]


def check_code(reply):
    match = re.search(r"```(?:python)?\n(.*?)```", reply, re.S)
    source = match.group(1) if match else reply
    space = {}
    try:
        exec(source, space)  # our own benchmark: model-written toy function
        fn = space["merge_intervals"]
        return all(fn([list(p) for p in given]) == want for given, want in CODE_CASES)
    except Exception:
        return False


JOBS = [
    ("tag", TAG_PROMPT, check_tag),
    ("extract", EXTRACT_PROMPT, check_extract),
    ("code", CODE_PROMPT, check_code),
]


ROUNDS = 3  # answers vary run to run even at temperature 0, so repeat


def run(only=None):
    """Benchmark every tier model, or just the ones named in `only`."""
    import os
    key = os.environ["NVIDIA_API_KEY"]
    models = only or sorted({m for tier in nim.TIERS.values() for m in tier})
    print("%-42s %-8s %-6s %s" % ("model", "job", "passed", "avg secs"))
    for model in models:
        for job, prompt, check in JOBS:
            passed, secs = 0, 0.0
            for _ in range(ROUNDS):
                start = time.time()
                try:
                    passed += bool(check(nim.ask_one_model(model, prompt, key)))
                except RuntimeError:
                    pass  # counts as a fail
                secs += time.time() - start
            print("%-42s %-8s %d/%d    %.1f" % (model, job, passed, ROUNDS, secs / ROUNDS))


if __name__ == "__main__":
    import sys
    run(sys.argv[1:])  # e.g.  python scripts/nim_benchmark.py nvidia/nemotron-3.5-bolt-e4b
