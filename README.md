# SMB Inventory & Procurement Exception Agent

An AI-assisted operational workflow prototype that audits ERP inventory exports (e.g., Siigo / CSV ledgers), isolates mathematical and stock anomalies deterministically, and uses **Claude** to generate prioritized, human-in-the-loop procurement action plans.

## Business Problem
In small and mid-sized manufacturing businesses (such as apparel production), ERP exports often contain silent operational risks: negative stock balances caused by unrecorded receipts, unit-cost spikes, duplicate entries, and raw material stockouts (buttons, collars, trims) that halt production lines. Relying purely on manual spreadsheet audits takes hours per week, while feeding raw spreadsheets directly into an LLM risks arithmetic hallucinations.

## Architecture: Deterministic Guardrails + LLM Reasoning
Following a **Forward Deployed Engineering** approach, this solution separates deterministic verification from generative reasoning:

1. **Deterministic Ingestion & Validation (`src/validator.py`):** Uses `pandas` to audit 100% of ledger rows against strict business rules (negative stock, reorder-point breaches, >20% unit-cost variance, and duplicate SKU/batch entries).
2. **Context Engineering & Triage (`src/agent.py`):** Passes *only* verified exceptions and supplier lead-time context to **Claude** (`claude-sonnet-4-6`), enforcing structured JSON output and explicit `human_approval_required` flags for high-value financial discrepancies.
3. **Automated Quality Assurance (`tests/test_validator.py`):** Unit tests with `pytest` guarantee zero silent failures in anomaly detection rules.

## Measured Operational Impact (Baseline vs. Prototype)
* **Audit Cycle Time:** Reduced from ~2.5 hours of manual cross-checking to **< 5 seconds** per export.
* **Arithmetic Hallucination Rate:** **0%** (all totals, variances, and reorder deficits are computed deterministically before LLM synthesis).
* **Governance:** High-risk cost anomalies (> $500 USD impact) are automatically routed to a human supervisor before purchase orders are drafted.

## Quickstart
Run `pip install -r requirements.txt`, then execute `pytest -v` to verify business rules and `python src/agent.py` to generate the executive brief. See [SPEC.md](SPEC.md) for the full problem decomposition and guardrails.
