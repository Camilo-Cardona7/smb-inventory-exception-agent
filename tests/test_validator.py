from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from validator import audit_inventory_ledger


def test_audit_detects_all_sample_anomalies():
    sample_path = Path(__file__).resolve().parent.parent / "data" / "sample_inventory.csv"
    results = audit_inventory_ledger(sample_path)
    exception_types = {r["exception_type"] for r in results}

    assert "DUPLICATE_LEDGER_ENTRY" in exception_types
    assert "NEGATIVE_STOCK_ANOMALY" in exception_types
    assert "BELOW_REORDER_POINT" in exception_types
    assert "UNIT_COST_SPIKE" in exception_types


def test_negative_stock_enforces_human_review():
    sample_path = Path(__file__).resolve().parent.parent / "data" / "sample_inventory.csv"
    results = audit_inventory_ledger(sample_path)
    neg_items = [r for r in results if r["exception_type"] == "NEGATIVE_STOCK_ANOMALY"]

    assert len(neg_items) == 1
    assert neg_items[0]["sku"] == "TRM-COL-12"
    assert neg_items[0]["requires_human_review"] is True


def test_missing_columns_raises_value_error(tmp_path):
    bad_csv = tmp_path / "invalid.csv"
    bad_csv.write_text("sku,current_stock\nABC-1,10\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Missing required ERP columns"):
        audit_inventory_ledger(bad_csv)
