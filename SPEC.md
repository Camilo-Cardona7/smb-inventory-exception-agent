# Solution Specification: Inventory Exception Triage Workflow

## 1. Problem Decomposition
* **Target Outcome:** Prevent production halts from raw material stockouts and catch ERP accounting/cost discrepancies before monthly closing.
* **Process:** Weekly ERP CSV export -> Deterministic Anomaly Detection -> Context-Enriched Exception Payload -> Executive Triage Report & Purchase Recommendations.
* **Key Decisions:**
  1. Which SKUs require immediate purchase orders based on supplier lead time?
  2. Which ledger entries represent data-entry errors requiring accounting review rather than purchasing?
* **Data Inputs:** ERP inventory movement ledger (`sku`, `item_name`, `category`, `current_stock`, `reorder_point`, `unit_cost_usd`, `historical_avg_cost_usd`, `supplier_lead_time_days`, `movement_id`).
* **Actors:** Operations Analyst (reviews report), Purchasing Lead (approves POs), Accounting/ERP Admin (fixes ledger errors).

## 2. Why Not a Pure-LLM Agent?
* **When NOT to use an LLM:** Calculating stock deficits (`reorder_point - current_stock`), detecting duplicate movement IDs, or computing percentage cost variances. Python/`pandas` handles these with 100% precision, zero token cost, and millisecond latency.
* **Where Claude Adds Value:** Synthesizing cross-SKU production impact (e.g., prioritizing a low-cost collar trim because it blocks 400 finished shirts), drafting clear supplier follow-up notes, and translating technical ledger errors into plain-language action items for non-technical managers.

## 3. Guardrails & Failure Modes
* **Input Schema Validation:** Missing required columns halt execution immediately with an explicit error message.
* **Human-in-the-Loop (HITL) Threshold:** Any discrepancy exceeding **$500 USD** in financial exposure or involving negative physical stock is flagged `requires_human_review: true` and cannot trigger automated PO drafting.
* **Offline/Fallback Resilience:** If the LLM API is unavailable or times out, the pipeline still outputs the deterministic exception table so operations never stall.
