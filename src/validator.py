from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
import pandas as pd

REQUIRED_COLUMNS = {
    "movement_id",
    "sku",
    "item_name",
    "category",
    "current_stock",
    "reorder_point",
    "unit_cost_usd",
    "historical_avg_cost_usd",
    "supplier_lead_time_days",
}


@dataclass
class InventoryException:
    sku: str
    item_name: str
    exception_type: str
    severity: str
    financial_exposure_usd: float
    requires_human_review: bool
    details: str


def audit_inventory_ledger(csv_path: str | Path) -> list[dict]:
    """Deterministically audits an ERP inventory export for operational and accounting anomalies."""
    df = pd.read_csv(csv_path)

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required ERP columns: {sorted(missing)}")

    exceptions: list[InventoryException] = []

    duplicates = df[df.duplicated(subset=["movement_id", "sku"], keep="first")]
    for _, row in duplicates.iterrows():
        exposure = round(abs(row["current_stock"]) * row["unit_cost_usd"], 2)
        exceptions.append(
            InventoryException(
                sku=row["sku"],
                item_name=row["item_name"],
                exception_type="DUPLICATE_LEDGER_ENTRY",
                severity="HIGH",
                financial_exposure_usd=exposure,
                requires_human_review=True,
                details=f"Duplicate movement_id '{row['movement_id']}' detected in ERP export.",
            )
        )

    clean_df = df.drop_duplicates(subset=["movement_id", "sku"], keep="first")

    for _, row in clean_df.iterrows():
        stock = float(row["current_stock"])
        reorder = float(row["reorder_point"])
        cost = float(row["unit_cost_usd"])
        avg_cost = float(row["historical_avg_cost_usd"])
        lead_time = int(row["supplier_lead_time_days"])

        if stock < 0:
            deficit = reorder - stock
            exposure = round(deficit * cost, 2)
            exceptions.append(
                InventoryException(
                    sku=row["sku"],
                    item_name=row["item_name"],
                    exception_type="NEGATIVE_STOCK_ANOMALY",
                    severity="CRITICAL",
                    financial_exposure_usd=exposure,
                    requires_human_review=True,
                    details=(
                        f"Negative stock ({stock:.0f} units). Reorder deficit is {deficit:.0f} units "
                        f"with a {lead_time}-day supplier lead time."
                    ),
                )
            )
        elif stock < reorder:
            deficit = reorder - stock
            exposure = round(deficit * cost, 2)
            severity = "HIGH" if lead_time >= 5 else "MEDIUM"
            exceptions.append(
                InventoryException(
                    sku=row["sku"],
                    item_name=row["item_name"],
                    exception_type="BELOW_REORDER_POINT",
                    severity=severity,
                    financial_exposure_usd=exposure,
                    requires_human_review=exposure > 500.0,
                    details=(
                        f"Stock ({stock:.0f}) is below reorder point ({reorder:.0f}). "
                        f"Recommended order: {deficit:.0f} units (lead time: {lead_time} days)."
                    ),
                )
            )

        if avg_cost > 0:
            variance_pct = ((cost - avg_cost) / avg_cost) * 100
            if variance_pct > 20.0:
                exposure = round(max(stock, 0) * (cost - avg_cost), 2)
                exceptions.append(
                    InventoryException(
                        sku=row["sku"],
                        item_name=row["item_name"],
                        exception_type="UNIT_COST_SPIKE",
                        severity="HIGH",
                        financial_exposure_usd=exposure,
                        requires_human_review=True,
                        details=(
                            f"Unit cost (${cost:.2f}) jumped {variance_pct:.1f}% above "
                            f"historical average (${avg_cost:.2f})."
                        ),
                    )
                )

    return [asdict(exc) for exc in exceptions]
