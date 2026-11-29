# CLAUDE.md

Guidance for AI assistants working in this repository. For the human-facing
overview see [`README.md`](README.md); for deep dives see [`docs/`](docs/).

## START HERE — read the knowledge graph first

**Before exploring the codebase or planning any change, read the graphify
knowledge graph.** It is a pre-computed map of this repo — 6181 nodes / 9760
edges across 402 clustered communities (369 shown; refreshed 2026-10-03) — so you can orient in one read instead of
grepping around blind.

1. Read [`graphify-out/GRAPH_REPORT.md`](graphify-out/GRAPH_REPORT.md) — the
   god nodes (core abstractions like `media_core` unified vault builder,
   `MediaCatalog`, `SubstackCatalog`), community map, and cross-cutting edges.
2. For targeted lookups, query the graph instead of re-reading files:
   - `graphify query "how does substack auth work"` — BFS over `graph.json`
   - `graphify explain "MediaCatalog"` — a node and its neighbours
   - `graphify path "SOIC Crawler" "Obsidian Vault"` — shortest path between concepts
   - `graphify affected "media_core models"` — what a change would impact
3. Only after the graph has given you the lay of the land, start your actual
   reasoning/implementation.

The graph is committed (`graphify-out/graph.json` + `GRAPH_REPORT.md` +
`manifest.json`). A `.githooks/post-commit` hook (enable once per clone with
`git config core.hooksPath .githooks`) watches every commit and, when source
files change, **flags the graph as stale** (writes `graphify-out/.needs_update`
and prints a reminder) rather than auto-rebuilding — the pinned graphify's
`update` command is AST-only and would discard this curated semantic layer and
its community labels. To refresh properly, run `/graphify .` (re-extracts code
**and** docs, re-clusters, re-labels). Keep it current — it is the first thing
every session reads.

**Refreshed 2026-10-03** (562 files, ~928k words; AST for code + semantic pass over docs). It now covers
`soic_wiki`, the persona-wiki pipeline, `docs/reassessment/`, `knowledge/system-one/`, and
`media_core/pdf_text.py`. It deliberately **excludes `.claude/skills/`** (vendored third-party
skills, ~900k words) - graphify has no ignore file, so when refreshing, run detection, drop every
path under `.claude/skills/` from the file list, then continue; the AST step must run from a
script file (it uses multiprocessing). Ask for a skill's behaviour in its own `SKILL.md`, not the graph.
After every refresh run `python scripts/graphify_link_docs_to_code.py` - graphify keeps docs and code as two
islands (2 edges crossed), and this adds `doc -> code` edges where a doc node names a code file or function
(121 added on 2026-10-03; deterministic, skips ambiguous names, does not re-cluster so community labels
stay valid; `GRAPH_REPORT.md` counts predate it). Without it `/graphify path`/`explain` between a note and its
code comes back empty.

## SESSION DEFAULTS — precedence order

Added 2026-09-27 as a single findable answer to "how should I behave in
this repo," after an Opus-tier structural review found it stated only
near the very end of the file, after two other sub-projects' worth of
material. Nothing here is new policy — every line below already exists
elsewhere in this file; this section only ranks what wins on conflict.

**Precedence, highest first:**
1. **Guardrails** (Overview, below) — no DRM circumvention, no stored
   passwords, personal use only, nothing captured is ever committed.
2. **Citation/verification gates** — the persona-wiki pipeline's own G2
   (cited-quote verification, 80% threshold) and the `ms` reassessment
   corpus's `verify_briefs.py` check. These two are separate mechanisms
   that happen to share the name "G2" with a third, unrelated gate in the
   sibling `soic-ladder` repo's rulebook — see the caveman section below
   for the disambiguation. Never invent a threshold or a quote to satisfy
   either.
3. **Repo-specific process skills** (`soic-extract`, `substack-capture`,
   `youtube-capture`, `instagram-capture`, the persona-wiki pipeline's own
   rules).
4. **`karpathy-guidelines` / `ponytail`** — code-volume discipline.
5. **`/caveman` (full)** — the default communication style for this
   repo's sessions, per the `.claude/skills/caveman*/SKILL.md` section
   below. Invoke it near the start of a session unless the user has
   already said otherwise; "stop caveman" / "normal mode" reverts it.

**Never run `/caveman-compress` on this file, on any file under
`docs/reassessment/`, or on a persona-wiki concept/topic note** — those
carry citation-pinned quotes a lossy rewrite would damage.

## Overview

`knowledge-toolkit` is a **personal knowledge-capture toolkit**. It logs into
the user's own accounts, captures only the text those platforms openly render,
and builds cross-linked [Obsidian](https://obsidian.md) vaults so the material
can be explored as a graph. It also generates a database-internals "learning
pack" PDF that is verified by two persona agents.

Six independent toolkits live under `src/`, sharing a small `media_core`. Stack:
**Python 3.9+**, [Typer](https://typer.tiangolo.com/) CLIs, [Pydantic](https://docs.pydantic.dev/)
models, [Playwright](https://playwright.dev/) for browser sessions,
[Instaloader](https://instaloader.github.io/) for Instagram.

**Guardrails (non-negotiable):** no DRM circumvention (never download/decrypt
protected audio/video), no stored passwords (interactive/session-cookie auth
only), personal use only, and nothing captured is ever committed.

## Setup & commands

```bash
pip install -e ".[dev]"     # install package + dev (pytest) extras
playwright install chromium # needed for SOIC + Substack browser login
cp .env.example .env        # configure; never commit .env
pytest                      # run the test suite
```

- Tests live in `tests/` (`testpaths` set in `pyproject.toml`). The unit tests
  for extraction, parsing, topics, and vault building need **no login or
  network**; integration/e2e tests skip themselves without a live session.
- Five installed CLI entry points (`pyproject.toml` → `[project.scripts]`):
  `soic-toolkit`, `substack-toolkit`, `youtube-toolkit`, `web-toolkit`,
  `instagram-toolkit`.

> **README drift — trust the code, not the README.** The README still documents
> a `media-toolkit youtube/web` command. No such entry point exists. The real
> commands are `youtube-toolkit capture …` and `web-toolkit capture …` (each
> with a `build` subcommand). Treat `pyproject.toml` `[project.scripts]` and the
> `.claude/skills/*/SKILL.md` command blocks as authoritative for syntax.

## Repository layout

```
src/
  media_core/        # shared models, catalog store, topic vocab, unified vault builder, pdf_text.py (THE PDF reader)
  soic_toolkit/      # SOIC/Learnyst portal capture
  substack_toolkit/  # Substack publication capture
  youtube_toolkit/   # YouTube transcript capture
  web_toolkit/       # readable web-article capture
  instagram_toolkit/ # Instagram caption + metadata capture (Instaloader)
tests/               # pytest suite + fixtures/ (sample HTML/JSON; mostly offline)
docs/                # END_TO_END_PLAN, PORTAL_NOTES, LEARNING_PACK_VERIFICATION_WORKFLOW
scripts/             # generate_learning_pack.py (HTML→PDF learning pack)
.claude/             # agents/ and skills/ (see "`.claude/` assets" below)
.env.example         # config template
```

## The six toolkits

| Package | Captures | Auth model | Catalog | Default vault |
|---------|----------|-----------|---------|---------------|
| `soic_toolkit/` | Learnyst portal lessons | Interactive Playwright login → `.auth/state.json` | `data/content.json` | `./vault` (or `SOIC_VAULT_DIR`) |
| `substack_toolkit/` | Free + paid Substack posts | `substack.sid` cookie (from Chrome or login) | `data/substack.json` | `~/Documents/Obsidian Vault/Substack` |
| `youtube_toolkit/` | Video transcripts | none (public, via yt-dlp) | `data/media.json` | `MEDIA_VAULT_DIR` (Obsidian iCloud) |
| `web_toolkit/` | Readable articles | none (public HTML) | `data/media.json` (shared) | `MEDIA_VAULT_DIR` (shared) |
| `instagram_toolkit/` | Public post/reel captions + metadata (no media, no comment text) | `sessionid` cookie (from Chrome or login) — **use a burner account** | `data/media.json` (shared) | `MEDIA_VAULT_DIR` (shared) |
| `media_core/` | — (shared infra) | — | `data/media.json` | builds the unified YouTube+web+Instagram vault |

Per-package files follow a consistent shape:
- `cli.py` — Typer command (the installed entry point).
- `crawler.py` / `capture.py` — fetch logic; resumable and polite.
- `extract.py` — raw HTML/JSON → structured text/Markdown.
- `vault.py` (or `media_core/unified_vault.py`) — catalog → Obsidian notes.
- `models.py` — Pydantic schemas for the catalog.
- `config.py` — env + filesystem paths.

CLI flow is the same everywhere: **login (if any) → crawl/capture → build-vault**.

```bash
# SOIC
soic-toolkit login && soic-toolkit crawl --limit 5 && soic-toolkit build-vault
# Substack
substack-toolkit login --from-chrome && substack-toolkit crawl <handle> && substack-toolkit build-vault
# YouTube + web (share one catalog & vault)
youtube-toolkit capture "https://www.youtube.com/@<handle>/videos" --limit 5
web-toolkit capture "https://example.com/post"
youtube-toolkit build
# Instagram (shares the same catalog & unified vault; USE A BURNER ACCOUNT)
instagram-toolkit login --from-chrome
instagram-toolkit crawl <username> --limit 30
instagram-toolkit crawl-hashtag <tag> --limit 30
instagram-toolkit build
```

## Key conventions (reuse, don't reinvent)

- **Topic vocabulary is canonical and centralized.** The base lives in
  `src/substack_toolkit/topics.py`; `src/media_core/topics.py` reuses and
  extends it with software/system-design/AI terms. To recognize new topics,
  edit these files and rebuild the vault — do not add ad-hoc tagging elsewhere.
  The same topic (e.g. `dbt`) resolves to one shared `topics/<topic>.md` note
  across every source.
- **Resumable + polite by default.** Crawlers track already-captured URLs and
  skip them on resume, save the catalog incrementally after each item, and
  sleep a random 1.5–3.5s between requests. Preserve this when editing capture
  code. Test first with a small `--limit`.
- **Pydantic everywhere.** Every catalog is a validated Pydantic model in the
  package's `models.py`. Add fields there, not as loose dicts.
- **Obsidian output shape.** Notes have YAML frontmatter + body, are wired with
  `[[wikilinks]]`, roll up into MOC (Map-of-Content) notes, and cross-link via
  shared `topics/<topic>.md` notes.
- **Every vault builder implements the index + log + cross-links routing
  pattern — this is a standing requirement, not optional.** It's what lets an
  AI agent (or a human) route to the right note efficiently instead of
  re-scanning the whole vault. Three components, all required:
  1. **Index** — `Home.md` (+ per-source MOCs): what exists and roughly where.
     Already covered by the "Obsidian output shape" bullet above.
  2. **Log** (`Log.md`) — an **append-only** running history of *when* content
     was added or removed, distinct from the index (which only reflects
     current state). Implemented once in `media_core/unified_vault.py` as
     `_last_logged_total()` + `_log_ingest()` and reused/replicated across
     every vault builder (`soic_toolkit/vault.py`, `substack_toolkit/vault.py`,
     `media_core/unified_vault.py`'s `build_vault()` and `build_unified()`).
     Contract, do not deviate: parse the last entry's `(N total` to get the
     prior count (no separate state file); word the very first-ever entry as
     a **backfill** ("N item(s) already in vault (log started here)") — never
     claim pre-existing content was "just captured"; on later builds, append
     "N new item(s) captured" or "N item(s) removed" only when the total
     actually changed (never spam a duplicate entry on an unchanged rebuild);
     link `[[Log|Ingestion Log]]` from Home.md so it's discoverable.
  3. **Cross-links** — shared `topics/<topic>.md` notes (see the topic
     vocabulary bullet above) plus inline `[[wikilinks]]` in every note.
  **If you add a new vault builder (a new toolkit, a new content kind),
  implement all three from the start** — copy the `_log_ingest` pattern
  rather than reinventing it, and add the same 4-test shape (backfill wording,
  append-on-growth, skip-on-no-change, removed-item wording) to that module's
  test file. See `docs/superpowers/specs/2026-07-05-nate-herk-jack-roberts-persona-design.md`
  and the corresponding plan for the original design discussion of this
  pattern (it was reverse-engineered from Andrej Karpathy's "LLM knowledge
  base" idea, applied to this repo's vaults). Routing (index + log +
  cross-links) is only half of that idea — the other half is that a costlier
  model should do the final answer synthesis once routing narrows the field.
  The `vault-ask` skill (see `.claude/` assets below) implements that half.
- **PDFs are read ONLY through `media_core.pdf_text` — annual reports, filings,
  investor decks, concall transcripts, scans, anything.** Native text first
  (pypdf), OCR (LiteParse, local, `pip install -e '.[ocr]'`, Python >= 3.10) only
  on pages with no usable text layer. Why it is a rule: a plain PDF-to-text call
  silently returns an empty string for a scanned or image-only page, so the
  extraction "succeeds" with nothing in it (measured 2026-10-02 on 6 real
  filings: 18 of 58 facts lost, zero errors; LiteParse on every page fixed that
  but took 907 s on one annual report vs 15 s hybrid). `pdf_text` raises
  `OcrUnavailable` instead, and `PdfTextError` if nothing at all is recovered.
  - Code: `from media_core.pdf_text import extract_pdf_text` (`.pages[i].source`
    is `native` / `ocr` / `empty`; check `.ocr_pages` / `.empty_pages`).
  - Agents / skills / ad-hoc: `python -m media_core.pdf_text doc.pdf --out DIR`
    writes `DIR/p001.txt, p002.txt, ...` (the layout agents grep; 527-page report
    read in ~11 s). Then grep those files. **Do not** run `pdftotext`, `pypdf`,
    `pdfplumber`, `fitz`, `tesseract`, LlamaParse etc. directly, and do not feed
    a PDF to a model unread.
  - Enforced by `tests/test_pdf_ingest_guard.py`: pytest fails if any file under
    `src/`, `scripts/`, `mcp_servers/`, `webapp/backend/` or `.claude/` imports a
    PDF/OCR library (or shells out to `pdftotext` etc.) outside
    `src/media_core/pdf_text.py`. To change the reader, change that one file.
    One reasoned exemption (`EXEMPT` in that test): the vendored third-party
    `last30days` skill shells out to `pdftotext` for its optional corpus
    feature; never point it at a financial filing.
  - Known limit: OCR does not recover numbers drawn inside chart images (4 of 58
    facts in the spike). Treat chart slides as "needs a human or a vision pass".
  - Local only: documents never leave the machine. Sending a filing to a cloud
    parser (LlamaParse/LlamaExtract) is a separate, explicit decision, public
    documents only.
- **Gitignored outputs — never commit.** Per `.gitignore`: `.env`, `.auth/`,
  `data/`, `output/`, `vault/`. These hold sessions and captured content.

## Gotchas / hard-won knowledge

Each capture source has a matching skill with the full recipe — invoke it before
doing source-specific work.

- **Substack** (`/substack-capture`): only the `substack.sid` cookie proves an
  authenticated session — `substack.lli` is just a client-side hint. Paid access
  is **per publication**. A paid post returns a truncated preview marked
  `hidden: true`, so `body_accessible` is true only when the full body came back
  (non-empty body alone is not proof). Verify auth by fetching a known paid post
  with and without the cookie and comparing body length. Use `--free-only` for
  publications you only follow free.
- **YouTube** (`/youtube-capture`): transcripts use a **three-stage fallback** —
  yt-dlp VTT → pytubefix → youtube-transcript-api. Skip Shorts (≤60s) and
  no-transcript videos, marking their URLs seen so resume doesn't retry them.
  Never fabricate a transcript.
- **SOIC** (`/soic-extract`, `docs/PORTAL_NOTES.md`): the Learnyst "Bodhi"
  portal is Next.js + Web Components with **Shadow DOM** and a JS router (no
  `href` links). Pages only hydrate when authenticated, and **reloading a tab
  mid-extraction breaks hydration** — navigate with `location.href`, walk shadow
  roots, and poll for `bodhi-*` elements.
- **Instagram** (`/instagram-capture`, `docs/superpowers/specs/2026-07-04-instagram-toolkit-design.md`):
  Instaloader-backed, authenticated via the `sessionid` cookie imported from
  Chrome (same Keychain-decrypt as Substack). Captures **caption + metadata
  only** — Instaloader is configured with all `download_*` flags off, so no
  image/video/comment is ever fetched; the permalink is kept for manual visual
  review. **Use a burner account** — scraping risks a lockout. IG blocks fast
  scrapers even when logged in, so pace slowly (3–6s) and use small `--limit`;
  the crawler stops politely on a block and resumes on re-run. The
  `post_fetch` seam is injected in tests so extraction/crawl logic runs offline
  without Instaloader or a login. Requires `pip install instaloader` (in
  `pyproject.toml` deps).

## SOIC persona-wiki pipeline (sector synthesis + Phase C senses)

**Read this first if you touch anything under `src/soic_wiki/`,
`src/soic_senses/`, `src/soic_method/`, `configs/course_eligibility.yaml`,
`configs/sector_notebooks.yaml`, `scripts/sector_report.py`, or
`scripts/sync_notes_to_vault.py`.** This is a separate project from the
capture toolkits above: it builds a transcript-grounded "persona wiki" of
SOIC's investing method from the `learn.soic.in` corpus (`data/content.json`,
loaded via `soic_method.corpus.load_corpus()`), gates every generated note
against the raw transcripts so it can never hallucinate a quote, and
publishes the result into a separate repo, `learning-vault-invest`
(`wiki/personas/soic/`) — **not** into this repo's own vault.

### The original pipeline: Claude does the synthesis (map → propose → write → gate)

For the first ~19 "Level 6 Become a Sectoral Expert" sector modules, a Claude
subagent did all three thinking steps per sector, dispatched by hand each
time (there is no CLI/orchestrator for this path):

1. **`map_lesson`** (`soic_wiki/pipeline.py`) — one Claude call per lesson
   transcript, emitting timestamped `Beat` outlines (gist + offsets only,
   never fed forward as prose — the write stage always re-reads the raw
   `body_text` slice, so a beat's gist can never get quoted as if it were the
   instructor's own words).
2. **`propose_concepts`** (`soic_wiki/reduce.py`) — partitions a sector's
   beats into 3-7 concept slugs.
3. **Write** (`build_write_prompt` in `pipeline.py`) — one Claude call per
   concept, demanding `(REF HH:MM:SS)` / `(REF HH:MM:SS-HH:MM:SS)` citations
   for every quote/number, `"garbled"` / `"[likely X]"` annotation instead of
   silently fixing ASR errors, and a fixed `## The mechanism / ## Why it
   matters / ## Caveats and limits` structure.
4. **Gate** (`scripts/sector_report.py`, wraps `soic_wiki/gates.py`) —
   deterministic, zero-LLM: G1 (hapax/summary-inflation frequency check over
   uncited terms — informational), G2 (**cited-quote verification**: does
   each cited phrase actually appear, normalized, in the ref'd lesson's raw
   `body_text`? — the load-bearing gate, hard pass threshold **80%**), G3
   (zero citations pointing at an ineligible/guest lesson), G4 (hollow
   "excerpts don't support X" admissions — informational).

Convention per sector: intermediate artifacts (`lesson.json`, `map_prompt.txt`,
`beats_validated.json`, `propose_result.json`, `refs.json`, `write_prompts/`,
`notes/*.md`) live under `out/a5_<slug>/` — **gitignored scratch**, not
committed anywhere on its own. A REF code is a 3-6 letter mnemonic per lesson
(e.g. `PIPE`, `OILA`/`OILB` for a 2-lesson module), recorded in that sector's
`refs.json`.

### The NotebookLM-brain redesign: NotebookLM does the synthesis instead

Confirmed working end-to-end (14/14 modules passed, 2026-07-26) and now the
default approach for any new sector module. The insight: NotebookLM is
already paid for and used elsewhere in this ecosystem, so offloading the
*thinking* steps (concept partitioning + note writing) to it — while Claude
does only mechanical orchestration — cuts Claude token spend to a fraction of
the original pipeline's cost. Model tiering used for this rollout:
**Sonnet** for mechanical orchestration (REF-code assignment, notebook
creation, source upload, running the *unchanged* gates, vault sync),
**Opus-tier** for issuing the NotebookLM queries and consolidating the
freeform answer into the gates' expected format (not a blind regex parse),
**Fable** for periodic independent verification (see the pilot below).

```
Per sector module:
  1. Load lesson(s) from data/content.json (soic_method.corpus)
  2. assign_ref_codes() -- deterministic REF mnemonic per lesson, collision-
     avoiding against every REF code already used corpus-wide
     (soic_wiki.notebooklm_sector_pipeline)
  3. ensure_sector_notebook() -- create-or-reuse a NotebookLM notebook;
     configs/sector_notebooks.yaml persists slug -> notebook_id so a re-run
     never creates a duplicate
  4. seed_sector_sources() -- add_text_source() per lesson, titled
     "<REF> <lesson title>" (notebooklm_mcp has NO raw-file upload API --
     only pasted-text, URL, and Drive-doc sources exist, which is exactly
     why add_text_source with the raw transcript text is the ingestion path)
  5. ONE query: ask NotebookLM to partition the sector into 3-10 concepts,
     each with a Scope + Sources + Timestamps line (soic_senses.notebook_client
     .ask_notebook) -- consolidate the freeform answer into structured
     concepts (judgment step, not regex)
  6. ONE query PER CONCEPT: ask NotebookLM to write the note, demanding the
     exact same citation format/structure the Claude-authored pipeline used
     (see the exact wording rule below)
  7. Run the SAME UNCHANGED scripts/sector_report.py gates against
     NotebookLM's own prose -- this is the load-bearing invariant: swap the
     brain, keep the judge
  8. Bounded retry on gate failure (not yet needed in practice -- every
     module passed on the first try)
  9. scripts/sync_notes_to_vault.py -- sync + commit to the vault
     immediately per sector, not batched, so nothing sits as scratch
```

**The exact citation-format wording matters and has already bitten once.**
NotebookLM's native citation style is footnote-numbered (`[1]`, `[2-4]`), not
inline timestamps, so the write prompt must explicitly override this. Early
in the rollout one note used a malformed pattern throughout —
`(DECODA 00:01:08-DECODA 00:01:22)` (repeating the REF code before the
second timestamp) instead of `(DECODA 00:01:08-00:01:22)` — which broke the
G2 regex entirely for that file (0/13 quotes recognized as cited) even
though the underlying quotes/timestamps were genuine; a one-off `re.sub`
recovered it. Showing the model a "wrong, don't do this" example risks priming it to
reproduce exactly that pattern, so the fix was to state the correct format
more precisely instead (REF appears exactly once, immediately followed by
one or two `HH:MM:SS` values) rather than including the malformed example
in the prompt at all.

**Pilot-first discipline (already exercised, keep it for anything new).**
Before trusting this pipeline on a new corpus/course, run it on ONE small
module first and require: G2 ≥80% (the same hard threshold as every
Claude-authored batch), the citation format actually sticking, no source
upload silently truncating, and an independent second-model review (a
Fable-tier pass explicitly checking for fabricated/misattributed citations,
boilerplate "Caveats and limits" sections, and general-knowledge injection
that couldn't plausibly come from one lecture transcript) — that review
should **sign off or delegate a specific fix**, not just flag concern. The
2026-07-26 Real Estate Sector pilot (single lesson, 217K chars) hit 96% G2
and got a clean Fable sign-off before the remaining 13 modules were run;
individual module results ranged 91-100% G2 across all 14.

**Part 3 — built (2026-07-26): sector auto-discovery + human-reviewed framework evolution.**
`src/soic_senses/sector_router.py` structurally mirrors `framework_router.py`
(`load_sectors`/`match_sectors` over `configs/sector_notebooks.yaml`, whose
14 entries now each carry a human-curated `keywords:` list). `decision_engine
.build_briefing` gained an optional `sector_registry_path` param (default
`None` → old callers unaffected) and a `sectors` field on `Briefing`,
auto-discovering any sector whose keywords match — growing the yaml is the
only wiring a new sector needs; `decision_engine.py` itself never changes
again. `src/soic_wiki/framework_evolution.py` builds the per-sector
evolution prompt (feeding the CURRENT framework list fresh each time),
parses `### NEW FRAMEWORK` / `### REINFORCES F<n>` blocks, assigns the next
sequential F-number, and renders a preview diff — **it never writes to
`decision-frameworks-v1.md` itself**; that's a separate, human-approved step.

**Real defect caught on the first live framework-evolution query
(Fluorine Industry):** the initial run fabricated a quote — `"cash cow"`
attributed to a specific timestamp where that phrase never appears in the
transcript — caught by running the SAME `verify_cited_quotes` check used
for concept notes against the framework-evolution answer (71% pass, below
the 80% bar). A retry with tightened prompt wording ("quotation marks are a
promise: only quote text you're copying character-for-character; state
your own labels/paraphrases without quotes") fixed it — 100% (7/7) on the
accepted run, manually spot-checked. **Lesson: framework-evolution answers
need the exact same citation-verification discipline as concept notes —
plausible structure is not evidence of truthfulness.** F18-F20 (+ grounding
additions to F3/F4/F9) are now committed in `decision-frameworks-v1.md`
(20 frameworks total), with a provenance note in the file itself recording
the discarded fabricated-quote attempt.

### CLI (`soic_wiki.cli`, built 2026-07-27)

Every sector this session was originally run via hand-typed one-off Python
snippets. That's now wrapped in a real Typer CLI:

```bash
# Live decision briefing (screener ratios + matching frameworks + sector context)
python -m soic_wiki.cli briefing NAVINFLUOR \
  --keyword fluorine --keyword "navin fluorine" \
  --frameworks path/to/decision-frameworks-v1.md \
  --sectors configs/sector_notebooks.yaml

# Run the NotebookLM-brain pipeline for one sector module end-to-end
python -m soic_wiki.cli run-sector "Fluorine Industry! Megatrend or Fad?" \
  --slug fluorine-industry-megatrend-or-fad \
  --sector-registry configs/sector_notebooks.yaml \
  --out-dir out/a5_fluorine_industry
# writes out-dir/notes/*.md + out-dir/refs.json, runs the SAME
# sector_gate.run_sector_acceptance_report every prior batch used,
# exits non-zero on FAIL

# Propose a framework-file diff for a sector -- writes a PREVIEW only
python -m soic_wiki.cli evolve-frameworks \
  --notebook-id <sector's notebook_id> --sector-title "Fluorine Industry" \
  --frameworks path/to/decision-frameworks-v1.md --out /tmp/diff.md
# NEVER writes to the real frameworks file -- review /tmp/diff.md and
# apply an approved diff by hand, same as every framework diff this
# session was reviewed
```

`run-sector` still does NOT sync to the vault or run framework evolution
automatically -- `scripts/sync_notes_to_vault.py` and `evolve-frameworks`
stay separate, deliberate steps so nothing gets published without a look.
The gate logic itself now lives in `soic_wiki/sector_gate.py` (extracted
from `scripts/sector_report.py`, which is now a thin wrapper over it,
verified byte-for-byte identical output against real committed data) --
both the CLI and the standalone script check output the exact same way.

### Example questions / how to start a conversation with this system

**Important distinction, established the hard way in conversation:** `briefing`
(and the underlying `decision_engine.build_briefing`) NEVER calls NotebookLM
live -- not even for a brand-new question it has no local answer to. It only
reads `decision-frameworks-v1.md` + `configs/sector_notebooks.yaml` off disk
plus one live screener.in HTTP call. There is no auto-escalation from "nothing
matched locally" to "so go ask NotebookLM live" -- that only happens if you
explicitly call `ask_notebook(notebook_id, question)` yourself, as its own
separate step. Keep that distinction in mind when picking from the examples
below -- the first two groups are cheap/fast/static; the third actually
fires a live query and needs a working NotebookLM session.

**Live briefings** (screener data + local frameworks + sector pointer, no NotebookLM call):
1. "Give me a decision briefing for Navin Fluorine — keywords fluorine, backward integration."
2. "Pull a briefing on SRF using the fluorine sector frameworks."
3. "What does the framework file say I should check before looking at a hospital stock like Max Healthcare?"
4. "Give me a briefing on HDFC Life — keywords insurance, life insurance, VNB margin."
5. "I'm looking at DLF — what frameworks and sector context apply?"

**Reading the knowledge base directly** (no live call at all, fastest/free):
6. "What does SOIC's method say about backward integration and margins?"
7. "Explain the SOTP conglomerate stub-valuation framework and where it came from."
8. "Summarize the concept note on SRF's capital allocation strategy."
9. "What are all the frameworks that mention 'China plus one'?"

**Live NotebookLM follow-ups** (genuinely new question, actually queries a sector notebook -- needs a working session):
10. "Ask the Fluorine Industry notebook whether the instructor discusses any domestic Indian environmental risk to HF producers."
11. "Ask the Insurance notebook what specific numbers were given for HDFC Life's VNB margin."
12. "Query the Banking Sector notebook — does the instructor say anything about Bandhan Bank specifically?"

**Extending the system itself** (real orchestration commands, take a few minutes each):
13. "Run the sector pipeline on [an untouched Level-1/2/3 module] and show me the gate result."
14. "Propose a framework-evolution diff for the Insurance sector notebook and show me the preview — don't apply it."
15. "Which of the 14 sectors' keywords would match if I searched for 'NBFC' — check for gaps or overlaps."

### Extracting machine-checkable rules from the notes — read the pilot first

**Before building any "turn the concept notes into checkable rules" pass, read
`docs/CHECK-EXTRACTION-PILOT-2026-07-29.md`.** It records a measured pilot over
the whole 222-note admitted corpus using NotebookLM thematic querying with
deterministic verification of every proposed threshold: **547 proposals → 267
numeric-verified → 219 distinct checks, 4 flagged (0.7%), none an invented
number**, at a small fraction of the ~1.5–2.5M tokens a full per-note read
would cost. Coverage 74% (165/222). Tooling lives in `scripts/check_extraction/` (seed → query → verify,
plus `route_company.py` for the per-note admissibility gate).

Three findings that will otherwise be rediscovered the hard way:
- **Coverage is 74%, not 100%.** Thematic querying has a genuine recall gap —
  57 notes are cited by nothing. The residual per-note pass is load-bearing, and
  measured: on the forensic tag it recovered the free-float and bombed-out-IPO
  rule sets the thematic query missed entirely. Do not skip it.
- **A low per-theme yield is not a broken query.** `leverage_risk` scored 1/24;
  checking rather than assuming showed its numeric rules were already captured
  under the forensic tag. Cross-tag overlap means a rule found once needs no
  re-finding.
- **The verifier accused the model wrongly on its first run** (10 "fabrications"
  that were all citation-apparatus artifacts in the checker). When a verifier
  accuses a generator, suspect the verifier first.
- **Verification proves provenance, never applicability.** A number from a worked
  example verifies exactly as cleanly as a real threshold; separating them is a
  human step.

`src/soic_senses/notebook_preflight.py` exists because of this pilot: an
age-only auth check reported 156h of headroom on a session Google had already
killed, and the job died mid-run anyway. `check_auth()` now makes a live probe
by default. It is deliberately not an auto-refresher — minting a session needs a
human-supplied cookie.

### Vault cross-linking pass (2026-07-28) — a hygienic vault is not the same as a linked one

**Read this before adding a new sector/course batch, or before touching frontmatter fields
in `wiki/personas/soic/concepts/*.md` or `topics/*.md`.** A cross-reference audit of the
459 concept notes + 58 topic notes found the link *hygiene* was perfect — 459 files, 459
distinct link targets, exactly 462 topic→concept link instances, **zero dangling links,
zero orphan files** — but the *depth* was near-zero: **0 concept-to-concept links**, no
`tags:` field anywhere, and `decision-frameworks-v1.md` cited 66 concept slugs as inert
`` `backtick` `` text rather than real `[[wikilinks]]`. Every note was correctly filed and
nothing was broken, but Obsidian's graph view showed 58 disconnected stars, not a web. Five
deterministic, no-new-claims passes fixed this — reuse this exact pattern for any future
sector/course sync rather than re-deriving it:

1. **Convert already-correct inert citations into real links.** A regex over
   `decision-frameworks-v1.md`'s `` `slug` `` spans, resolved against BOTH `concepts/*.md`
   and `topics/*.md` (a slug can legitimately be either), turned 67 occurrences into
   `[[slug]]`. Two edge cases matter: an expander shorthand like `` `venus-pipes-*` ``
   must be expanded to the actual files it stands for (not left as a literal glob, which
   Obsidian can't resolve), and a citation that has drifted from the real filename (e.g.
   `` `venus-pipes-business-model` `` when the file is actually
   `venus-pipes-business-model-and-platform-strategy.md`) should alias-link
   (`[[real-slug|old-shorthand]]`) rather than silently drop the reference or leave it
   dead. One genuinely non-vault reference (`` `tradingview-ta` ``, a Python package name)
   correctly stayed as code — not everything backtick-wrapped is a broken link.
2. **Add a NEW field for a new capability; never rewrite one code already reads.** Every
   concept's frontmatter already has a machine-read `topics:` plain-string list (confirmed
   write-only: `vault_sync.py`'s `build_concept_frontmatter` writes it, nothing in this repo
   parses it back). Turning it into wikilinks in place would have been a smaller diff, but
   risks breaking that write path's assumptions later. Instead add a **parallel**
   `topic_links:` field (wikilink-quoted) right after it — purely additive, and it makes
   Obsidian's backlinks pane populate for free. Do the insertion as **regex text surgery on
   the exact `topics:` block**, not a full `yaml.safe_dump` re-serialize — re-dumping
   reformats unrelated fields (e.g. a folded `merge_note: >` block scalar) and turns a
   one-field change into vault-wide formatting noise.
3. **One MOC, grouped against the authoritative course map, with a hard-fail assertion.**
   `soic-home.md` groups all 58 topics by course level using `course_eligibility.yaml`'s
   `courses:`/`modules_allowlist` mapping as ground truth (not slug-guessing). The build
   script asserts the grouping's slug set is byte-identical to the actual `topics/*.md`
   file set — raise, don't silently drop a topic that doesn't fit a bucket.
4. **Invert the frameworks file's own citations into a per-topic backlink.** Parse every
   `## F<n>. Title` block, collect its `[[wikilinks]]`, resolve each cited concept back to
   its topic(s) (or use the topic directly if a framework cites a topic slug rather than a
   concept), then write one `**Frameworks grounded here:** [[decision-frameworks-v1#F12.
   Exact Heading Text|F12]]` line per topic that has ≥1 citation (24 of 58 did). The
   Obsidian heading-anchor link (`#F12. Exact Heading Text`) must match the heading text
   verbatim, including punctuation — copy it, don't reconstruct it.
5. **Tag from a small FIXED vocabulary, fanned out over parallel subagents, verified by one
   consolidated script — never trust N agents' self-reports as the check.** 12 tags
   (`valuation`, `quality-moat`, `forensic`, `growth-drivers`, `cyclicality`,
   `leverage-risk`, `capital-allocation`, `sector-macro`, `technicals-timing`,
   `position-sizing-portfolio`, `behavioral-psychology`, `company-case-study`) were fixed
   *before* dispatch, and 12 parallel subagents (one per ~39-file batch) were each told to
   pick 1-3 tags per file **from that list only, never inventing a new one**. Each agent
   self-reported success, but the real verification was a single Python pass afterward that
   parsed every file's `tags:` block and checked (a) every one of the 459 files actually
   has the field and (b) every tag used is in the fixed 12 — this caught one file
   (`forensic-accounting-and-spotting-financial-red-flags.md`) that fell through a seam
   between two batches' file-list splits and had zero tags, while confirming zero vocabulary
   drift across all 12 independently-run agents. **The lesson generalizes: whenever N
   subagents each edit their own slice of a large file set, verify with one script that
   reads the whole set afterward — don't rely on each agent's own count.**

Net effect: the vault's own discipline (every claim traces to a cited transcript quote) was
never touched — every link/tag added here either makes an already-true fact clickable or is
a plain content-read classification against a closed vocabulary. Re-run steps 1/2/4/5
(scoped to just the new files) whenever a new sector or course batch lands — L6's 37th
module ("All CDMOs Decoded with Business Triggers", still blocked on SOIC portal auth),
Level 1, Masterclass on Investing Using AI, SOIC Labs, and Ask SOIC are all still pending
and will need this same treatment once captured.

## Learning packs, verification loop & Google Drive

`scripts/generate_learning_pack.py` builds an HTML learning pack on database
internals (render to PDF via headless Chrome `--print-to-pdf`, output under
`output/`).

| Script | Purpose | Output |
|--------|---------|--------|
| `scripts/generate_learning_pack.py` | Ben Dicken database-internals pack | `output/ben_dicken_phase1.pdf` |
| `scripts/generate_vutr_spark.py` | Vu Trinh Spark-internals pack (5 chapters) | `output/vutr_spark.pdf` |
| `scripts/gdrive_upload.py` | OAuth Google Drive uploader | uploads `output/*.pdf` to Drive |

**Verification loop.** Each pack's quality is validated through a multi-agent
pipeline that runs until every chapter scores ≥9.0/9.0 on both dimensions, then
requires a final tri-agent sign-off before the PDF is considered complete.

```
Per pass (pipeline over chapters):
  Stage 1 — Examiner generates 5 questions (≥2 trade-off, ≥1 WHY, ≥1 precise term)
  Stage 2 — Justin (student) answers from chapter text
          + Alex audits chapter for clarity gaps   ← parallel
  Stage 3 — Examiner scores accuracy + coverage; Alex audit attached to result

Fix round (if any chapter < 9.0):
  Fix agent applies BOTH examiner gaps AND Alex high/medium improvements → regenerate

Final sign-off (after allPassed = true):
  vutr   — technical accuracy ≥9.0 and coverage ≥9.0 confirmed
  Justin — 6/7 pedagogical criteria met (WHY hooks, recall questions, emotional framing)
  Alex   — no remaining BLOCKERS for a 15-year-old reader
  If any reject → one sign-off fix round → final PDF
```

**Critical invariant:** when a generator script changes, keep the
`CHAPTERS[n].content` strings in the verification workflow in sync — otherwise
scores won't improve even though the PDF did.

Personas/examiners (skills + agents):
- **`justin-sung`** — learning coach; reviews pedagogy (retrieval practice,
  emotional hooks, higher-order thinking, WHY→WHAT→HOW) and plays the student
  who knows only the PDF. Also signs off on pedagogical quality in the final gate.
- **`ben-dicken`** — database-internals examiner; scores accuracy + coverage.
- **`vutr`, `lucsystemdesign`, `sdcourse`** — additional examiners for
  Spark/Kafka/OLAP, system-design decisions, and distributed log processing.
  Each signs off on technical accuracy in the final gate.
- **`alex`** — 15-year-old clarity auditor; reads chapters and produces a confusion
  log + specific additive improvement requests (DEFINE / ANALOGY / BRIDGE / DIAGRAM /
  EXAMPLE / SEQUENCE). Never asks to remove content. Runs in parallel with Justin in
  every verification pass, and signs off on accessibility in the final gate.

**Google Drive upload** — final PDFs go to *My Drive → Learning Packs → Spark &
Ben Dicken PDFs* (folder ID `1G0h8cBj9ZXDlXXv97LAj9P0esFwyk5KH`) via
`scripts/gdrive_upload.py`. OAuth token lives at `~/.config/gdrive_token.json`
(scope `drive.file`); one-time auth:
`python3 scripts/gdrive_upload.py --auth <client_secrets.json>`.
Upload: `python3 scripts/gdrive_upload.py output/vutr_spark.pdf output/ben_dicken_phase1.pdf`.

See [`docs/LEARNING_PACK_VERIFICATION_WORKFLOW.md`](docs/LEARNING_PACK_VERIFICATION_WORKFLOW.md).

## Teaching with inline diagrams (`mcp__visualize`)

**When tutoring a user through persona-wiki content (any hub, any persona —
SOIC, `sj`, `lucsystemdesign`, `vutr`, etc.), pair prose with an inline
diagram via `mcp__visualize__show_widget` rather than tables/prose alone.**
Confirmed working 2026-08-25 while teaching `sj`'s LLD-foundations topic
(is-a/has-a/aggregation/composition, the 3 pattern buckets, HLD→LLD zoom) —
user reaction: "Awesome," asked to keep using it for every future topic.

- **Call `mcp__visualize__read_me({modules:["diagram"]})` once per session
  before the first widget.** Its output is large (~630 lines) and will blow
  past a direct-read token limit — dispatch a Sonnet subagent to read the
  saved file in chunks and report back only the load-bearing facts (exact
  CSS variable / `c-{ramp}` class names, the required `<defs>` arrow-marker
  boilerplate, and the anti-pattern list) rather than reading it inline.
- **Design philosophy, sourced from a Claude Code Excalidraw-diagram-skill
  demo video** (youtu.be/m3fqyXZ4k4I — NOT SOIC/persona content, a different
  creator's skill-building video; extract *principles*, not facts, from a
  video like this): **"argue visually"** — the shape and position must carry
  the meaning even with every label stripped out. Before showing a diagram,
  ask: *does the visual structure mirror how the concept actually behaves?*
  and *could someone learn something concrete from it alone?* Avoid "boxes
  and boxes and boxes" — vary the shape grammar so each construct means one
  specific thing, consistently.
- **This design system's shape grammar (concrete, reusable):** containment
  (child rect nested fully inside a parent rect) = ownership/composition —
  destroy the parent, the child goes with it. Two separate boxes joined by a
  thin arrow = independence/aggregation — the child can outlive the parent.
  A vertical tree with arrows pointing *up* from child to parent = is-a
  (inheritance). **There is no diamond shape in this design system** (unlike
  UML) — express aggregation/composition strength through containment vs.
  separation instead of inventing a diamond glyph.
- **No self-render-validate loop exists here**, unlike the Excalidraw skill's
  render→screenshot→fix cycle — a widget is written blind from the design
  rules and shown once. If a user reports a diagram looks off (text
  overflow, an arrow crossing a box), fix it and re-render; don't treat that
  as a foreseeable failure, the source video itself notes even its
  self-validating pipeline needs 2-4 iterations to land clean.
- **Confirmed bug, same session: the documented theme CSS variables
  (`var(--text-primary)` etc.) and `c-{ramp}` classes did NOT resolve on
  this user's render surface** — every box rendered with no fill and all
  text was invisible (black-on-black), even after explicitly setting
  `fill="var(--text-primary)"` on every `<text>` element per the design doc.
  Diagnosed with a two-box side-by-side test (one plain hex, one
  class/var-based) — user confirmed only the plain-hex box was readable.
  **Fix that actually worked: skip the class/CSS-variable system entirely.**
  Use plain hex colors on every `fill`/`stroke` (a pastel palette per
  concept-role works fine, e.g. `#dbeafe` blue / `#d8b4fe` purple / `#fde68a`
  amber / `#fecaca` red / `#dcfce7` green, `#16181d` primary text, `#5b6472`
  secondary text, `#cbd5e1` borders, `#6b7280` arrow strokes), and paint an
  explicit background `<rect x="0" y="0" width="…" height="…" fill="#f8f9fb"/>`
  as the SVG's first child so nothing depends on the host's page background
  showing through. Treat the design doc's CSS-variable/class system as
  unreliable until proven otherwise on a fresh render surface — verify with
  a cheap two-box test before committing to it across a whole lesson's worth
  of diagrams, the way this session eventually did after guessing wrong twice.

## ponytail — the lazy-senior-dev plugin, installed repo-wide

**The six skills are VENDORED into `.claude/skills/ponytail*/`** — pinned at
upstream `e3ba2aa`, plugin version 4.10.0, each file carrying its own provenance
block. `.claude/settings.json` ALSO registers the `DietrichGebert/ponytail`
marketplace and enables `ponytail@ponytail`, but **that file alone installs
nothing**: measured 2026-09-17 in a fresh cloud session on `main`, the settings
file was present, `ListPlugins` returned `[]`, `installed_plugins.json` was
empty and no marketplace had been fetched. The real install is a human running
`/plugin marketplace add DietrichGebert/ponytail` then `/plugin install
ponytail@ponytail` — which writes those same two keys into USER settings and
clones the marketplace. The project entry is a bookmark for that, not a
substitute. Vendoring is what makes the skills load here with no network, no
`node` and no per-machine step — the same discipline `grill-me` already
follows.

**What it does.** Forces the laziest solution that actually works. Its ladder —
already solved? -> stdlib? -> native platform feature? -> installed dependency?
-> one line? -> only then the minimum that works — runs **after** it reads the
code the change touches, not instead of reading it. Lazy about the solution,
never about reading. Four things it states it will not trade away:
trust-boundary validation, data-loss handling, security, accessibility.

**Six skills.** `/ponytail` (the mode itself; intensity `lite` / `full` /
`ultra`), `/ponytail-review` (reviews a diff for over-engineering ONLY — it
complements a correctness review and does not replace one), `/ponytail-audit`
(the same, whole repo), `/ponytail-debt`, `/ponytail-gain`, `/ponytail-help`.

**It leaves a paper trail and `/ponytail-debt` is how you read it.** Every
deliberate shortcut is marked with a `ponytail:` comment naming its ceiling and
its upgrade path; the skill harvests them into one ledger. So a `ponytail:`
comment in this repo is a deferral with a stated limit, not a bare TODO.

**THE VENDORED COPY CARRIES NO HOOKS, so the mode is NOT automatic here.**
Upstream's always-on activation is two Node lifecycle hooks and a statusline
badge, all plugin-only — so invoke `/ponytail` explicitly rather than assuming
it is on. Where the real plugin IS installed, `node` must be on PATH, and on the
NON-INTERACTIVE shell's PATH (the Nix/nvm trap its own README names); verified
2026-09-17 on node v22.22.2, where the hook fires at session start and prints
`PONYTAIL MODE ACTIVE — level: full`.

**Relationship to `karpathy-guidelines`.** They overlap on simplicity-first and
surgical changes, and ponytail is the narrower, more aggressive of the two. Both
are general priors and both yield to the repo-specific skills —
`test-driven-development`, `verification-before-completion`, `writing-plans`,
`systematic-debugging` — wherever they conflict. In particular, the vault
builders' index + log + cross-links pattern and the provenance/citation gates
are requirements, not abstraction to be deleted.

---

## `.claude/skills/claude-handoff/SKILL.md` — vendored 2026-09-24

End-of-session handoff discipline: reference existing artifacts (PRs,
commits, docs, specs) by path or URL instead of re-pasting their content,
name a "suggested skills" section for whatever the next session should
reach for, redact secrets/PII, and tailor the summary to whatever focus is
named rather than writing a generic recap. Vendored from
`mattpocock/skills`, same discipline as `ponytail`/`grill-me` — pinned
in-repo so the text can't drift under this repo without a diff.

**The upstream mechanism (`claude --bg --name ... "..."`, a CLI flag from
the author's own tool setup) does not exist in this Claude Code build.**
`.claude/skills/claude-handoff/SKILL.md`'s own provenance block names the
two real equivalents here: `mcp__Claude_Code_Remote__create_session` when
a live background session should actually start now, or — the default —
a committed handoff doc that a future session's own `CLAUDE.md` points a
reader at first. Spawning a real session is a consequential,
cost-incurring action and must never happen silently just because a
handoff was written.

**It decides nothing and gates nothing** — same tier as `observations:`
elsewhere in this repo's conventions. A handoff is a courtesy to the next
reader, never a substitute for that reader opening the actual
PRs/commits/docs it points at.

---

## `.claude/skills/caveman*/SKILL.md` — vendored 2026-09-27

Six skills — `caveman`, `caveman-help`, `caveman-commit`, `caveman-review`,
`caveman-compress`, `caveman-stats` — copied verbatim from
`github.com/JuliusBrussee/caveman` @ `2fd153c6`, plugin version **2.7.0**,
author Julius Brussee. Same vendoring discipline as `ponytail`/
`claude-handoff`: pinned to a commit so the text can't drift under this
repo without a diff, no marketplace-add / network step at session start.
Full source, the MIT/BSL licensing split (only the MIT `skills/` tree is
vendored — the compression Engine, provider proxy, prompt rewriter,
browser driver and MCP server stay upstream, unvendored, BSL-1.1), and
which of upstream's ~20+ `skills/*` directories were deliberately left
out (the Engine-driver skills and `cavecrew`) are all recorded once, in
`caveman/SKILL.md`'s own provenance block.

**What it does.** Ultra-compressed communication mode: drops articles,
filler, pleasantries and hedging; keeps code, commands, exact error text
and numbers untouched. Six intensity levels (`lite`/`full`/`ultra` plus
three classical-Chinese `wenyan-*` variants), default `full`. Persists for
the session until "stop caveman" or "normal mode". Companions:
`caveman-commit`, `caveman-review`, `caveman-compress` (never point this
at a persona-wiki concept note or a `docs/reassessment/` brief — those
carry citation-pinned quotes this file's own discipline forbids
paraphrasing), `caveman-stats` (its dependent hook isn't vendored — see
its own provenance note), `caveman-help`.

**No lifecycle hook is vendored, so it is not automatic** — same
limitation `ponytail`'s vendored copy already carries. Invoke `/caveman`
(or say "talk like caveman") explicitly to turn it on.

**Per the repo owner's own instruction, `/caveman` (full) is the intended
default going forward for chats in this repo** — invoke it near the start
of a session unless the user has already said otherwise; "stop caveman" /
"normal mode" reverts it mid-session, per the skill's own boundary rule.
It complements `karpathy-guidelines`/`ponytail` (both about code volume,
not prose) rather than overlapping them.

**It never overrides this repo's own citation discipline.** The
persona-wiki pipeline's own G2 gate (cited-quote verification against the
raw transcript, 80% threshold, in `soic_wiki/sector_gate.py`) and the
`ms` reassessment corpus's `verify_briefs.py` check both gate on citation
verification and forbid inventing a threshold or a quote — caveman
compresses PROSE STYLE only, never a quoted transcript excerpt, a REF
code, or a number. **Note "G2" names a second, unrelated thing elsewhere
in this file's own Pointers** — `docs/reassessment/ms/SYNTHESIS.md`'s "G2
has one gate-shaped bright line" refers to the SOIC-ladder rulebook's
forensic-veto gate in the sibling `soic-ladder` repo, not this pipeline's
citation gate; don't conflate the two when reasoning about either. Its own
Rules section already says this ("Never drop not/never/no/only/except...
Numbers, units exact") and its Auto-Clarity section drops the mode
outright rather than risk a misreadable compression.

**It decides nothing and gates nothing** — same tier as `observations:`,
`ponytail`, `claude-handoff`. Its own Boundaries section already keeps
code, comments, commits, docs and vault/note content in normal prose
regardless of mode.

---

## `jev` MCP server — added 2026-09-30

`.mcp.json` now carries two servers: the existing `tradingview` (`uv run
--script mcp_servers/tradingview_mcp_server.py`) and a new `jev`
(`npx -y @jkudish/jev-mcp`, stdio, needs `TYPESAFE_API_KEY` — set it in
this environment's own settings, never in chat). Jev is TypeSafe's System
One model, exposed here as twelve ready-made judgment tools: `jev_verify`,
`jev_audit`, `jev_screen`, `jev_noul`, `jev_find`, `jev_rerank`,
`jev_classify`, `jev_decide`, `jev_compare`, `jev_extract`, `jev_review`,
`jev_gate`. Each is a typed, calibrated judgment in ~150-500ms, not
generated text.

**It gates nothing in this repo's own two real gates and never replaces
either.** The persona-wiki pipeline's G2 (cited-quote verification against
the raw transcript in `soic_wiki/sector_gate.py`, 80% threshold) and the
`ms` reassessment corpus's `verify_briefs.py` check are both mechanical,
citation-pinned verifications — the same tier `karpathy-guidelines` and
`ponytail` already occupy relative to this file's harder rules, and Jev
sits there too. `jev_verify`/`jev_audit` must never stand in for either
gate: they return a calibrated probability that a claim is supported, not
a check that a quote is byte-verifiable against the source transcript,
and this repo's whole persona-wiki discipline exists because that
distinction has already cost real analysis time once (the framework-
evolution fabricated-quote incident this file records elsewhere).

**Where it fits:** `jev_review`/`jev_gate` as a second look at a diff
before calling a task complete, alongside — never instead of —
`verification-before-completion` and the repo's own test suite;
`jev_decide` for a genuinely close implementation choice; `jev_classify`
as a candidate for tasks like the vault's own fixed 12-tag classification
pass (still verified afterward by a script that reads the whole tagged
set, the way that pass already is — a Jev call does not remove the need
for that check); `jev_screen` on content pulled from an untrusted capture
(a scraped page, a fetched transcript) before treating it as safe input.
Typed output guarantees the interface, not truth, per Jev's own docs — a
low-confidence result means go read the primary source, not skip it.

---

## Jev checkpoints — default behavior (added 2026-09-30)

Standing rule, no need for the user to ask. **At the start of any analysis,
plan or code task, run `ToolSearch "jev"` once, unconditionally.** The Jev tools
are usually *deferred* -- not loaded at session start -- so "are they loaded?" is
the wrong test, and `ToolSearch` waits for MCP servers that are still connecting.
Measured 2026-09-30: an unprompted DIXON analysis in a fresh session made zero Jev
calls because the tools arrived late and this step was skipped. If `ToolSearch`
lists `mcp__jev__*` tools, consult Jev at these four moments, using
`.claude/skills/jev-checkpoint/SKILL.md` for which tool to call:

1. **Planning or design with two or more close alternatives** -> `jev_decide`,
   passing measured facts as `evidence` and the user's constraints as `priorities`.
2. **Before writing a factual claim into a report, PR body or commit message**
   -> `jev_verify` against the cited source text.
3. **Before saying a change is done** -> `jev_review` / `jev_gate`, alongside
   the tests, never instead of them.
4. **Before trusting content fetched from outside** (a web page, PDF, gem reply)
   -> `jev_screen`.

Skip it when a measured number already settles the choice or the step is
trivial. If `ToolSearch` lists none, say so in one line and carry on; never
fake a Jev result. Make at most one call per moment and never retry in a loop.
Report the verdict, its confidence and what you did about it. **Jev is advisory
only and ranks below everything else in this file:** it never stands in for the G2 cited-quote gate or `verify_briefs.py`, and never edits a quote or REF code because Jev disagreed. Do not send
`.env`, keys or anything this file marks as licensed, private or do-not-quote to
a Jev tool. This governs behaviour, not chat style: any chat-style rule above
still applies to how the result is reported.

**Two of those checkpoints no longer depend on the session remembering
(added 2026-10-03).** `.claude/hooks/jev_hook.py`, wired in
`.claude/settings.json` as a `PostToolUse` hook on `Bash|WebFetch`, makes the
Jev call itself: `jev_review` on the commit just made after any successful
`git commit` (checkpoint 3), and `jev_screen` on the page after any
`WebFetch` (checkpoint 4). It starts its own `@jkudish/jev-mcp` process, so it
works even when the `mcp__jev__*` tools did not load. It is advisory by
construction: it exits 0 on every path, never blocks or denies a tool, and
when Jev is unreachable it says so in one line instead of inventing a verdict.
Every run appends a line to `/tmp/jev-hook.log`, so "did it fire" is a count,
not an impression. Checkpoints 1 and 2 (a close design choice, a claim headed
into a report) still rely on the session, because a hook cannot know the
options or the claim. It never stands in for the G2 cited-quote gate or `verify_briefs.py`, and never edits a quote or REF code because Jev disagreed. This is a verbatim copy of the hook in
`syedamber91/soic-ladder` (source of truth there); change it there and re-copy.

---

## System One vault, skill and agent — added 2026-10-02

`knowledge/system-one/` is an Obsidian vault condensing TypeSafe's Jev / System One docs plus
Laya, Kev and MiniLM material (start at `08-playbook/when-to-use-which-model`). The `system-one`
skill decides *which tier* fits a task - deterministic code first, then Jev hosted as the default model
(since 2026-10-04), with trained MiniLM+LR / Laya local as the privacy, labels, volume or offline exceptions,
then Sonnet or Opus - and how to design the question; it extends `jev-checkpoint` and carries self-contained
`references/`. The `system-one-advisor` agent is Opus: Sonnet reads/condenses, Opus synthesizes
and does retrieval. Same advisory-only rule as Jev: it never replaces the G2 gate or
`verify_briefs.py`. Edit `plugins/system-one/` or the vault, then run
`scripts/sync_system_one.sh`. Details: `docs/SYSTEM-ONE-SETUP.md`. Training results, the trained Laya (private release in `soic-ladder`), the VPS service and how other jobs pick it up: `docs/SYSTEM-ONE-TRAINING.md`, `docs/SYSTEM-ONE-ARTIFACTS.md`.

---

## Delegating to free NVIDIA models (build.nvidia.com) — added 2026-11-28

**Full documentation: [`docs/NIM-DELEGATION.md`](docs/NIM-DELEGATION.md)** — rules, setup checks,
tiers, both benchmark tables, the problems found and their fixes, open items. Read it before
delegating any job. Handoff for a running session: [`docs/SESSION-HANDOFF-2026-11-28-NIM-DELEGATION.md`](docs/SESSION-HANDOFF-2026-11-28-NIM-DELEGATION.md).

`scripts/nim_delegate.py <light|medium|heavy> prompt.txt` sends a prompt to a free
NVIDIA-hosted model (stdlib only, needs `NVIDIA_API_KEY`, host `integrate.api.nvidia.com`).
Each tier has a primary and a fallback model. `scripts/nim_benchmark.py [model ...]` re-measures them.

**Measured 2026-11-28**, 3 rounds per job, every answer checked by script (`--hard` = `scripts/nim_hard_jobs.py`):

| Model (tier) | Easy: tag/extract/code | Hard Sonnet-type: long_extract/summary/bugfix | Hard Opus-type: multihop/hard_code | Speed |
|---|---|---|---|---|
| bolt-e4b (light) | 9/9 | 8/9 | 1/6 | 1-17s |
| lightning-30b (medium) | 9/9 | 9/9 | 6/6 | 7-42s |
| ultra-550b (heavy) | 8/9 | 9/9 | 6/6 | 13-153s |
| minimax-m3.1 (backup) | 9/9 | 9/9 | 5/6 | 27-112s |
| kimi-k3.1 (backup) | 9/9 | 9/9 | 5/6 | 42-236s |

Backup misses were a 429 rate limit and a dropped connection, not wrong answers. Their first
`hard_code` run timed out at 120s, so `heavy` now waits 360 s (per-tier `TIMEOUTS`, 2026-11-29). With no tier given the helper uses `medium`, and an HTTP 429 waits the `Retry-After` seconds (else 10/20/40 s). A first `summary` checker
wrongly failed correct answers that mentioned the old figure (fixed: suspect the checker first).

| Job type | Delegate to |
|---|---|
| Haiku-type: tagging from a fixed list, simple extraction, reformatting, short functions | `light` (bolt) |
| Sonnet-type: long-document extraction, format-strict summaries, small bug fixes | `medium` (lightning) |
| Opus-type, small and self-contained: multi-step maths, a tricky function with tests | `heavy` (ultra), or `medium` |
| Opus-type, real: design, synthesis across many files/sources, judgement calls | No: keep on Claude (not measured) |

Rules: only public or non-sensitive text (prompts leave the machine, so no captured
content, `.env` or licensed material). Every delegated answer gets a script check
afterward. Never use one as a gate: G2 and `verify_briefs.py` stay deterministic code.
Thinking models need a big `max_tokens` (1024 starved lightning into empty replies).

## `.claude/` assets

**Skills** (`.claude/skills/`, invoke as `/<name>`):
- `karpathy-guidelines` (`/karpathy-guidelines`) — behavioural guardrails against
  the common LLM coding failure modes: think-before-coding (surface assumptions,
  don't silently pick between interpretations), simplicity-first (no speculative
  abstraction), surgical changes (every changed line traces to the request; don't
  "improve" adjacent code), and goal-driven execution (turn the task into a
  verifiable success criterion, then loop until it's met). **Vendored** from
  `multica-ai/andrej-karpathy-skills` @ `2c60614`, MIT — pinned in-repo rather
  than plugin-installed so the text can't change under us; see the provenance
  block at the top of its `SKILL.md`. Consult it when writing/reviewing/
  refactoring; it is a *general prior* that yields to the repo-specific skills
  below (`test-driven-development`, `verification-before-completion`,
  `writing-plans`, `systematic-debugging`) wherever they overlap or conflict.
  `EXAMPLES.md` alongside it has before/after cases.
- `grill-me` (`/grill-me`) — relentless one-question-at-a-time interview that
  **checkpoints every answer to `brainstorms/{date}-{topic}.md` before asking
  the next one**, so the file rather than the context window is the source of
  truth. Use it when the knowledge is in the owner's head and the goal is to get
  it onto disk; use `superpowers:brainstorming` instead when the session will
  end in code, since that one gates on approval and hands off to
  `writing-plans`. **Vendored** (see the provenance block in its `SKILL.md`):
  supplied by the repo owner from Nate Herk's second-brain video, crediting Matt
  Pocock as the original author. `brainstorms/` is gitignored — captures are
  unfiltered personal/business notes — but `graphify` still indexes it locally,
  which is the point: it closes this repo's one real capture gap, the owner's
  undocumented *reasoning*. `pe_context-001`'s `ref: null` and
  `growth_trap_flag-001`'s non-existent timestamp both exist because the
  thinking behind them was never written down.
- `soic-extract`, `substack-capture`, `youtube-capture`, `media-capture`,
  `instagram-capture` — source-specific capture recipes.
- `justin-sung-persona`, `ben-dicken-persona` — the persona frameworks above.
- `alex-persona` — the 15-year-old clarity auditor persona (`/alex` trigger).
- `graphify` (`/graphify`) — turns any folder (code, docs, papers, images) into a
  navigable knowledge graph with community detection and an audit trail, emitting
  interactive HTML + GraphRAG-ready JSON + a plain-language `GRAPH_REPORT.md`.
  Self-bootstrapping: installs the `graphifyy` pip package at runtime if absent.
- `nate-herk-persona`, `jack-roberts-persona` — direct-mentor personas grounded
  in captured YouTube transcripts (`/nate-herk`, `/jack-roberts` triggers); see
  `docs/superpowers/specs/2026-07-05-nate-herk-jack-roberts-persona-design.md`.
- `vault-ask` (`/vault-ask <question>`) — the "presentation" half of the
  index + log + cross-links pattern below: routes a question to the right
  notes cheaply (grep over `Home.md`/`topics/*.md`/`sources/*.md`), then
  dispatches an Opus-tier subagent to synthesize the answer from only those
  routed notes. Use for ad-hoc questions against any captured vault that
  don't warrant a dedicated persona.
- `deep-notes` (`/deep-notes <source> [balanced|heavy|max]`) — renders one
  source you want to *learn* (a course chapter, a lecture transcript, a spec,
  a paper, a book chapter from a vault) into a diagram-rich, skimmable HTML
  study page published as an Artifact. Its governing rule is **no information
  loss**: read the whole source, build an inventory of every named tool,
  number, worked example, caveat and judgement, then write the page against
  that inventory — density changes how a fact is *rendered*, never whether it
  survives. `balanced` ≈ 9 figures / 14 tables per dense chapter, `heavy` is
  diagram-led (20–30 figures), `max` emits both full sets (25+ figures *and*
  15+ tables) for a long-term reference page. Two reference files carry the
  reusable craft — `references/page-system.md` (the HTML/CSS scaffold: theme
  tokens for all three theme states, component classes, and the swap points
  where each page picks its own palette and type) and
  `references/diagram-library.md` (inline-SVG figure archetypes with
  coordinates that work). Every block is stamped with its source anchor
  (`[mm:ss]`, page, or section heading) so the page stays a study *aid*
  rather than a rewrite. **Continuity rule:** a page belonging to a series
  already rendered keeps that series' palette and typefaces.
- `learn-by-doing` (`/learn-by-doing <course> map|next|done|status`) — learn a
  Udemy Vault course by building: one course project + one mission per section,
  every lecture assigned (`scripts/learn_by_doing.py check-map`), every quoted
  quirk verified against its transcript (`check-quirks`). `[AWS]` steps run in
  the owner's company dev account (Claude can't see it: proof is pasted, no IAM
  role creation, region/tags/prefix from `practice/<course>/00-limits.md`),
  `[LOCAL]` on the Mac, `[TRIAL]` on a personal Snowflake trial. Progress lives
  in the Udemy Vault under `practice/<course>/`. Spec:
  `docs/superpowers/specs/2026-09-23-learn-by-doing-design.md`.
- `storm` (`/storm`) — STORM multi-perspective business-research engine:
  casts expert lenses (auto best-fit from the dynamic persona roster + Mufti
  halal gate), maps their contradictions, adversarially fact-checks, and
  renders a graded vault note + HTML briefing. Thin skill → the
  `storm-business-research` workflow (`.claude/workflows/storm.js`) →
  `storm_core` CLI (`python -m storm_core`). See
  `docs/superpowers/specs/2026-07-06-storm-business-research-design.md`. MVP is
  `idea` mode; `gap`/`rescore`/`research` are designed but not yet built.

- `smart-highlight` (`/smart-highlight`) — pre-highlights a chapter or web page in the owner's
  color code (pink recall, yellow caution, blue worked examples, green/red reading flow), then
  proofreads the marks with a blind-reader agent that sees only the highlights. AlgoMaster has a
  native highlighter, so marks persist in the owner's account and sync across devices; the skill
  ships the working browser helper (`references/algomaster-highlighter.js`). Personal use only;
  it never touches highlights it did not create. Also installed user-level at
  `~/.claude/skills/smart-highlight`.

**Agents** (`.claude/agents/`): `substack-capturer`, `youtube-capturer`,
`media-capturer`, `instagram-capturer` (capture orchestrators); `justin-sung`,
`ben-dicken`, `vutr`, `lucsystemdesign`, `sdcourse`, `alex` (verification/
examiner personas); `nate-herk`, `jack-roberts` (direct-mentor personas). Note:
agent files reference an absolute project root from the author's machine —
paths there are illustrative, not this repo's path.

## Pointers

- [`README.md`](README.md) — user-facing guide (mind the command drift above).
- [`docs/END_TO_END_PLAN.md`](docs/END_TO_END_PLAN.md) — full runbook & data model.
- [`docs/PORTAL_NOTES.md`](docs/PORTAL_NOTES.md) — Learnyst portal reconnaissance.
- [`docs/LEARNING_PACK_VERIFICATION_WORKFLOW.md`](docs/LEARNING_PACK_VERIFICATION_WORKFLOW.md) — persona verification loop.
- [`docs/reassessment/STAGE3-CLAIM-EXTRACTION.md`](docs/reassessment/STAGE3-CLAIM-EXTRACTION.md) — Stage 3 of the SOIC reassessment: the lost-condition detector's task, extraction pipeline, results (58 briefs, 101/96 findings across v1/v2 metric vocabularies), the 43% rulebook-coverage gap it measured, and every bug the run exposed in its own code.
- [`docs/reassessment/COVERAGE-GAP-JUDGMENT.md`](docs/reassessment/COVERAGE-GAP-JUDGMENT.md) — follow-up to Stage 3: judges each of the 20 metrics that gap left uncovered against the rulebook's own precedents (2 RULE-WORTHY, 10 PROMOTE CAUTIOUSLY, 8 NOT RULE-WORTHY); proposes, does not edit the rulebook.
- [`docs/reassessment/COVERAGE-GAP-GATHERING.md`](docs/reassessment/COVERAGE-GAP-GATHERING.md) — mechanical-grep re-scan of the raw transcripts for the 8 thinnest PROMOTE-CAUTIOUSLY verdicts above; 3 changed (one got worse, one strengthened, one fragmented further), 5 unchanged.
- [`docs/reassessment/COVERAGE-GAP-CLOSEOUT.md`](docs/reassessment/COVERAGE-GAP-CLOSEOUT.md) — **closed out 2026-08-25 at 25% (from 43%).** Five real entries landed in `soic-ladder-rules-v1.yaml` (`roe_lender-001`, `market_cap_floor-001`, `price_to_book_deep_value-001`, `ev_to_ebitda_context-001`, `price_to_cash_flow_context-001`), verified against a live 500-company judge run (13 verdicts changed, 2 real downgrades caught). The remaining 15 metrics need either a deliberate G6-precedent reversal or a search past this reassessment's 58-lecture corpus — both named, neither started.
- [`docs/reassessment/LOST-CONDITIONS-GATE-CLOSEOUT.md`](docs/reassessment/LOST-CONDITIONS-GATE-CLOSEOUT.md) — **closed out 2026-08-25.** Adjudicated the 29 Stage-3 findings that sit on actual GATES (not the 71 that sit on observations, which can never exclude a company). Result: 0 rulebook edits — but not a null finding. 12 of 21 distinct citations are real SOIC-stated conditions (including the original turnaround-waiver finding that started this reassessment) this rulebook's `{company, sector, is_lender}` attribute system genuinely cannot express yet; 5 are false positives from a detector defect (matches purely on shared metric name, blind to entry-vs-exit context); 4 confirm the current design is already correct. Names the real next step: extend `RESOLVABLE_ATTRIBUTE_KEYS` with a turnaround signal.
- [`docs/reassessment/LOST-CONDITIONS-OBSERVATION-CLOSEOUT.md`](docs/reassessment/LOST-CONDITIONS-OBSERVATION-CLOSEOUT.md) — **closed out 2026-08-25.** Adjudicated the other 71 findings, on observations (informational only). 3 `display_text` fields expanded after independent quote verification — most notably `pe_context-001`, the rulebook's single most-cited observation (30 citations), whose text was one bare sentence with zero mention of the bank/NBFC/insurer/real-estate/cement exclusions that show up almost verbatim across 4+ separate lectures.
- [`docs/reassessment/FABLE-REVIEW-CLOSEOUT.md`](docs/reassessment/FABLE-REVIEW-CLOSEOUT.md) — **closed out 2026-08-25.** An independent Fable-tier adversarial re-review of the two adjudications above, applying a bar they hadn't: every real condition must end as a gate fix or at least an observation. The "0 fixes" conclusion did not survive — found 7 real additions (headlined by `turnaround_context-001`, finally giving the original seed finding of this whole reassessment a home) plus 1 correction (a self-contradictory sentence Fable caught in a live file) plus 1 genuine new-gate candidate (`entry_vstop-001`, price above the weekly V-Stop as a required entry leg) that the owner explicitly chose to ship as an observation rather than a new exclusion rule. Also caught two factual errors in the prior pass's own reasoning. Zero fabricated citations found across ~50 independently re-verified quotes. **Every finding from Stage 3's original 100 has now been read by two independent model-tier passes before anything landed.**
- [`docs/reassessment/LEVEL4-KNOWLEDGE-GRAPH.md`](docs/reassessment/LEVEL4-KNOWLEDGE-GRAPH.md) — 2026-08-25. A `/graphify` knowledge graph (488 nodes, 1,686 edges, 15 communities; 96% EXTRACTED confidence) built over the "Stock Framework" Obsidian vault (145 files — lectures, rules, companies, findings). Confirmed against the actual Nate Herk transcript that this matches his "Level 4" (entity-relationship graph, distinct from Level 2's mere backlinks). Documents how it was generated (7 parallel subagents, one real ID-dedup gap left as a known imperfection), how to trace it (interactively via `graph.html`, or programmatically over `graph.json`), and — the load-bearing section — four concrete, grounded (not oversold) ways it could underpin an autonomous stock-picking agent as a citation/context retrieval layer, explicitly not as a verdict engine.
- [`docs/reassessment/LEVEL5-AGENT-MEMORY-DESIGN.md`](docs/reassessment/LEVEL5-AGENT-MEMORY-DESIGN.md) — 2026-08-26. **Design proposal, nothing built.** Drafted by Fable per the owner's request. Proposes Level 5 (Nate Herk's "always-on Brain OS," including his own warning that he doesn't run it himself) as agent memory for stock-picking, structured via an episodic/semantic/procedural framing: **Phase 1** (buildable now) is an append-only prediction ledger citing Level-4 graph nodes + a monthly outcome-scoring cron + a quarterly human-reviewed rulebook-diff proposal (reusing `evolve-frameworks`'s propose-only pattern) — grounded in Jack Roberts' traps (survivorship bias, <100-outcome overfitting, correlation-vs-index-baseline, hindsight contamination). **Phase 1.5** (a fresh proposal, not previously agreed) adds procedural "playbooks." **Phase 2** (forward-looking growth-stock scoring) is explicitly gated on ~100+ closed outcomes existing — stated plainly as not yet real. Also records a dependency check: promoter-holding is a real, cited FESTF gap (01:28:37-01:29:56) worth adding as an observation, with a reusable `parse_statement_section` fetch path flagged **unverified against live screener.in HTML**; commodity/gold/silver, broader shareholding-pattern, and bulk/block-deal signals are real but confirmed to live almost entirely outside the current 58-lecture corpus (in a ~1,115-file library) — owner decision: deferred, not re-litigated here.
- [`docs/reassessment/ms/SYNTHESIS.md`](docs/reassessment/ms/SYNTHESIS.md) — **2026-09-15. Market Signals series read end to end — the deferred corpus from the Level-5 dependency check, now done.** Pulled 12 new portal lessons first (9 with transcripts; 4 have none on the portal yet), then 39 Sonnet readers → `scripts/verify_briefs.py` (39/39 pass, 471/488 quotes verbatim; four transcripts have no timestamps and cite `(REF NO-TS)`, which the gate now maps to a presence-only check) → Fable synthesis. Headlines: (1) the **30-week-EMA + relative-strength entry legs are now stated in 13 distinct recordings across all three corpora** — the single most-corroborated finding of the whole reassessment, and `judge.py` already computes both metrics on the exit side, so an entry-side observation is a config change; (2) **promoter/shareholding behaviour (25 briefs) and sector rotation (23) have zero coverage** — holding %, pledge %, FII/DII % are `[HARD]` (on screener's shareholding page, unfetched), warrants/insider trades `[SOFT]`; (3) **G2 has one gate-shaped bright line**, negative CFO AND rising debt (MS0706B, corroborated by 3 more), blocked only on fetching CFO *sign* (only ratios exist today); (4) five growth-quality distortions with no observation home (inventory/commodity gains in 6 briefs, pass-through sales, tariff/restocking bounce, recurring one-offs, order-book degrowth); (5) **delivery % appears in none of the 39** — that signal is not in this corpus at all; (6) against the 48: doubts on NEULANDLAB (957% PAT is a base-effect artifact by SOIC's own reading), NAVINFLUOR (refrigerant-price leg), DIXON, cables trio, GLAND (promoter exit), MCX (prop-trading regulation); strongest supports ACUTAAS (7 briefs), SYRMA, USHAMART, APARINDS, COFORGE, HONASA. New false-positive: MS1207A's "KSH" is KSH International, not KEI. Two probable duplicate-provenance matches for the rulebook owner (MS1503A 01:10:45 ↔ `capital_efficiency-001`'s SOICA6; MS2806A 00:14:01 ↔ `cfo_to_pat-001`'s SOICC). Briefs in `ms/`, vault rebuilt (`scripts/build_framework_vault.py` now has an `ms` course: 97 lectures / 28 rules), Level-4 graph rebuilt over it (196 files → **557 nodes / 1,943 edges / 28 communities**, 97% EXTRACTED; 24 isolated ghost nodes from the older cache's different ID scheme were dropped — the same ID-dedup gap the Level-4 doc already names).
- [`docs/NIM-DELEGATION.md`](docs/NIM-DELEGATION.md) — **2026-11-28. Delegating small, script-checkable jobs to free NVIDIA build.nvidia.com models** via `scripts/nim_delegate.py` (light/medium/heavy tiers). Measured: nemotron-3.5-lightning-30b passed all 24 benchmark runs (easy + hard) and is the best-value Sonnet-type delegate; bolt-e4b is Haiku-type only; real Opus work stays on Claude. Public text only, every answer checked by code, never a gate.
- [`docs/SESSION-HANDOFF-2026-10-03-SYSTEM-ONE.md`](docs/SESSION-HANDOFF-2026-10-03-SYSTEM-ONE.md) — **2026-10-03. Final-state handoff for the System One work** (Jev/Laya/MiniLM vault, skill, Opus advisor agent, the hand-check study against the owner's own labels, Laya fine-tune + deployment, backups). Read first before touching `knowledge/system-one/`, `plugins/system-one/`, `scripts/system_one_train/` or anything Laya; lists the owner's rules (one Laya copy, no private data in this public repo, Jev advisory, labels for judging only), reusable gotchas, open items and what is unverified.
