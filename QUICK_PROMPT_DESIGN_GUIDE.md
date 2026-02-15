# Log Analyzer Prompt Design - Quick Guide

## What this solves

- Analyze two log inputs for one user journey.
- Input 1: full logs (`Logs/general.json`).
- Input 2: error-only logs (`Logs/error.json`).
- Use JIRA ticket context (`--jira-id PROJ-1234`).
- Identify one root-cause system (`source_category`) for handoff.
- Do not suggest fixes. Only provide issue context.

## How the prompt handles your requirement

- It forces root-cause attribution to one system only.
- It prioritizes earliest error origin and deepest failing system.
- It separates root cause from downstream symptom errors.
- It builds a propagation chain (origin -> affected services -> client failure).
- It extracts key identifiers for fast debugging in next step.
- It enriches the result with JIRA summary/description/priority.
- It explicitly blocks fix recommendations.

## What was added

- `Prompt/system_prompt.md`
  - Central rule set for LLM behavior and output constraints.
- `src/prompt_builder.py`
  - Builds final user prompt from logs + mapping + JIRA context.
- `src/analyzer.py`
  - Orchestrates load, JIRA fetch, prompt build, LLM call, parse.
- `src/jira_client.py`
  - Fetches JIRA details from REST API.
- `src/loader.py`
  - Loads full logs, error logs, and source mapping.
- `src/models.py`
  - Defines strict output model (`AnalysisResult`).
- `main.py`
  - CLI entry and output writer.

## How JIRA context is used

- JIRA key, summary, description, priority, status, labels are fetched.
- This context is included with logs in the LLM user prompt.
- LLM is instructed to map user-facing JIRA symptom to technical log root cause.
- JIRA key and severity context are expected in `error_message`.

## Core rules in the system prompt

- First-Error-Origin: use earliest error as primary signal.
- Deepest-in-Stack: pick deepest failing source in call chain.
- Error Propagation Chain: explain how failure moved across systems.
- Correlation vs Causation: ignore unrelated warnings/errors.
- Full Journey Context: include what user was doing before failure.
- Retry Pattern Detection: mark transient vs persistent failure.
- Key Identifier Extraction: include trace/order/user/SKU/error/status IDs.
- JIRA Enrichment: merge ticket context with log evidence.
- Single Repository Attribution: output exactly one `source_category`.
- No Fix Suggestions: no patch or code change recommendation.

## Final output format

```json
{
  "error_message": "Root cause summary with chain, key IDs, and JIRA context.",
  "repository": "inventory-db",
  "file_context": null,
  "create_pr": true
}
```

## Example output

```json
{
  "error_message": "Root cause is DBDeadlock (sql_state=40P01) in inventory-db while locking SKU-XYZ-L. Propagation: inventory-db -> inventory-service (HTTP 500) -> checkout-service (HTTP 502) -> api-gateway (HTTP 500). Retry attempt failed with same error. trace_id=t-5001, order_id=50001, user_id=101. JIRA PROJ-1234 matches checkout failure symptom.",
  "repository": "inventory-db",
  "file_context": null,
  "create_pr": true
}
```

## Important logic to know (quick)

- `main.py -> main()`
  - Reads `--jira-id`, runs analyzer, writes JSON to `Output/`.
- `src/analyzer.py -> run(jira_id, settings)`
  - Main pipeline:
    - load logs/mapping
    - fetch JIRA
    - build prompts
    - call LLM
    - parse strict JSON output
- `src/prompt_builder.py -> build_user_prompt(...)`
  - Injects:
    - JIRA context
    - source-category mapping
    - error log sequence
    - full log sequence
- `src/analyzer.py -> _parse_llm_response(raw)`
  - Handles plain JSON and fenced JSON safely.
- `src/models.py -> AnalysisResult`
  - Enforces output contract for downstream agent handoff.

## Why this is reliable for handoff

- Strong, explicit rules reduce ambiguous LLM answers.
- Structured output keeps downstream automation predictable.
- Root-cause selection is constrained to one source category.
- Output includes enough context for next agent to open correct codebase quickly.
