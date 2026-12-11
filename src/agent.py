import json
import os
from pathlib import Path
from validator import audit_inventory_ledger

SYSTEM_PROMPT = """You are a Forward Deployed Operations & Procurement Analyst.
You receive pre-verified inventory exceptions from an SMB ERP system.
Rules:
1. Do NOT recalculate numbers; rely strictly on the verified figures provided.
2. Prioritize actions that prevent manufacturing line stoppages (Raw Materials with longest lead times first).
3. Clearly separate items requiring Accounting/ERP correction (duplicates, negative stock) from immediate Purchase Orders.
4. Output a concise, executive Markdown action brief with:
   - Immediate Purchasing Priorities
   - Accounting & Governance Escalations (Human-in-the-Loop)
   - Key Operational Risk Summary"""


def generate_triage_brief(exceptions: list[dict]) -> str:
    """Uses Claude to synthesize verified exceptions into an executive action plan, with offline fallback."""
    if not exceptions:
        return "No inventory exceptions detected. All SKUs are within normal operating thresholds."

    api_key = os.getenv("ANTHROPIC_API_KEY")
    payload_text = json.dumps(exceptions, indent=2)

    if api_key:
        from anthropic import Anthropic

        client = Anthropic(api_key=api_key)
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=800,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": f"Analyze these verified ERP inventory exceptions and produce the executive action brief:\n\n{payload_text}",
                }
            ],
        )
        return response.content[0].text

    lines = [
        "# Executive Inventory Exception Brief (Offline Deterministic Preview)",
        "_Tip: Set ANTHROPIC_API_KEY to generate full natural-language synthesis via Claude._\n",
        f"**Total Verified Exceptions:** {len(exceptions)}\n",
        "## Prioritized Exceptions",
    ]
    for idx, exc in enumerate(exceptions, start=1):
        hitl = "YES (Supervisor Sign-off Required)" if exc["requires_human_review"] else "No"
        lines.append(
            f"{idx}. **[{exc['severity']}] {exc['sku']} — {exc['item_name']}** ({exc['exception_type']})\n"
            f"   - {exc['details']}\n"
            f"   - Estimated Exposure: **${exc['financial_exposure_usd']:.2f} USD** | Human Review: {hitl}"
        )
    return "\n".join(lines)


if __name__ == "__main__":
    sample_file = Path(__file__).resolve().parent.parent / "data" / "sample_inventory.csv"
    detected_exceptions = audit_inventory_ledger(sample_file)
    report = generate_triage_brief(detected_exceptions)
    print(report)
