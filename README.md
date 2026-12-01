# Document-to-C4 Architecture Review Agent

A command-line application that turns architecture documentation into an evidence-backed architecture assessment, a best-practice review and C4 diagrams. It uses Python, LangChain and LangGraph with a configurable LLM provider.

## 1. Overview

Architecture documents often describe the intended design without specifying every implementation detail. Reviewing them manually involves extracting components and relationships, identifying missing information, checking standards and preparing diagrams. This application separates those responsibilities into two agents so that the review is based on validated source information rather than assumptions.

- **Agent 1 — Input Review:** extracts documented facts, identifies missing or ambiguous information and prepares clarifying questions.
- **Agent 2 — Architecture Review:** evaluates the validated facts against the supplied standards, produces findings and recommendations, and generates C4 context and container diagrams.

The application is a sequential, stateful workflow, not a conversational chatbot. It requires no UI, database or vector store. Both agents use the provider selected in `.env`; Python handles evidence retrieval, validation and output generation.

## 2. Architecture and execution flow

```mermaid
flowchart TD
    A[Solution architecture] --> C[Document loader]
    B[Best practices] --> C
    C --> D[Agent 1: Input review]
    D --> E[Resolve evidence and validate assessment]
    E -->|Invalid: attempts remaining| D
    E -->|Valid| F[Structured input assessment]
    F --> G[Agent 2: Architecture review]
    C --> G
    G --> H[Review design and standards in batches]
    H --> I[Assemble C4 relationships and validate review]
    I -->|Invalid: attempts remaining| G
    I -->|Valid| J[Render Markdown and Mermaid sources]
    J --> K[Publish output files]
    E -->|Retries exhausted| L[Stop with nonzero exit status]
    I -->|Retries exhausted| L
```

LangGraph controls the transitions between agents and their retry paths. Each agent has a maximum of three attempts by default. Agent 2 runs only after Agent 1 passes validation. Validation feedback is included in subsequent model requests. In the combined workflow, the assessment is passed through graph state in memory; it is not read back from a JSON file on disk.

### Technology stack

| Technology | Responsibility |
| --- | --- |
| Python 3.13 | Application runtime, document processing and deterministic output generation |
| LangChain Core / provider integrations | Model messages and structured responses |
| LangGraph | State management, conditional routing and bounded retries |
| Configured LLM | Fact extraction, review reasoning and diagram node selection |
| JSON Schema / jsonschema | Structural validation and output contracts |
| python-dotenv | Environment configuration |
| pytest | Offline unit tests |
| Docker | Reproducible Linux-based execution environment |
| Mermaid | C4 diagram source format; optional CLI rendering validation |

## 3. Getting started

### Prerequisites

- Docker Desktop running Linux containers (recommended on Windows), or Python 3.13 for local execution.
- An API key and model access for the configured provider.
- Internet access to the configured model API and package repositories during setup.
- Node.js and Mermaid CLI only if performing the optional diagram rendering check.

Use an environment authorized by your organization. The Docker approach avoids depending on Windows-native Python extensions on the host.

### Step 1 — Open the project

Extract the project archive and open PowerShell in the directory containing `Dockerfile`, `requirements.txt` and `app/`.

```powershell
cd "$HOME\Downloads\document-to-c4-agent-v4\document-to-c4-agent"
Get-ChildItem
```

Adjust the path to match the extraction location. All subsequent commands are run from the project root.

### Step 2 — Configure an LLM provider

```powershell
Copy-Item .env.example .env
notepad .env
```

Set the following values in `.env`:

```dotenv
LLM_PROVIDER=google
LLM_MODEL=gemini-3.1-flash-lite
LLM_API_KEY=your_api_key_here
LLM_BASE_URL=
MAX_INPUT_BYTES=60000
MAX_OUTPUT_TOKENS=16384
```

| Variable | Description |
| --- | --- |
| `LLM_PROVIDER` | `google` (Gemini), `anthropic` (Claude), `openai` (GPT), or `openai-compatible` |
| `LLM_MODEL` | Model identifier available to your account |
| `LLM_API_KEY` | API credential for the selected provider |
| `LLM_BASE_URL` | Optional endpoint override for OpenAI, Anthropic, and OpenAI-compatible services |
| `LLM_STRUCTURED_OUTPUT_METHOD` | Optional LangChain structured-output method override (`json_schema` or `function_calling`) |
| `MAX_INPUT_BYTES` | Conservative UTF-8 byte limit for messages plus provider schema, not a token count |
| `MAX_OUTPUT_TOKENS` | Maximum model output tokens per request |

Use the provider's corresponding model name and API key. `openai-compatible` works with services that expose an OpenAI-compatible chat-completions API; set both `LLM_BASE_URL` and `LLM_MODEL` for these services. `antigravity` is accepted as an alias for `openai-compatible`. Existing Gemini `.env` files using `GOOGLE_API_KEY` and `GEMINI_MODEL` continue to work when `LLM_PROVIDER` is unset. Never commit `.env` or include it in a submission archive. The supplied Docker ignore rules exclude it from the image build context.

### Step 3 — Build the Docker image

Start Docker Desktop if it is not running, then execute:

```powershell
docker info
docker build -t document-to-c4-agent-v4 .
```

The Dockerfile installs the dependencies into a Python 3.13 Linux image and copies the application into `/app`. Rebuild the image whenever source code or dependencies change.

### Step 4 — Verify the API connection

```powershell
docker run --rm --env-file .env document-to-c4-agent-v4 python test_gemini.py
```

A successful response contains `READY`. This verifies basic model connectivity, not the complete structured-output workflow.

### Step 5 — Run the automated tests

```powershell
docker run --rm document-to-c4-agent-v4 python -m pytest -v
```

The offline test suite does not require an API key.
GitHub Actions runs the same test suite and compiles the Python sources on every push and pull request. CI does not require provider credentials.

### Step 6 — Run both agents

```powershell
New-Item -ItemType Directory -Force outputs
docker run --rm --env-file .env -v "${PWD}/outputs:/app/outputs" document-to-c4-agent-v4
```

The default Docker command uses the supplied sample documents and skips the optional external Mermaid rendering check. The volume mount makes the generated files available on the host after the container exits.

A successful run prints attempt-level validation messages and `Saved outputs to outputs`. Agent 2 processes the sample standards in multiple requests, so the workflow may take longer than Agent 1 alone.

### Step 7 — Inspect the results

```powershell
Get-ChildItem outputs
Get-Content outputs\input_assessment.json -Encoding UTF8
Get-Content outputs\review.md -Encoding UTF8
```

### Run Agent 1 independently (optional)

Use this command when developing or debugging the input review without running Agent 2:

```powershell
docker run --rm --env-file .env -v "${PWD}/outputs:/app/outputs" document-to-c4-agent-v4 python -m app.main --architecture sample_documents/solution_architecture.md --standards sample_documents/best_practices.md
```

This produces only `outputs/input_assessment.json`. The combined command runs Agent 1 again; there is no separate Agent 2 CLI or resume-from-JSON option in this version.

### Run with your own documents

Place UTF-8 Markdown or text files in `sample_documents/`. Mount that directory to make changes available without rebuilding:

```powershell
docker run --rm --env-file .env -v "${PWD}/sample_documents:/app/sample_documents:ro" -v "${PWD}/outputs:/app/outputs" document-to-c4-agent-v4 python -m app.run --architecture sample_documents/my_architecture.md --standards sample_documents/my_standards.md --skip-mermaid-render
```

Replace the example filenames with your actual files. For standards, use a Markdown table with unique identifiers such as `BP-01` in the first column. If no such rows are detected, the application reviews document sections instead. Do not mix numbered standards with unnumbered requirements that also need individual coverage: the catalog uses the numbered rows when present.

### Alternative: local Python execution

In an authorized Python environment, run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python test_gemini.py
python -m pytest -v
python -m app.run --architecture sample_documents/solution_architecture.md --standards sample_documents/best_practices.md --skip-mermaid-render
```

Configure `.env` first as described above. If enterprise application control blocks native extensions, use an approved Docker environment or contact IT rather than disabling security controls.

## 4. Agent 1 — Input Review

**Purpose:** establish what the source architecture actually documents and what remains unknown, without evaluating compliance or recommending a new design.

The agent receives the architecture and standards documents, the input review requirements and the assessment schema. The loader splits documents into heading-based sections with identifiers such as `S2: 1. Overview`. Python then builds an evidence catalog from non-empty source lines, assigning IDs such as `A0001` and `B0042`.

The configured model extracts atomic facts across system overview, components, technologies, integrations, data flows and security. It selects evidence IDs instead of rewriting source excerpts. Python resolves those IDs back to the original document location and text before validation. Explicit directed relationships carry source and target names; other facts use null endpoints.

The output, `input_assessment.json`, contains:

| Field | Meaning |
| --- | --- |
| `metadata` | Input document filenames |
| `assessment_summary` | Summary and completeness status (`sufficient` or `needs_clarification`) |
| `extracted_facts` | Documented facts, categories, endpoints and supporting evidence |
| `missing_details` | Missing, ambiguous or contradictory information and related fact IDs |
| `clarifying_questions` | Questions linked to unresolved gaps |

For example, a documented Bronze layer can be recorded as a component fact with its original source excerpt. If the storage technology is not specified, the agent records a gap rather than assuming S3, GCS or another service.

Validation checks the original JSON Schema, unique identifiers, source excerpts, architecture-only fact evidence, paired endpoints, gap references and question coverage. A `needs_clarification` result is valid and does not prevent Agent 2 from running; it means the architecture has unresolved information.

## 5. Agent 2 — Architecture Review

**Purpose:** evaluate the existing architecture against the supplied best practices and produce a review that distinguishes documented design from recommendations.

Agent 2 consumes the validated assessment and the original documents held in graph state. Its requirements and internal review schema define the expected review structure. The review template is loaded and passed to the reviewer factory; in V4, the actual report layout is implemented in `generators.py`, not dynamically rendered from that template.

The review is split into two stages:

1. **Architecture and diagram analysis:** The configured model summarizes the architecture, describes key flows and selects diagram nodes from names found in Agent 1 facts. Python assigns unique node IDs and constructs relationships only when both selected endpoints match an explicit directed fact.
2. **Standards assessment:** Python catalogs the supplied standards and groups them into batches of five. The configured model evaluates each required standard independently. Python merges the findings and attaches the original standard location and excerpt. The sample has 22 standards, so a successful Agent 2 attempt uses one design request and five standards requests.

Each standard is assigned one of these statuses:

| Status | Meaning |
| --- | --- |
| `aligned` | Documented evidence supports the standard |
| `conflict` | Documented evidence conflicts with the standard |
| `insufficient_evidence` | The available documentation does not establish alignment or conflict |
| `not_applicable` | The standard is not relevant to the reviewed scope |

The review validator checks schema conformance, standards coverage, evidence references, supported node names, node types, unique IDs, system boundaries and directed relationship endpoints. Findings marked aligned or conflict must reference existing facts.

## 6. Generated deliverables

```text
outputs/
├── input_assessment.json        # Agent 1: structured assessment
├── review.md                    # Agent 2: architecture review report
├── architecture.mmd             # Agent 2: C4 Level 1 (system context)
└── architecture_container.mmd   # Agent 2: C4 Level 2 (container)
```

`review.md` includes the review overview, architecture summary, key data flows, standards findings and recommendations, diagram limitations, open questions, conclusion and evidence index. Fact IDs connect findings back to the original architecture evidence in the assessment.

The context diagram describes the system and documented external actors or systems. The container diagram describes documented applications and data stores within a system boundary. A C4 container is a logical application or data store, not necessarily a Docker container. When the source does not establish container boundaries, the diagram may intentionally omit uncertain nodes.

### Viewing and validating diagrams

Open the `.mmd` files in a Mermaid-compatible editor. For non-confidential sample data, [Mermaid Live Editor](https://mermaid.live/) is also an option.

For local parser/render validation, install Node.js and Mermaid CLI in an approved environment:

```powershell
npm install -g @mermaid-js/mermaid-cli
mmdc -i outputs/architecture.mmd -o outputs/architecture.svg
mmdc -i outputs/architecture_container.mmd -o outputs/architecture_container.svg
```

Alternatively, run `python -m app.run` with the input flags and without `--skip-mermaid-render` in an environment with `mmdc` installed. The application then renders both diagrams in a temporary directory before publishing the four deliverables. SVGs from this internal check are not retained. The supplied Docker image does not install Mermaid CLI.

## 7. Repository structure and code walkthrough

```text
document-to-c4-agent/
├── app/
│   ├── __init__.py
│   ├── main.py                  # Agent 1 CLI
│   ├── run.py                   # Combined CLI and output publication
│   ├── documents.py             # UTF-8 document loader
│   ├── evidence.py              # Source catalog and evidence resolution
│   ├── llm_factory.py           # Provider configuration and structured output
│   ├── agent.py                 # Agent 1 implementation
│   ├── graph.py                 # Standalone Agent 1 workflow
│   ├── validation.py            # Assessment validation
│   ├── architecture_review.py   # Agent 2, standards and C4 assembly/validation
│   ├── pipeline.py              # Combined LangGraph workflow
│   └── generators.py            # Markdown and Mermaid generation
├── requirements/                # Agent-specific functional/non-functional requirements
├── schemas/                     # Assessment and review JSON Schemas
├── sample_documents/            # E-commerce architecture and best practices
├── templates/review.md          # Reference report structure
├── tests/                       # Offline unit tests
├── test_gemini.py                # Live connectivity smoke test
├── requirements.txt             # Python dependencies
├── .env.example                 # Configuration template
├── .dockerignore
├── .gitignore
├── Dockerfile
└── README.md
```

For a code walkthrough, start with `app/run.py`, follow the graph in `pipeline.py`, and then inspect the two agent implementations and their validators.

| Module / function | Implementation responsibility |
| --- | --- |
| `run.py: main()` | Parses arguments, loads requirements/schemas/documents, invokes the combined graph, generates files, optionally checks Mermaid rendering and publishes outputs |
| `main.py: main()` | Runs Agent 1 independently and writes the validated JSON using a temporary file |
| `documents.py: load_document()` | Rejects empty or unsupported files and creates stable heading-based sections for a given input |
| `evidence.py: catalog(), hydrate_assessment()` | Builds source-line IDs and restores original evidence selected by the model |
| `llm_factory.py: get_llm()` | Configures the selected provider with environment variables, temperature zero, a 180-second timeout and no provider-level retries |
| `llm_factory.py: provider_schema(), structured_output(), invoke_structured()` | Adapts schemas, requests provider-compatible structured output and checks parsing errors |
| `llm_factory.py: check_budget(), safe_error()` | Checks conservative request size and limits exception detail exposed in logs |
| `agent.py: build_reviewer()` | Builds Agent 1 prompt and callable, including evidence catalog and prior validation errors |
| `validation.py: validate_assessment()` | Enforces assessment schema and cross-record/source integrity rules |
| `graph.py: build_graph()` | Implements standalone Agent 1 review/validate/retry transitions |
| `architecture_review.py: build_architecture_reviewer()` | Builds Agent 2 design analysis and batched standards evaluation |
| `architecture_review.py: standard_catalog(), assemble_diagrams()` | Identifies standards and deterministically assigns C4 node IDs and edges |
| `architecture_review.py: validate_review()` | Checks review schema, evidence, standards coverage and diagram integrity |
| `pipeline.py: build_pipeline()` | Passes validated state between agents and controls independent retry counters |
| `generators.py: report(), diagrams()` | Converts validated review data into Markdown and Mermaid C4 source without another LLM call |

## 8. Testing and reliability

The offline test suite covers the following areas:

| Test module | Coverage |
| --- | --- |
| `test_validation.py` | Valid assessment, fabricated evidence, duplicate facts, document loading and invalid questions |
| `test_provider_schema.py` | Provider schema conversion |
| `test_llm_factory.py` | Provider selection, legacy Gemini configuration and structured-output method |
| `test_structured_response.py` | Structured response parsing and error handling |
| `test_evidence.py` | Evidence hydration and invalid evidence references |
| `test_review_assembly.py` | Sample standards coverage, deterministic relationship IDs and section fallback |

The combined workflow stages generated files in a temporary directory and publishes them only after validation and any enabled rendering checks pass. A validation failure returns exit code 1 and does not publish new files. Existing outputs are not automatically deleted; use a fresh output directory when comparing runs. Publication of the four files is not a transactional operation across filesystem failures.

The original workflow was verified with Gemini in Docker. Offline tests do not establish semantic accuracy or completeness, and successful generation is not proof of Mermaid rendering unless that check was enabled.

## 9. Troubleshooting

| Symptom | Action |
| --- | --- |
| Docker engine unavailable | Start Docker Desktop and check `docker info`. |
| `ormsgpack` DLL blocked by application control | Use an approved Linux container or ask IT to approve the dependency. |
| Missing API key or model | Check `.env` contains `LLM_PROVIDER`, `LLM_MODEL` and `LLM_API_KEY` for the selected provider; do not print the key. |
| HTTP 404 | Confirm the configured model is available to your API account. |
| HTTP 429 / 503 | Check quota or service availability and retry later. Avoid repeatedly consuming free-tier quota. |
| Evidence validation failure | Inspect the attempt log and source document; verify evidence catalog selection and source text. Do not disable validation. |
| Standards coverage mismatch | Check unique `BP-xx` identifiers and required batch keys. |
| Unsupported node / relationship | Check Agent 1 fact names, directed endpoints and supporting fact references. |
| Input exceeds preflight budget | Reduce document scope or adjust the byte limit after checking model context capacity. |
| Old code still running | Rebuild the Docker image and use the matching image tag. |
| Garbled punctuation in PowerShell | Read output with `Get-Content -Encoding UTF8`. |
| Missing Mermaid CLI | Install the CLI in an approved environment or explicitly skip rendering for development. |

## 10. Design decisions, security and limitations

The key design decision is to use the LLM for interpretation and reasoning while keeping evidence lookup, schema validation, identifier assignment and file generation deterministic. This reduces avoidable formatting and reference errors and makes the workflow easier to test.

- Evidence validation confirms that excerpts exist in the source; it does not prove that the excerpt logically supports every generated claim. Extraction completeness and recommendations require human review.
- Markdown and plain text are supported. PDF/DOCX ingestion, OCR, RAG and vector search are outside the current implementation.
- The application processes documents in memory and rejects oversized requests rather than silently truncating them. Agent 2 standards batching does not remove the per-request context limit.
- The prompts treat documents as untrusted data. This mitigates but does not eliminate prompt injection. Use only documents approved for processing by the selected external model API.
- API keys are supplied through environment variables; application diagnostics avoid dumping raw model responses. Review provider logging and organizational data policies before processing sensitive material.
- Model responses may vary even at temperature zero. Dependency ranges are specified rather than a fully pinned lockfile; exact reproducibility would require locking versions.
- Retries are bounded, but there is no persistent checkpointing, exponential backoff, distributed execution or production monitoring in this assessment implementation.
- Diagram validation checks references and documented relationships. It cannot infer undocumented deployment boundaries or guarantee complete C4 coverage. The default Docker run does not validate Mermaid rendering.

## 11. Assessment summary

The project demonstrates a two-stage architecture review workflow with explicit responsibilities, structured LLM responses, source traceability, deterministic validation and conditional orchestration. The final deliverables are intended to help an architect understand the existing design, identify information gaps, assess standards alignment and communicate the documented system through C4 diagrams. The tool supports architecture review; it does not replace architectural judgment or certify compliance.
