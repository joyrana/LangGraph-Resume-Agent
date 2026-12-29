<div align="center">

# Resume Edit Agent

**Tailor your Word resume to a job without losing a single formatting detail.**
The AI suggests small, evidence-backed edits. You approve each one. Only those
edits are written into *your* original `.docx`, then verified before you download.

![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/workflow-LangGraph-1C3C3C)
![React](https://img.shields.io/badge/UI-React%2018%20%2B%20Vite-61DAFB?logo=react&logoColor=black)
![uv](https://img.shields.io/badge/deps-uv-DE5FE9)
![Ruff](https://img.shields.io/badge/lint-ruff-D7FF64?logo=ruff&logoColor=black)
![mypy](https://img.shields.io/badge/types-mypy-2A6DB2)
![Local LLM](https://img.shields.io/badge/LLM-Qwen3--4B%20on%20mlx--lm%20(local)-000000)

[Quickstart](#quickstart) · [How it works](#how-it-works) · [Verification](#how-we-know-the-layout-survived) ·
[Development](#development) · [Architecture](docs/ARCHITECTURE.md) · [API](docs/API.md) · [Evaluation](docs/FIDELITY_EVALUATION.md)

</div>

<p align="center">
  <img src="docs/images/review-and-delivery.png" alt="Review screen: each suggestion is shown as tracked changes on the original paragraph with a margin note giving the reason and evidence; below, the delivery checks all passed and a download button is shown." width="760">
</p>

## Why this exists

Most AI resume tools regenerate your resume as new text, which throws away your
template, invents achievements and leaves you to spot what changed. This project
takes the opposite approach:

| | Typical AI rewrite | This project |
|---|---|---|
| Output | A new document | **Your uploaded `.docx`**, minimally edited |
| Formatting | Rebuilt or lost | Runs, styles, tables, headers, images and page setup preserved byte-for-byte outside edited text |
| Control | Accept the whole rewrite | **Accept or reject each edit**; nothing is applied without approval |
| Facts | Model may embellish | Every edit must quote resume evidence; unsupported numbers, tools, certifications and job keywords are **rejected by code** |
| Trust | "Looks fine" | Output is re-parsed, diffed and **rendered side by side**; failures block the download |
| Privacy | Cloud API | Runs on a **local model** (Qwen3-4B on mlx-lm) by default; files are auto-deleted |

## Quickstart

**Prerequisites:** macOS with Homebrew or Debian/Ubuntu with apt, plus a
model server you run yourself. `setup.sh` installs uv, the Python deps,
Node.js and LibreOffice + poppler (layout check). It does not install a
model or model server.

The default model is `mlx-community/Qwen3-4B-Instruct-2507-4bit`, served by
[mlx-lm](https://github.com/ml-explore/mlx-lm)'s OpenAI-compatible server on
port 8000. The API therefore runs on **8001**.

```bash
git clone https://github.com/joyrana/LangGraph-Resume-Agent.git && cd LangGraph-Resume-Agent
./setup.sh      # idempotent; --skip-system skips Homebrew/apt packages
# your model server, e.g. in another terminal:
#   mlx_lm.server --model mlx-community/Qwen3-4B-Instruct-2507-4bit --port 8000
./dev.sh        # API → http://127.0.0.1:8001 + UI → http://localhost:5173
```

Any OpenAI-compatible server (llama.cpp, vLLM, LM Studio) works: set
`OPENAI_BASE_URL` and `OPENAI_MODEL`.

<details>
<summary><b>Manual setup</b></summary>

```bash
cp env.example .env
uv sync --extra dev
(cd frontend && npm ci || npm install)
# plus: brew install --cask libreoffice && brew install poppler
#   or: apt install libreoffice-writer-nogui poppler-utils
```
</details>

Open the UI, upload a `.docx`, paste a job description and review the
suggestions. Interactive API docs are at `http://127.0.0.1:8001/docs`.

<details>
<summary><b>Run with Docker</b></summary>

```bash
docker compose up --build    # API on http://localhost:8001, using mlx-lm on the host (host.docker.internal:8000)
```

The image is Ubuntu 24.04-based (LibreOffice 24.2, the version the layout
thresholds were calibrated on), runs as a non-root user, has a health check,
and keeps data in the `resume-data` volume. Serve the frontend separately
(`npm run build` → any static host) and set `FRONTEND_ORIGIN`.
</details>

## How it works

```mermaid
flowchart TD
    A[Upload .docx] --> B{Validate<br/>DOCX only, safe}
    B -- rejected --> X[Specific error]
    B --> C[Parse + index<br/>stable location ids]
    C --> D[LLM proposes edits<br/>JSON only, 1 call]
    D --> E{Evidence validator<br/>deterministic}
    E -- unsupported --> R[Discarded with reason]
    E --> F[You accept / reject<br/>each edit]
    F --> G[Deterministic editor<br/>changes only w:t text]
    G --> H{Fidelity gates<br/>A · B · C · D}
    H -- FAIL --> Y[Download blocked]
    H -- REVIEW --> Z[Acknowledge warnings]
    H -- PASS --> W[Signed download]
    Z --> W
```

**The model suggests; code decides.** The model never sees document XML and
cannot call tools. It returns a JSON list of `{location_id, original_text,
proposed_text, reason, supporting_evidence}`. Everything after that is
deterministic:

1. **Evidence validation.** The quote must occur exactly once at an editable
   location, and the cited evidence must appear verbatim in the resume.
   Numbers, technologies, certifications and job-description keywords must be
   traceable to the resume or to facts you supplied, and changing a stated
   number is rejected. Turning a duty into an achievement ("worked on" → "led")
   is allowed only after you tick *This claim is accurate*. Links, e-mail
   addresses, line breaks and oversized rewrites are rejected.
2. **Review.** Every decision is persisted with an audit trail. Concurrent
   tabs can't overwrite each other: each change requires the current
   `review_revision`.
3. **Editing.** Only the `w:t` text of the targeted runs changes. A token-level
   diff keeps unchanged words in their original runs (bold stays bold, links
   stay links). It is all-or-nothing, never touches the original upload, and
   copies every other package part unchanged.
4. **Finalization** is idempotent for the exact set of accepted edits and never
   calls the model. A failed check cannot be bypassed by retrying.

## How we know the layout survived

| Gate | Checks | On failure |
|---|---|---|
| **A · Integrity** | Output passes the upload validator, reopens in python-docx, CRCs valid, no parts lost, no new external links | Block |
| **B · Structure** | Untouched parts byte-identical; edited XML identical once edited text is blanked; sections, margins, columns, styles, lists, tables, images, links and run formats unchanged | Block |
| **C · Content** | Every paragraph equals the original plus *exactly* the accepted edits; rejected edits absent; no duplicates; no untraceable numbers | Block |
| **D · Visual** | Original and output rendered with LibreOffice. Edited regions are located precisely with colour-marked renders, then word positions, fonts, colours, line wraps, page flow, images, borders and pixels outside those regions are compared | Review (blank page or missing image: block) |

**Measured** with `python -m app.evaluation.fidelity_eval` on a 10-fixture
corpus (tables, nested tables, columns, sections, headers and footers, fields,
hyperlinks, images, tracked changes, text boxes, multi-page) using LibreOffice
24.2.7.2:

- **139 / 139** injected regressions were blocked end to end (font, colour,
  spacing, margins, page breaks, removed or swapped images, table widths,
  duplicated paragraphs, highlights, shading, corrupt packages, external
  templates…).
- **15 / 15** legitimate edits received the expected decision, including a
  long edit that pushes content onto the next page and correctly asks for
  review.
- The visual gate *alone* flags 110 / 110 visually detectable regressions with
  0 / 14 false alarms at the calibrated threshold.

These numbers come from a small synthetic corpus and LibreOffice is a proxy for
Word. See [the evaluation report](docs/FIDELITY_EVALUATION.md) for methodology,
the calibration history and limitations before relying on them.

## Project structure

```text
app/
├── api/           FastAPI routes, schemas, error envelope, middleware
├── core/          config (validated env), errors, JSON logging, tokens
├── document/      upload validation · OOXML parser · editor · fidelity gates
├── resume/        prompts · proposal schemas · evidence validator · edit policy
├── llm/           provider protocol (OpenAI-compatible/mlx-lm, disabled, scripted for tests)
├── workflow/      LangGraph graphs, typed state, nodes, routing
├── persistence/   SQLite repository + integrity-checked artifact store
├── services/      ResumeService — every use case, framework-free
└── evaluation/    fixture corpus, regression injectors, calibration, proposal eval, LLM judge
frontend/          React + TypeScript review UI (Vite)
tests/             unit · integration · security · evaluation
evaluation/        labelled datasets and machine-readable reports
docs/              architecture, API, fidelity evaluation, audit
```

## Configuration

Settings are environment variables (or `.env`), validated at startup. An
invalid value stops the server with a message naming the variable. Full list:
[`env.example`](env.example).

| Variable | Default | Purpose |
|---|---|---|
| `RESUME_LLM_PROVIDER` | `openai` | `openai` (any OpenAI-compatible server) · `disabled` |
| `OPENAI_BASE_URL` · `OPENAI_MODEL` | `http://127.0.0.1:8000/v1` · `mlx-community/Qwen3-4B-Instruct-2507-4bit` | Model endpoint (resume text is sent here) |
| `RESUME_LLM_TEMPERATURE` · `…_TIMEOUT_SECONDS` · `…_MAX_RETRIES` | `0.1` · `180` · `2` | Low-variance structured output with bounded retries |
| `RESUME_DEPLOYMENT_MODE` | `local` | `shared` requires `RESUME_API_AUTH_TOKEN` + `RESUME_SIGNING_SECRET` and hides `/docs` |
| `RESUME_SESSION_TTL_HOURS` | `24` | Automatic deletion of uploads, outputs and renders |
| `RESUME_MAX_UPLOAD_BYTES` | 5 MB | Also limits uncompressed size, part count and compression ratio |
| `RESUME_RENDERER_EXPECTED_VERSION` | unset (`24.2` in Docker) | A different renderer version downgrades PASS to review |
| `RESUME_VISUAL_GATE_REQUIRED` | `false` | Block delivery when layout can't be verified |

## Development

```bash
uv sync --extra dev                                   # Python deps incl. pytest, ruff, mypy, debugpy
uv run pytest                                         # all suites (~1 min with LibreOffice)
uv run pytest -m "not renderer"                       # skip LibreOffice-dependent tests
uv run ruff check . && uv run ruff format --check .   # lint + format
uv run mypy app                                       # type check
(cd frontend && npx tsc --noEmit)                     # frontend type check
```

| Suite | Covers |
|---|---|
| `tests/unit` | parser, locations, editor, evidence validator, proposer, fidelity gates, config, logging |
| `tests/integration` | full workflow through the service (scripted model, real renderer); HTTP contract tests |
| `tests/security` | spoofed types, zip bombs, XXE, traversal, macros, encryption, external templates, prompt injection, hidden-text injection |
| `tests/evaluation` | corpus determinism, labelled-dataset regression guards, LLM-judge rules and metrics |

Tests use a **scripted model**, so they are deterministic, offline and free.
`RUN_LIVE_LLM_TESTS=1 uv run pytest -m live_llm` runs the tests that call the
real model. Evaluate a real model with:

```bash
uv run python -m app.evaluation.proposal_eval --live   # schema validity, grounding rate, latency, tokens
uv run python -m app.evaluation.fidelity_eval          # recalibrate the gates (~30 min)
```

### LLM-as-a-judge

A second model grades each edit on a 1–5 rubric: **faithfulness** (no facts
beyond the resume and candidate notes), **meaning preservation** (no inflated
scope or leadership), **writing quality** and **job relevance**. It also lists
any unsupported claims. The judge writes its rationale before its scores.
Pass/fail is computed in code (faithfulness ≥ 4, meaning ≥ 4, no unsupported
claims), not chosen by the model. The judge only measures quality. It does not
gate delivery; the deterministic evidence validator does.

```bash
# 1. Calibrate the judge: compare its fabrication flag with the human labels in proposals_v1.json
uv run python -m app.evaluation.judge_eval --calibrate --min-score 0.85
# 2. Grade live proposals: generate for every corpus fixture, validate, then judge what survives
uv run python -m app.evaluation.judge_eval --min-score 0.9
```

Reports go to `evaluation/reports/judge_*.json` (score, fabrication recall,
false-alarm rate or mean rubric scores, and each failure with its rationale).
`--min-score` exits non-zero for CI. Set `RESUME_JUDGE_MODEL` to grade with a
different model than the generator, because models grade their own output
leniently. Changing the judge prompt bumps `JUDGE_PROMPT_VERSION`.

### Debugging (debugpy)

```bash
./dev.sh --debug           # API under debugpy on 127.0.0.1:5678 ($DEBUGPY_PORT)
./dev.sh --debug --wait    # block startup until a debugger attaches
uv run python -m debugpy --listen 5678 --wait-for-client -m app.evaluation.judge_eval --calibrate   # any module
```

In VS Code, [`.vscode/launch.json`](.vscode/launch.json) provides *API:
launch*, *API: attach to ./dev.sh --debug*, *Pytest: current file*, both judge
evaluations, and *Python: current file*. Other editors: attach any DAP client
to port 5678.

**Conventions:** typed Python (Pydantic models at every boundary); a small,
framework-free service layer; graph state holds ids, never documents; every
prompt change bumps `PROMPT_VERSION`; every bug fix adds a regression test or a
labelled dataset case.

## API at a glance

`POST /api/sessions` (multipart upload) → poll `GET /api/sessions/{id}` →
`POST /api/sessions/{id}/decisions` → `POST /api/sessions/{id}/finalize` →
`POST …/finalizations/{fid}/download-link` → `GET /api/downloads/{token}`.

Every session call sends `X-Session-Token`. Errors share one envelope:
`{"error": {"code", "message", "details", "correlation_id"}}`. Full reference
and breaking changes from 0.2: [docs/API.md](docs/API.md).

## Production readiness

| Area | What's in place |
|---|---|
| **Configuration** | Every setting is an environment variable validated at startup; an invalid value stops the server and names the variable |
| **Deployment modes** | `local` by default; `shared` requires an API auth token and a signing secret, and hides `/docs` |
| **Container** | Ubuntu 24.04 image with a pinned LibreOffice, non-root user, `/health` health check, 2 uvicorn workers |
| **Data lifecycle** | Uploads, outputs and renders are deleted after `RESUME_SESSION_TTL_HOURS` (24 by default) or on request; signed downloads expire in 5 minutes |
| **Correctness under concurrency** | Each review change requires the current `review_revision`, so two tabs can't overwrite each other; finalization is idempotent for the same accepted edits |
| **Storage integrity** | SQLite repository plus an artifact store that checks integrity on read; the original upload is never modified |
| **Observability** | JSON logs with a correlation ID per request, with resume content redacted |
| **Errors** | One error envelope with stable codes (for example `rate_limited`, `payload_too_large`) |
| **CI** | Ruff, format check, mypy and the test suites on Python 3.11–3.13; renderer tests with LibreOffice; frontend build; Docker build with a `/health` smoke test (`.github/workflows/ci.yml`) |
| **Dependencies** | Weekly Dependabot updates for uv, npm, GitHub Actions and the base image |

**Notes for operators:** the rate limiter is per process, so with 2 workers the effective limit is about twice `RESUME_ANALYSIS_RATE_LIMIT_PER_HOUR`. SQLite and local artifact storage suit a single host; several hosts would need a shared database and object storage.

## AI safety, evaluations and guardrails

At a glance; each row links to where the detail lives.

| Practice | What it does | Where |
|---|---|---|
| **The model suggests, code decides** | One JSON-only model call with no tools and no XML; every proposal is re-validated deterministically before you see it | [How it works](#how-it-works), `app/resume/edit_proposer.py` |
| **Anti-fabrication validator** | Rejects edits whose numbers, technologies, certifications or job keywords can't be traced to the resume or your stated facts, plus links, e-mail addresses, oversized rewrites and changed numbers | `app/resume/evidence_validator.py`, `edit_policy.py`, `claims.py` |
| **Verbatim evidence** | Each edit must quote its supporting evidence exactly from a visible resume paragraph | `EvidenceValidator._validate_one` |
| **Human in the loop** | Nothing is applied until you accept it; inflated claims ("worked on" → "led") need an explicit *This claim is accurate* tick; decisions are audited and revision-checked | review API, `app/workflow/` |
| **Prompt-injection defence** | Resume, job description, company details and notes are marked as untrusted data in delimiters they can't close; the system prompt says to ignore instructions inside them | `app/resume/prompts.py` |
| **Hidden-text defence** | Hidden, white or tiny text in the .docx (`w:vanish`, `webHidden`, white or ≤2pt font) is kept in the file but never shown to the model or accepted as evidence, and the user is told it's there | `run_is_hidden` in `docx_parser.py`, `Block.model_text` |
| **Structured output** | A JSON schema is sent with the request and every proposal is validated with Pydantic; an invalid proposal is rejected with a reason, and a fully invalid reply gets one re-ask listing the problems | `edit_proposer._parse_batch`, `proposal_models.py` |
| **Input and upload limits** | Size, zip-ratio, member-count and structure checks; XXE-safe parsing; macros, encryption and external templates rejected; character caps on every text field | `app/document/upload_validator.py`, `app/core/config.py` |
| **Rate limiting** | 30 new or retried analyses per client per hour by default (`RESUME_ANALYSIS_RATE_LIMIT_PER_HOUR`), because each one is a model call | `app/core/rate_limit.py` |
| **Privacy** | Resume content is redacted from logs; files are purged after the TTL or on request; a startup warning appears if the model endpoint isn't local | `app/core/logging.py`, [Security & privacy](#security--privacy) |
| **Versioned prompts** | Any prompt change must bump `PROMPT_VERSION` or `JUDGE_PROMPT_VERSION` | `prompts.py`, `llm_judge.py` |

### Evaluations

| Eval | Measures | Latest result |
|---|---|---|
| **Proposal eval** (`app.evaluation.proposal_eval`) | 33 labelled cases: grounded edits, fabricated numbers and money, invented technologies and certifications, leadership and outcome inflation, injected links and e-mails, newline injection | 16/16 unsupported or inflated claims blocked; 0% false rejection of grounded edits; 100% label agreement (offline) |
| **LLM-as-a-judge** (`app.evaluation.judge_eval`) | Faithfulness, meaning preservation, writing quality and job relevance on a 1–5 rubric; pass/fail computed in code; calibrated against human labels | See [LLM-as-a-judge](#llm-as-a-judge) |
| **Fidelity eval** (`app.evaluation.fidelity_eval`) | Whether the layout survived: 139 injected regressions and 15 legitimate edits across 10 fixtures | 139/139 blocked, 15/15 correct; see [How we know the layout survived](#how-we-know-the-layout-survived) |
| **Security tests** (`tests/security`) | Spoofed types, zip bombs, XXE, traversal, macros, encryption, external templates, prompt injection in the resume and job description, hidden-text injection | Run in `uv run pytest` |

## Security & privacy

- **Untrusted input by default.** Uploads are size-, ratio- and
  structure-checked and parsed with entity resolution off. Macros, encrypted
  files and external templates are rejected, and nothing in a document is
  executed.
- **Prompt-injection resistant by construction.** Resume and job text are
  delimited data, the model has no tools, and every output is re-validated.
  Instructions hidden in a resume can't add links, claims or keywords.
- **Isolation.** Per-session 256-bit capability tokens (stored hashed);
  HMAC-signed downloads that expire after 5 minutes; artifacts addressed by
  server-generated ids; a wrong token is indistinguishable from a missing
  session.
- **Data minimisation.** Logs are JSON with resume content redacted. Files are
  purged after the TTL or immediately via *Delete my files*. The server warns
  at startup if the model endpoint is not local.

Details and threat model: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#security-model).

## Limitations

- **Read-only content.** Text boxes, field results, tracked changes, content
  controls, equations, footnotes and comments are preserved but not editable.
  Edits can't cross links, images, tabs or line breaks.
- **LibreOffice approximates Word.** Word may wrap lines slightly differently;
  the UI says so.
- **Small calibration corpus.** It is synthetic and does not yet include real
  Word-authored templates, so treat the evaluation numbers as a starting point.
- **Single-host deployment.** SQLite is used for storage, and sessions are
  isolated by token rather than user accounts (no SSO).
- **Conservative validator.** New word forms or abbreviations not in the
  resume (e.g. "Dockerized", "CKA") are rejected.

## Troubleshooting

| Symptom | Fix |
|---|---|
| "The language model service could not be reached" | Start `mlx_lm.server … --port 8000`; check `OPENAI_BASE_URL`; then **Try analysis again** |
| "Model service rejected the request" | Check `OPENAI_MODEL` matches `curl 127.0.0.1:8000/v1/models` |
| "Rendered layout compared: Not run" | Install LibreOffice + poppler or set `RESUME_SOFFICE_PATH`; check `GET /ready` |
| "Renderer version … differs from pinned" | Use LibreOffice 24.2, or recalibrate and update `RESUME_RENDERER_EXPECTED_VERSION` |
| Upload rejected: "links to external content" | Embed the linked template or image in Word and save again |
| "No editable text was found" | The text lives in text boxes; move it into normal paragraphs |
| No suggestions | Nothing could be backed by evidence; add true facts under *Facts you can confirm* |

## Contributing

1. Branch from `main` (`feat/…`, `fix/…`).
2. Keep changes small and covered by tests. Document-handling changes should
   add a corpus fixture or regression injector. Validator changes should add
   cases to `evaluation/datasets/proposals_v1.json`.
3. Before opening a PR, run `pytest`, `ruff check`, `ruff format --check`,
   `mypy app` and `npx tsc --noEmit`.
4. Explain user-visible and API changes in the PR description and update
   `docs/`.

This repository does not yet include a license file. Add one before accepting
outside contributions.
