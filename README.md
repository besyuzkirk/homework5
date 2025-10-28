## Project: Support Ticket Structured Extraction (Gemini 2.5 Flash)

### Goal
- Extract a strict structured JSON from each support ticket text row in `support_tickets_minimal.csv` via Google Gemini 2.5 Flash.
- Flow: LLM → Pydantic validation → pretty JSON to stdout → append-safe JSONL to `logs/outputs.jsonl`.

### Tech & Versions
- Python 3.12
- LLM: Google Gemini 2.5 Flash (`langchain-google-genai`)
- Framework: LangChain `0.3.26`
- Validation: Pydantic v2 (extra="forbid")
- Config: `GOOGLE_API_KEY` via `.env`
- Storage: No DB; console + JSONL only

### Schema (LLM output equals Pydantic model)
{
  "issue_type": "billing | technical | account | general",
  "urgency": "low | medium | high",
  "channel": "phone | email | chat | unknown",
  "entities": {
    "amount": "number | null",
    "invoice_period": "string | null",
    "ticket_id": "string | null",
    "device": "string | null",
    "address_move": "boolean | null"
  },
  "summary": "string",
  "status_suggestion": "open | in_progress | resolved"
}

### Behavior
- Top-level fields are required enums.
- `entities` values are coerced when possible (e.g., "49.90" → 49.9, "yes" → true), otherwise `null`.
- Unknowns: `channel` → `unknown`; nested fields → `null`.
- Empty/very short inputs: defaults to `issue_type=general`, `urgency=low`, `channel=unknown`, nested `null`, short `summary`.

### CLI
- Required argument: CSV path
- One run id (`uuid4`) per execution; per-row `source_id` (CSV `id` if present, else row index)
- For each row: LLM → Pydantic → pretty JSON to stdout AND one-line JSON to `logs/outputs.jsonl`
- Final console summary: processed, skipped, errors

### Environment
- `.env` is required; API key is never hardcoded
- `.env` example (value omitted): `GOOGLE_API_KEY=`

### `logs/outputs.jsonl` Format
- Exactly one JSON object per line, not multi-line
- Fields:
  - `run_id`: uuid4 for the program run
  - `source_id`: CSV `id` or row index
  - `output`: schema-valid Pydantic JSON (no extra fields)

Example line shape:
{
  "run_id": "<uuid4>",
  "source_id": "<csv-id-or-index>",
  "output": { /* strict schema JSON */ }
}

### Structure
- `src/models.py`: Pydantic enums and models
- `src/llm_chain.py`: LangChain chain with Gemini 2.5 Flash and strict structured output
- `src/csv_utils.py`: CSV iterator and `source_id` discovery
- `src/pipeline.py`: Retry logic, validation, stdout + JSONL writes
- `src/cli.py`: Argparse CLI, `.env` loading, final summary
- `src/logger_utils.py`: Console logging helpers
- `pyproject.toml`: Dependencies and CLI entrypoint

### Notes
- Rate limit/timeout: low temperature, reasonable timeout, limited retries (backoff)
- Determinism: schema-focused output, low temperature
- Mixed-language inputs supported (TR/EN)


