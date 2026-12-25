"""
Test de non-régression pour le bug `KeyError: ['order_date']`
(voir README.md, section "Bugs corrigés").

Avant le fix, `_load_orders_fallback()` chargeait le Parquet local et
créait `full_date`, mais jamais `order_date`. Dès que BigQuery était
indisponible (identifiants absents, réseau coupé, quota dépassé...), tous
les endpoints qui font `.dropna(subset=["order_date"])`
(`/api/dashboard/revenue-trend`, `/api/dashboard/delay-trend`,
`/api/forecast/historical`) répondaient 500.

Exécution :
    cd backend && pytest tests/test_data_service.py -v
"""
import sys
from pathlib import Path

import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from services import data_service  # noqa: E402


def _fake_orders_dataframe() -> pd.DataFrame:
    return pd.DataFrame({
        "order_date_dateorders": pd.to_datetime(["2024-01-01", "2024-01-08"]),
        "sales": [100.0, 200.0],
        "order_profit_per_order": [10.0, 20.0],
        "order_item_quantity": [1, 2],
        "late_delivery_risk": [0, 1],
        "days_for_shipment_scheduled": [3, 4],
    })


def test_fallback_creates_order_date_column(monkeypatch):
    monkeypatch.setattr(pd, "read_parquet", lambda path: _fake_orders_dataframe())

    df = data_service._load_orders_fallback()

    assert "order_date" in df.columns
    assert df["order_date"].notna().all()


def test_get_orders_falls_back_and_keeps_order_date(monkeypatch):
    def _boom(*_args, **_kwargs):
        raise RuntimeError("BigQuery indisponible dans ce test")

    monkeypatch.setattr(data_service, "_load_from_bigquery", _boom)
    monkeypatch.setattr(pd, "read_parquet", lambda path: _fake_orders_dataframe())
    data_service.get_orders.cache_clear()

    try:
        df = data_service.get_orders()

        assert "order_date" in df.columns
        # Ne doit plus lever de KeyError une fois branché sur les
        # fonctions métier qui filtrent sur cette colonne :
        df.dropna(subset=["order_date"])
    finally:
        data_service.get_orders.cache_clear()


def test_ensure_order_date_is_idempotent():
    df = pd.DataFrame({"full_date": pd.to_datetime(["2024-01-01"])})
    out = data_service._ensure_order_date(df)
    assert "order_date" in out.columns

    # Un DataFrame qui a déjà `order_date` ne doit pas être modifié.
    out2 = data_service._ensure_order_date(out)
    pd.testing.assert_series_equal(out["order_date"], out2["order_date"])
