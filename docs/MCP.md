# Use BillBack from your AI assistant (MCP) and the public API

BillBack's lookups are available to any AI assistant that speaks the [Model Context Protocol](https://modelcontextprotocol.io)
(Claude Desktop, Claude Code, and others), and to any program through the HTTP API.

The tools are **read-only and plain code**: no AI call runs behind them, so they cost nothing and can't run up a bill.
Only the curated, cached hospital policies are served. **Nothing about the person is stored**: what you pass in is used
for that one call and dropped. Results are "likely", never a guarantee, and the person reviews and sends the
application themselves.

## Tools

| Tool | What it does | Returns |
|---|---|---|
| `search_hospitals(query, limit=8)` | Find a curated hospital by name, other name, city or 2-letter state | `slug`, `name`, `state`, `city`, `score` |
| `get_policy_rules(hospital_slug)` | The policy's rules as BillBack read them | free-care and discount limits (% of the federal poverty guideline), asset test, residency, application window; **each with the policy's own sentence, its page, a confidence, and `needs_checking`** |
| `check_eligibility(hospital_slug, household_size, annual_income, state)` | The plain-code rules engine with the 2026 HHS poverty guidelines (same function as `POST /api/eligibility`) | `status` (likely_free / likely_discounted / probably_not_eligible / cannot_determine), % of the guideline, the sentence + page behind it, caveats |
| `build_packet(hospital_slug, household_size, annual_income, state, account_number?, amount_due?, service_date?, lang=en\|es)` | Request letter + document checklist as a PDF, built from the engine's own result (the caller can't set the outcome) | a short summary + the PDF as an embedded resource |

Inputs are checked by schema (household 1–20, income $0–$10M, 2-letter state). A bad slug comes back as a readable tool
error ("no curated policy for …; use search_hospitals first").

## Set up (Claude Desktop, about 2 minutes)

1. Clone the repo and install the MCP extra (hashed pins):
   ```bash
   python3.12 -m venv .venv
   .venv/bin/pip install --require-hashes -r requirements-mcp.txt
   ```
2. Claude Desktop → Settings → Developer → Edit Config, and add (use your own absolute path):
   ```json
   {
     "mcpServers": {
       "billback": {
         "command": "/ABSOLUTE/PATH/TO/Global-AI-Builder-s-Challenge/.venv/bin/python",
         "args": ["-m", "backend.mcp_server"],
         "env": { "PYTHONPATH": "/ABSOLUTE/PATH/TO/Global-AI-Builder-s-Challenge" }
       }
     }
   }
   ```
3. Restart Claude Desktop. Try: *"Use BillBack: a family of 3 in Wisconsin earning $30,000 got a bill from Fort
   HealthCare. Do they likely qualify for help, and what does the policy say?"*

Claude Code: `claude mcp add billback -e PYTHONPATH=$PWD -- $PWD/.venv/bin/python -m backend.mcp_server` (from the repo root).

## HTTP API and OpenAPI docs

Interactive docs: **`/api/docs`** (Swagger UI); machine-readable spec: **`/api/openapi.json`**. Locally:
`http://localhost:8000/api/docs`. The AI-backed routes (`/api/bill/read`, `/api/policy/read`) are rate-limited and
spend-capped by the security layer; the lookup routes above are plain code.

## How it's tested

`backend/tests/test_mcp_server.py`: every tool through a real MCP client in-process, the same answer as the HTTP API for
eligibility, the PDF is a PDF, bad slugs and out-of-range inputs come back as errors, and the stdio entry point Claude
Desktop runs (`python -m backend.mcp_server`) answers a call end to end. Runs in CI.

## Versions and licenses

Official MCP Python SDK `mcp==2.3.0` (MIT), pinned with hashes in `requirements-mcp.txt` and `requirements-dev.txt`.
Not part of `requirements.txt`, so the deployed web app doesn't carry it.
