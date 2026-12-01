# services/tools (M5)

The only module with internet access (NetworkPolicy `allow-tools-internet`).

- `POST /fetch` `{url, method?, payload?}`: HTTPS to allow-listed domains on public addresses, redirects re-checked,
  robots.txt where it applies, minimum interval and back-off per domain, cache, sanitiser. Answers 403 refused,
  429 rate limited, 502 source failed. Fields: `content`, `content_type`, `removed_instructions`, `cached`,
  `retrieved_at`.
- `POST /llm` `{messages, max_tokens?, temperature?, json?, run_id?, model?}` (`model` names an allowed model
  instead of the configured one): a hosted model with a token budget per run and per day. Names starting `gemini-`
  go to Google with `GEMINI_API_KEY`; the others go to Groq with `HOSTED_LLM_API_KEY`. 503 when the model's
  key or the model name is missing. A provider rate limit (429 with
  `retry-after`, or Google's `retryDelay` in the body) is waited out, at most 40 seconds and 6 tries per call; after that 502 with `retry_after`. A
  `json` request the provider refuses with 400 (an answer cut off by `max_tokens`, which the model's reasoning counts
  towards) is sent once more with 4096; the refused attempt is charged to the budgets in full.

Source register with the permission basis of each domain: `scd_tools/sources.json`. External keys come from the
Secret `api-keys` (`scripts/load_secrets.sh` reads them from `.env`); they are sent only to their own domain.

Data use: Google's terms for unpaid use (https://ai.google.dev/gemini-api/terms, read 2026-11-30) say it uses what
is sent to improve its products and that human reviewers may read it, and ask not to send sensitive or personal
information. Use made-up ideas and profiles with a free Gemini key.

The day's token count is kept in the file `BUDGET_FILE` names (the cluster puts it on the `tools-budget` volume), so a
restart does not reset it. A file that cannot be read counts as a spent day; a count that cannot be saved refuses the
call. Without the setting the count is in memory.

Limits: rate limits, cache and per-run budgets are in memory; the sanitiser matches known phrasings only.

Run from this directory: `python -m scd_tools.app`. Tests: `pytest services/tools tests/security`.
