# Handoff: delegating jobs to free NVIDIA models (2026-11-28)

**Read this first if you are a Claude Code session that should start handing small jobs to the free
build.nvidia.com models, or that is picking up the open items below.** Status: built, measured and
documented in [PR #50](https://github.com/syedamber91/knowledge-toolkit/pull/50) (branch
`claude/vigilant-goodall-k5m164`). **Ongoing**: the helper works, the open items are not done. No keys,
hosts or personal details are in this file.

## TL;DR
- `scripts/nim_delegate.py <light|medium|heavy> prompt.txt` sends a prompt to a free NVIDIA model and
  falls back to a backup model when the first fails. It uses only Python's standard library.
- Measured on 8 script-checked job types × 3 rounds: **nemotron-3.5-lightning-30b (`medium`) passed all
  24 runs** and is the best value. bolt-e4b (`light`) is for simple jobs only. Real Opus work stays on Claude.
- Rules: public text only, code checks every answer, never a gate.

## Where everything is (read the file, don't re-derive it)
| Need | Read |
|---|---|
| Rules, setup checks, tiers, both benchmark tables, problems found, open items | [`docs/NIM-DELEGATION.md`](NIM-DELEGATION.md) |
| The helper (5 small functions, each with a docstring) | `scripts/nim_delegate.py` |
| The benchmark and the hard jobs with their checkers | `scripts/nim_benchmark.py`, `scripts/nim_hard_jobs.py` |
| Offline tests (15) | `tests/test_nim_delegate.py` |
| Repo-wide summary | `CLAUDE.md` → "Delegating to free NVIDIA models" |

## How to pick this up in a running session
1. **Get the files.** If PR #50 is merged, `git fetch origin main` and merge or rebase as usual. If it is
   not, read without merging: `git fetch origin claude/vigilant-goodall-k5m164`, then
   `git show FETCH_HEAD:docs/NIM-DELEGATION.md`. To use the scripts on your own branch, run
   `git checkout FETCH_HEAD -- scripts/nim_delegate.py scripts/nim_benchmark.py scripts/nim_hard_jobs.py tests/test_nim_delegate.py`.
2. **Check the environment.** `echo ${NVIDIA_API_KEY:+set}` must print `set`, and
   `curl -s -o /dev/null -w "%{http_code}\n" https://integrate.api.nvidia.com/v1/models` must print `200`.
   If the key is missing, ask the user, or use the credential form for host `integrate.api.nvidia.com`.
   Never ask for the key in chat. If the host is blocked, it needs adding to the environment's allowed hosts.
3. **Run the offline tests:** `python -m pytest tests/test_nim_delegate.py -q` should print 15 passed.
4. **Do a live smoke test** (sends one short public sentence):
   `echo "Reply with exactly: PONG" > /tmp/p.txt && python scripts/nim_delegate.py medium /tmp/p.txt`

## How to use it in your work
Before each job, ask three questions. Delegate only if all three answers are "yes":
1. **Is the text public or non-sensitive?** Not captured SOIC/Substack/Instagram content, nothing under
   `data/`, `output/` or `vault/`, no `.env` values, nothing licensed.
2. **Can code check the answer?** For example: JSON parses, tags are in a fixed list, tests pass, numbers
   appear in the source.
3. **Is it on the delegate list?** Tagging, extraction, reformatting, short functions, small bug fixes,
   format-strict summaries, or small maths with a known answer.

The pattern, in plain Python:

```python
model, answer = nim.delegate("medium", prompt)   # 1. hand the job over
if not my_check(answer):                          # 2. code checks the answer
    answer = do_it_myself()                       # 3. on failure, Claude does it
```

Tier choice: `light` for the simplest jobs (about 1 s). `medium` by default. `heavy` only if `medium`
fails your check. Say in your report when a delegated answer was used and how it was checked.

## Rules the owner set (keep following them)
1. Personal-use guardrails and the "local only" rule for documents in `CLAUDE.md` come first.
2. G2 (`soic_wiki/sector_gate.py`) and `verify_briefs.py` stay plain code. A delegated model never
   decides pass or fail, never writes a quote, and never touches a REF code.
3. Jev (advisory) and this delegation are separate things. Neither replaces the other or the tests.
4. The owner wants code a 15-year-old can follow: small functions, plain names, comments that say why.

## Gotchas that cost time (reusable)
- **"Thinking" models need room.** With `max_tokens` 1024, lightning returned an empty answer
  (`finish_reason=length`). Keep 8192.
- **A failing checker may be the checker's bug.** The first summary checker failed correct answers.
  Before blaming the model, write a test showing the checker accepts a right answer.
- **The slow backups (kimi, minimax) take 40-240 s per call.** The old flat 120 s timeout made them look broken (now 360 s for `heavy`)
  when they are only slow.
- **Running 4+ calls in parallel hit HTTP 429.** Space out calls on autopilot.
- **Long benchmark runs need splitting.** Run one model per background process (the recipe is in the
  doc, §7); a single sequential run hit a 10-minute tool limit.
- **The full test suite already has failures on `main`, not caused by this work.** 4 files fail to load
  (`vps_extraction` missing), and `test_soic_wiki_cli`, `test_soic_wiki_sector_gate`, `test_storm_cli`
  and `test_t6_models` fail. Install with `pip install -e ".[dev]"` first, or nearly everything fails to load.

## Open items (ongoing, in suggested order)
Items 1-4 were done on 2026-11-29 (`docs/NIM-DELEGATION.md` §5 and §8 record how):
1. ~~Back off longer on HTTP 429.~~ Done: `wait_before_retry` uses `Retry-After`, else 10/20/40 s, never over 60 s.
2. ~~Per-tier timeout.~~ Done: `TIMEOUTS` light 60 s, medium 120 s, heavy 360 s.
3. ~~Make `medium` the default.~~ Done: `delegate(None, ...)` and `nim_delegate.py prompt.txt` use medium.
4. ~~Real-job pilot.~~ Done: two annual-report page jobs from soic-ladder (120 calls); page tags 60/60 valid,
   unit captions 51/60 passed a verbatim check. Lesson: a substring check lets a partial copy through.
5. **Re-run the benchmark** when NVIDIA's model list changes (30 models on 2026-11-28), then update both
   tables in the doc and in `CLAUDE.md`.
6. `/graphify .` (the graph is stale after these commits).

## Not verified
- NVIDIA's free-tier rate limits and terms of use.
- Prompts much longer than ~25k characters.
- Any job type not in the benchmark.

## Suggested skills for the next session
`test-driven-development` (write the 429 test first), `verification-before-completion`, `ponytail` (keep
the helper small), `jev-checkpoint` (advisory review before calling a change done), `system-one` (when
choosing between code, Jev, a delegated NVIDIA model and Claude).
