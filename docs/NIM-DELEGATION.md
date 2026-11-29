# Delegating jobs to free NVIDIA models (build.nvidia.com)

**Status:** working and measured (2026-11-28). Ongoing: the tier mapping below is the current best
evidence, not a final answer. Re-run the benchmark whenever NVIDIA's model list changes.

**One-line summary:** Claude stays the manager. For small jobs whose answer a script can check, Claude
can hand the job to a free NVIDIA-hosted model with `scripts/nim_delegate.py`, then check the answer
with code before using it.

---

## 1. Why this exists

A cloud Claude Code session running on autopilot does many small, repetitive jobs: tagging, pulling
numbers out of text, reformatting, small fixes. Several free models on build.nvidia.com can do these
jobs, so sending them there saves Claude tokens. The main session keeps running Claude, and nothing
here changes which model runs the session itself.

## 2. The rules (read before delegating anything)

1. **Only public or non-sensitive text.** The prompt leaves this machine and goes to NVIDIA. Never send
   captured content (SOIC transcripts or notes, paid Substack posts, anything under `data/`, `output/`,
   `vault/`), `.env` values, keys or licensed material. This follows the repo's guardrails in
   `CLAUDE.md` (Overview) and the "local only" PDF rule.
2. **A script checks every answer.** A delegated answer is a draft until code has checked it: does the
   JSON parse, are the tags in the fixed list, do the tests pass, do the numbers match the source.
3. **Never a gate.** The G2 cited-quote gate (`soic_wiki/sector_gate.py`) and `verify_briefs.py` stay
   plain deterministic code. A delegated model never decides pass or fail.
4. **When a checker accuses a model, check the checker first.** That happened in this work: see §6.
5. **Opus-type judgement stays on Claude.** That means design, synthesis across many files or sources,
   and anything where being wrong is costly and hard to check.

## 3. Setup

| Need | How | Check |
|---|---|---|
| API key | Free NVIDIA developer account on build.nvidia.com gives an `nvapi-...` key. Store it in the cloud environment's settings as `NVIDIA_API_KEY`, or use the credential form (`request_credential`) for host `integrate.api.nvidia.com`. **Never paste it into chat or commit it.** | `echo ${NVIDIA_API_KEY:+set}` prints `set` |
| Network | Host `integrate.api.nvidia.com` must be allowed by the environment's network policy | `curl -s -o /dev/null -w "%{http_code}\n" https://integrate.api.nvidia.com/v1/models` prints `200` |
| Python | Standard library only. No `openai` or `httpx` package needed | `python3 --version` (3.9+) |

Both checks passed in the session that built this (2026-11-28).

## 4. How to use it

```bash
# write the prompt to a file, then pick a tier
python scripts/nim_delegate.py light  prompt.txt   # answer on stdout, "# model: ..." on stderr
python scripts/nim_delegate.py medium prompt.txt
python scripts/nim_delegate.py heavy  prompt.txt
```

From Python:

```python
import importlib.util
spec = importlib.util.spec_from_file_location("nim", "scripts/nim_delegate.py")
nim = importlib.util.module_from_spec(spec); spec.loader.exec_module(nim)

model_used, answer = nim.delegate("medium", prompt_text)
# then CHECK `answer` with code before using it
```

How the script behaves (`scripts/nim_delegate.py`, about 120 lines, each function does one thing):

| Function | What it does |
|---|---|
| `build_request` | Builds the HTTP request. Key in the `Authorization` header, never in the body. `temperature=0`, `max_tokens=8192` |
| `send` | Sends it and parses the JSON reply. Timeout per tier (`TIMEOUTS`): light 60 s, medium 120 s, heavy 360 s |
| `pull_text` | Takes the answer text out. An empty answer counts as a failure and names `finish_reason` |
| `wait_before_retry` | How long to pause: 3 s after a normal error; after an HTTP 429 the `Retry-After` seconds, else 10, 20, 40 s; never over 60 s |
| `ask_one_model` | Tries one model 3 times, pausing `wait_before_retry` seconds between tries |
| `delegate` | Tries the tier's primary model, then its backup. Tier `None` means `medium` (`DEFAULT_TIER`); the command line also takes just a prompt file. Returns `(model_used, answer)` |

### Tiers

| Tier | Primary | Backup | Like |
|---|---|---|---|
| `light` | `nvidia/nemotron-3.5-bolt-e4b` | `nvidia/nemotron-3.5-lightning-30b-a3b` | Haiku |
| `medium` | `nvidia/nemotron-3.5-lightning-30b-a3b` | `minimaxai/minimax-m3.1-flash` | Sonnet |
| `heavy` | `nvidia/nemotron-3-ultra-550b-a55b` | `moonshotai/kimi-k3.1-pro` | Opus (small, checkable jobs only) |

## 5. Which job goes where (measured 2026-11-28)

| Job type | Send to | Evidence |
|---|---|---|
| Haiku-type: tagging from a fixed list, simple extraction, reformatting, short functions | `light` | bolt 9/9 easy, 1-3 s |
| Sonnet-type: long-document extraction, summaries with strict format rules, small bug fixes | `medium` | lightning 9/9 hard Sonnet-type jobs |
| Opus-type but small and self-contained: multi-step maths, a tricky function with tests | `medium` (faster) or `heavy` | lightning and ultra both 6/6 |
| Real Opus work: design, synthesis across many files, judgement calls | **Claude** | not measured; do not delegate |

### Benchmark results

Every job ran 3 times per model, and every answer was checked by a script (no model judged another).
Times are the average seconds per call.

**Easy jobs** (`python scripts/nim_benchmark.py`):

| Model | tag | extract | code |
|---|---|---|---|
| bolt-e4b | 3/3 · 0.6 s | 3/3 · 1.1 s | 3/3 · 2.7 s |
| lightning-30b | 3/3 · 5.7 s | 3/3 · 18.3 s | 3/3 · 4.7 s |
| ultra-550b | 3/3 · 11.7 s | **2/3** · 26.2 s | 3/3 · 7.3 s |
| minimax-m3.1 | 3/3 · 45.0 s | 3/3 · 46.3 s | 3/3 · 34.4 s |
| kimi-k3.1 | 3/3 · 42.8 s | 3/3 · 52.6 s | 3/3 · 46.9 s |

**Hard jobs** (`python scripts/nim_benchmark.py --hard`, defined in `scripts/nim_hard_jobs.py`):

| Model | long_extract | summary | bugfix | multihop | hard_code |
|---|---|---|---|---|---|
| bolt-e4b | 2/3 · 1 s | 3/3 · 1 s | 3/3 · 5 s | **1/3** · 7 s | **0/3** · 17 s |
| lightning-30b | 3/3 · 8 s | 3/3 · 8 s | 3/3 · 28 s | 3/3 · 8 s | 3/3 · 42 s |
| ultra-550b | 3/3 · 16 s | 3/3 · 13 s | 3/3 · 32 s | 3/3 · 14 s | 3/3 · 153 s |
| minimax-m3.1 | 3/3 · 27 s | 3/3 · 46 s\* | 3/3 · 41 s | 3/3 · 35 s | 2/3 · 112 s\* |
| kimi-k3.1 | 3/3 · 42 s | 3/3 · 92 s\* | 3/3 · 72 s | 3/3 · 42 s | 2/3 · 236 s\* |

\* Re-run with the fixed summary checker and a 360 s timeout. Each backup's one `hard_code` miss was a
network error (an HTTP 429 "Too Many Requests" and a dropped connection), not a wrong answer.

What the hard jobs test:

| Job | Like | What makes it hard | How the script checks it |
|---|---|---|---|
| `long_extract` | Sonnet | ~25k-character report. Facts are buried in filler, an old guidance figure was later revised, an old order book was later updated, and a peer company's numbers act as decoys | Exact values: 4870, 72, 2340, "31 Dec" |
| `summary` | Sonnet | Exactly 3 bullets, each 20 words or fewer, must keep 3 numbers, word "very" banned | Counts lines and words, looks for the numbers and the banned word |
| `bugfix` | Sonnet | A citation parser with 3 planted bugs: seconds maths, REF codes with digits like `SOICA6`, missing end time | Hidden asserts, run in a separate process |
| `multihop` | Opus | 3 snippets: convert lakh to crore, EBIT = EBITDA minus D&A, ROCE on **average** capital employed, interest cover, then a pass/fail rule | ROCE 20.0, cover 4.3 (±0.1), passes = true |
| `hard_code` | Opus | Arithmetic evaluator with precedence, brackets, unary minus, no `eval`/`exec`/`ast` | 12 hidden cases, 10 s limit, bans `eval` |

**What the numbers mean**

- **lightning-30b is the best value.** It is the only model that passed every job and stayed fast.
- **Bigger was not more accurate.** ultra-550b missed an easy extraction once, and took 2.5 minutes on
  `hard_code`.
- **bolt-e4b is for simple jobs only.** It is very fast, but it fails multi-step maths and the harder
  coding job.
- **The backups are right but slow and flaky.** They need a ~6-minute timeout, and they hit rate limits
  when several calls run at once.
- **Limit of the evidence:** these are made-up, self-contained jobs. They show what the models *can* do on
  checkable tasks. They do not show that any NVIDIA model can replace Claude on real, open-ended work.

### Real-job pilot (2026-11-28, open item 4)

Two jobs from a soic-ladder annual-report onboarding (ECLERX, CONCORDBIO, ADANIENT FY26; published report
text only), 120 calls on `medium`. Record and script: soic-ladder branch `onboard-nim-trial-2026-11-28`,
`docs/idea/onboard/nim-trial/`.

| Job | Code check | Passed | Right when Claude read the page |
|---|---|---|---|
| Tag a page's statement type and basis from a fixed list | JSON parses, labels in the lists | 60/60 | 9 of 11 disagreements with the repo's own reader went to the model; it found real reader mislabels |
| Copy the unit caption word for word | answer is a verbatim substring of the page | 51/60 | 50 of 51; one partial copy slipped past a substring check |

Lessons: a "verbatim substring" check lets a partial copy through, so also check that the answer starts at
"(" and ends at ")". The model drops or adds special glyphs (a backtick standing for the rupee sign), and code
catches that. 1 call of 120 fell back to the backup. Median 6.2 s, max 139 s.

## 6. Problems found while building this (reusable lessons)

| Problem | Cause | Fix |
|---|---|---|
| lightning returned empty answers | It is a "thinking" model and spent all 1,024 tokens reasoning (`finish_reason=length`) | `max_tokens=8192`. The error message now names `finish_reason` |
| A network timeout would crash on Python 3.9 | `socket.timeout` is not `TimeoutError` before 3.10 | Catch `OSError` (covers `URLError`, `HTTPError`, timeouts) |
| `z-ai/glm-5.3-flash` timed out | Model unresponsive on 2026-11-28 | Removed from the tiers |
| Correct summaries scored 0/3 | **Checker bug**: it banned any mention of the old 5,100 figure, which the prompt never forbade | Rule removed. A test proves the checker now accepts that answer |
| Slow backups "failed" `hard_code` | A 120 s timeout cut off still-thinking models | Re-ran with 360 s. They are right but slow |
| A 10-minute benchmark run got killed | One process ran every model in a row, slowest first | Pass model names to run them as parallel processes |
| Model-written code could hang the benchmark | Code ran inside the benchmark process | Runs in a separate `python -I` process with a 10 s limit |

## 7. Files

| File | Purpose |
|---|---|
| `scripts/nim_delegate.py` | The helper. Tiers, fallback, retry |
| `scripts/nim_benchmark.py` | Runs jobs × models × 3 rounds. `--hard` for the hard set, model names to run a subset |
| `scripts/nim_hard_jobs.py` | The 5 hard jobs and their checkers |
| `tests/test_nim_delegate.py` | 15 offline tests: fallback, timeouts, empty replies, key placement, and every checker accepting a right answer while rejecting the traps |

Re-run commands (one parallel process per model, so the slow ones don't hold up the rest):

```bash
python -m pytest tests/test_nim_delegate.py -q
for m in nvidia/nemotron-3.5-bolt-e4b nvidia/nemotron-3.5-lightning-30b-a3b nvidia/nemotron-3-ultra-550b-a55b minimaxai/minimax-m3.1-flash moonshotai/kimi-k3.1-pro; do python scripts/nim_benchmark.py --hard "$m" > "/tmp/bench-$(basename $m).txt" 2>&1 & done; wait; cat /tmp/bench-*.txt
```

## 8. Open items (ongoing work)

1. ~~Back off longer on HTTP 429.~~ **Done 2026-11-28** (`wait_before_retry`, 3 offline tests with a fake 429).
2. ~~Per-tier timeout.~~ **Done 2026-11-28** (`TIMEOUTS`, heavy 360 s; offline test).
3. ~~Make `medium` the default tier.~~ **Done 2026-11-28** (`DEFAULT_TIER`; `delegate(None, ...)` and a prompt-only command line; 2 offline tests).
4. **Done 2026-11-28 (see §5, Real-job pilot).** ~~Real-job pilot.~~ Try `medium` on one real, public, script-checkable job from this repo's workflow,
   and compare it with what Claude produced. One candidate is the fixed 12-tag vocabulary pass, on
   public text only.
5. **Re-measure** when the model list changes. (2026-11-28 recheck: still 30 models, so not re-run; names not compared.) `GET /v1/models` listed 30 models on 2026-11-28.

## 9. Not verified

- Free-tier rate limits and terms of use (e.g. whether it is meant for prototyping only). They were not
  checked against NVIDIA's current docs. The 429 seen under 4 parallel calls shows a limit exists, but
  not its size.
- Behaviour with prompts much longer than ~25k characters.
- Any job type not listed in §5.
