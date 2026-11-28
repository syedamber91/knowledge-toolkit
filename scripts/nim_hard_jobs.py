"""Harder benchmark jobs: meant to tell a "Sonnet-level" model from an "Opus-level" one.

Each job is (name, prompt, check). `check(reply)` returns True/False and is plain
code, never another model. All text here is made up, nothing captured.

  long_extract (Sonnet-type): find facts buried in a long report, with traps
  summary      (Sonnet-type): follow strict format rules while keeping key facts
  bugfix       (Sonnet-type): fix 3 planted bugs so hidden tests pass
  multihop     (Opus-type)  : combine 3 snippets, convert units, do the maths
  hard_code    (Opus-type)  : write an expression evaluator without eval()
"""
import json
import random
import re
import subprocess
import sys


# ---------- shared helpers ----------
def first_json(text):
    """Find the first {...} block in a reply and parse it (None if missing/broken)."""
    match = re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(match.group(0)) if match else None
    except json.JSONDecodeError:
        return None


def code_block(reply):
    """Pull the python code out of a ```python ... ``` block (or use the whole reply)."""
    match = re.search(r"```(?:python)?\n(.*?)```", reply, re.S)
    return match.group(1) if match else reply


def passes_tests(source, tests, seconds=10):
    """Run model code + our asserts in a SEPARATE Python process.

    Separate process + time limit = a buggy infinite loop can't freeze the benchmark.
    """
    try:
        done = subprocess.run(
            [sys.executable, "-I", "-c", source + "\n\n" + tests],
            capture_output=True, timeout=seconds,
        )
    except subprocess.TimeoutExpired:
        return False
    return done.returncode == 0


# ---------- job: long_extract ----------
FILLER = [
    "The board reviewed routine compliance matters during the quarter.",
    "Employee headcount was broadly stable across divisions.",
    "The company continued to invest in digital tools for its sales team.",
    "Raw material prices moved within a narrow band.",
    "Management discussed the industry outlook with analysts.",
    "Working capital cycles remained in line with the previous year.",
    "The audit committee met four times as scheduled.",
    "Export markets contributed a steady share of volumes.",
]

# (position in the document, sentence). Traps: an OLD guidance figure, an OLD
# order book, and a PEER company's utilisation that must NOT be picked.
PLANTED = [
    (40, "Early in the year management guided FY26 revenue of Rs 5,100 crore."),
    (95, "Orbit Ltd, a peer company, reported 81% utilisation at its own plant."),
    (130, "The order book stood at Rs 2,100 crore as of 30 September."),
    (190, "The Pune plant reached 72% utilisation in Q3."),
    (260, "The order book stood at Rs 2,340 crore as of 31 December."),
    (300, "After the demand slowdown, management revised FY26 revenue guidance to Rs 4,870 crore."),
]


def make_long_report(sentences=340, seed=7):
    """Build a long, boring report (same text every run) with facts planted inside."""
    rng = random.Random(seed)
    lines = [rng.choice(FILLER) for _ in range(sentences)]
    for spot, fact in PLANTED:
        lines[spot] = fact
    return " ".join(lines)


LONG_REPORT = make_long_report()
LONG_EXTRACT_PROMPT = (
    "Read this company report and answer in JSON with keys "
    "latest_fy26_revenue_guidance_cr, pune_utilisation_pct, latest_order_book_cr, "
    "latest_order_book_date. Use the MOST RECENT value when a figure was updated. "
    "Only this company's figures, not peers. Numbers as plain numbers.\n\n" + LONG_REPORT
)


def check_long_extract(reply):
    data = first_json(reply) or {}
    try:
        return (
            float(data["latest_fy26_revenue_guidance_cr"]) == 4870
            and float(data["pune_utilisation_pct"]) == 72
            and float(data["latest_order_book_cr"]) == 2340
            and "31 dec" in str(data["latest_order_book_date"]).lower()
        )
    except (KeyError, TypeError, ValueError):
        return False


# ---------- job: summary ----------
SUMMARY_PROMPT = (
    "Summarise this report in EXACTLY 3 bullet lines, each starting with '- ', "
    "each at most 20 words. Together they must mention the revised FY26 guidance "
    "(4,870), the Pune utilisation (72%) and the latest order book (2,340). "
    "Do not use the word 'very'. Output only the 3 bullets.\n\n" + LONG_REPORT
)


def check_summary(reply):
    lines = [l.strip() for l in reply.strip().splitlines() if l.strip()]
    if len(lines) != 3 or not all(l.startswith("- ") for l in lines):
        return False
    if any(len(l[2:].split()) > 20 for l in lines):
        return False
    text = " ".join(lines)
    if re.search(r"\bvery\b", text, re.I):
        return False
    # accept "4,870" or "4870". Mentioning the OLD 5,100 as context is fine
    # (first version banned it and wrongly failed correct summaries).
    plain = text.replace(",", "")
    return all(n in plain for n in ["4870", "72", "2340"])


# ---------- job: multihop ----------
MULTIHOP_PROMPT = """Three snippets about the same company, FY25:

Snippet A: "EBITDA for the year was Rs 1,05,000 lakh. Depreciation and amortisation was Rs 230 crore."
Snippet B: "Capital employed was Rs 3,900 crore at the start of the year and Rs 4,300 crore at the end."
Snippet C: "Finance costs for the year were Rs 190 crore."

Note: 1 crore = 100 lakh. EBIT = EBITDA minus depreciation and amortisation.
ROCE = EBIT / AVERAGE capital employed. Interest cover = EBIT / finance costs.
Our rule passes only if ROCE > 18% AND interest cover > 4.

Answer in JSON: {"roce_pct": number rounded to 1 decimal,
"interest_cover": number rounded to 1 decimal, "passes": true or false}"""


def check_multihop(reply):
    # EBIT = 1050 - 230 = 820; avg CE = 4100; ROCE = 20.0; cover = 820/190 = 4.3
    data = first_json(reply) or {}
    try:
        return (
            abs(float(data["roce_pct"]) - 20.0) <= 0.1
            and abs(float(data["interest_cover"]) - 4.3) <= 0.1
            and data["passes"] is True
        )
    except (KeyError, TypeError, ValueError):
        return False


# ---------- job: bugfix ----------
BUGGY = '''import re

def secs(hms):
    h, m, s = hms.split(":")
    return int(h) * 60 + int(m) * 60 + int(s)

def parse_refs(text):
    """Find citations like (PIPE 00:01:08) or (PIPE 00:01:08-00:01:22).

    A REF code is 3-6 characters: uppercase letters or digits, starting with a letter.
    Return a list of (ref, start_seconds, end_seconds). With one timestamp, end = start.
    """
    out = []
    for m in re.finditer(r"\\(([A-Z]{3,6}) (\\d\\d:\\d\\d:\\d\\d)(?:-(\\d\\d:\\d\\d:\\d\\d))?\\)", text):
        ref, a, b = m.groups()
        out.append((ref, secs(a), secs(b)))
    return out
'''
BUGFIX_PROMPT = (
    "This Python code has bugs: it does not do what its docstring says. Fix ALL "
    "of them. Reply with ONLY the full corrected code in one ```python block.\n\n"
    "```python\n" + BUGGY + "```"
)
BUGFIX_TESTS = """
assert parse_refs("see (PIPE 00:01:08) here") == [("PIPE", 68, 68)]
assert parse_refs("(OILA 01:00:00-01:00:30)") == [("OILA", 3600, 3630)]
assert parse_refs("(SOICA6 00:00:05)") == [("SOICA6", 5, 5)]
assert parse_refs("(6ABC 00:00:05) (AB 00:00:01)") == []
assert parse_refs("") == []
"""


def check_bugfix(reply):
    return passes_tests(code_block(reply), BUGFIX_TESTS)


# ---------- job: hard_code ----------
HARD_CODE_PROMPT = (
    "Write a Python function calc(expr: str) -> float that evaluates arithmetic "
    "with + - * /, parentheses, unary minus (like '-3' or '2*-3' or '-(1+2)') and "
    "spaces. Normal precedence, left to right for equal precedence. Do NOT use "
    "eval, exec, compile or the ast module. Reply with ONLY one ```python block."
)
HARD_CODE_TESTS = """
cases = {"2+3*4": 14, "(2+3)*4": 20, "-3+5": 2, "2*-3": -6, "10/4": 2.5,
         "2-3-4": -5, "8/2/2": 2, " 1 + 2 ": 3, "-(2+3)": -5, "2*(3+(4-1))": 12,
         "--2": 2, "3-(-2)": 5}
for expr, want in cases.items():
    got = calc(expr)
    assert abs(got - want) < 1e-9, (expr, got, want)
"""


def check_hard_code(reply):
    source = code_block(reply)
    if re.search(r"\b(eval|exec|compile)\s*\(|import\s+ast|from\s+ast", source):
        return False  # cheating the "no eval" rule
    return passes_tests(source, HARD_CODE_TESTS)


HARD_JOBS = [
    ("long_extract", LONG_EXTRACT_PROMPT, check_long_extract),
    ("summary", SUMMARY_PROMPT, check_summary),
    ("bugfix", BUGFIX_PROMPT, check_bugfix),
    ("multihop", MULTIHOP_PROMPT, check_multihop),
    ("hard_code", HARD_CODE_PROMPT, check_hard_code),
]
