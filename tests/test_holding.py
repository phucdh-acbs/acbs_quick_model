"""Holding v1.0 (docs/thiet_ke_cong_ty_me.md): công ty mẹ = Σ công ty con + phần còn lại.

Công ty mẹ GIẢ LẬP "PAR" = 2 × BCTC mẫu HPG (mọi mã số liệu nhân 2, cùng kỳ): phần còn lại = đúng một HPG. Không phải
BCTC thật của doanh nghiệp nào. Công ty con "ZZZ" không có dữ liệu (phải bị loại, nằm trong phần còn lại).
"""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quick_model import holding as H
from quick_model import service as S

HPG = Path(__file__).resolve().parents[1] / "examples" / "data" / "hpg"
META = {"INCOME_STATEMENT_ID", "BALANCE_SHEET_ID", "CASH_FLOW_ID", "NoteCompanyId", "YEAR_REPORT", "LENGTH_REPORT",
        "LENGTH_SERIES", "IS_AUDIT", "STATUS", "YearReport", "LengthReport", "LengthSeries", "IsAudit", "Status",
        "ISA23", "ISA24"}  # ISA23/24: EPS, không cộng


def _cfg(subs):
    return {"PAR": {"family": "nonfinancial", "residual": {"window_quarters": 8},
                    "subsidiaries": [{"ticker": t, "family": "nonfinancial", "share": s, "as_of": "test",
                                      "source": "giả lập"} for t, s in subs]}}


@pytest.fixture
def folder(tmp_path):
    for f in HPG.glob("hpg_*.csv"):
        df = pd.read_csv(f)
        (tmp_path / f.name).write_text(df.to_csv(index=False), encoding="utf-8")
        for c in df.columns:
            if c in ("TICKER", "Ticker", "ORGAN_CODE", "OrganCode"):
                df[c] = "PAR"
            elif c not in META and pd.api.types.is_numeric_dtype(df[c]):
                df[c] = df[c] * 2
        df.to_csv(tmp_path / f.name.replace("hpg_", "par_"), index=False)
    return tmp_path


@pytest.fixture
def run(folder, monkeypatch):
    def go(subs, **kw):
        monkeypatch.setattr(H, "_config", lambda: _cfg(subs))
        return S.forecast("PAR", "nonfinancial", folder=folder, years=3, **kw)
    return go


def _fcols(df):
    return [c for c in df.columns if c.endswith(" F")]


def test_holding_sums_subsidiary_and_residual(run, folder):
    o = run([("HPG", 0.6), ("ZZZ", 0.5)])
    assert isinstance(o, H.HoldingOutput) and o.meta["method"] == "holding" and o.meta["statements"] == ["IS"]
    assert [s["ticker"] for s in o.meta["holding"]["subsidiaries"]] == ["HPG"]
    assert [e["ticker"] for e in o.meta["holding"]["excluded"]] == ["ZZZ"]
    assert "HOLD-EXCL-01" in set(o.issues.code) and "holding_is_only" in o.status["flags"]
    assert o.status["usable"] and not o.status["publishable"]
    sub = o.components["HPG"]
    # phần còn lại thực tế = công ty mẹ − con = đúng một HPG (dòng toàn bộ); dòng mẹ: 2P − 0,6P = 1,4P
    qa = [c for c in sub.quarterly.columns if c.endswith(" A")]
    sq = sub.quarterly.set_index("line_id")
    np.testing.assert_allclose(o.residual.loc["net_revenue", qa].astype(float), sq.loc["net_revenue", qa].astype(float))
    np.testing.assert_allclose(o.residual.loc["npat_parent", qa].astype(float), 1.4 * sq.loc["npat_parent", qa].astype(float))
    # dự phóng = con + bình quân 8 quý của phần còn lại; LNST = mẹ + KKS
    q = o.quarterly.set_index("line_id")
    r8 = sq.loc["net_revenue", qa].astype(float).mean()
    for c in _fcols(o.quarterly):
        assert q.loc["net_revenue", c] == pytest.approx(sq.loc["net_revenue", c] + r8)
    for df in (o.quarterly, o.annual):
        d = df.set_index("line_id")
        for c in _fcols(df):
            assert d.loc["npat_parent", c] + d.loc["npat_minority", c] == pytest.approx(d.loc["npat", c])
    # năm có quý = tổng 4 quý (thực tế công ty mẹ + dự phóng); giải thích = tổng đóng góp
    a = o.annual.set_index("line_id")
    for y in {c[:4] for c in _fcols(o.quarterly)}:
        cols = [f"{y}Q{i} {k}" for i in range(1, 5) for k in "AF" if f"{y}Q{i} {k}" in q.columns]
        if len(cols) == 4:
            assert a.loc["pbt", f"{y} F"] == pytest.approx(q.loc["pbt", cols].sum())
        ex = o.explain("npat_parent", y)
        assert ex["value"] == pytest.approx(a.loc["npat_parent", f"{y} F"])
        assert sum(b["amount"] for b in ex["bridge"]) == pytest.approx(ex["value"])
    last = o.meta["forecast_years"][-1]
    ex = o.explain("net_revenue", last)
    assert {b["kind"] for b in ex["bridge"]} == {"subsidiary", "residual"}
    assert ex["value"] == pytest.approx(sub.annual.set_index("line_id").loc["net_revenue", f"{last} F"] + 4 * r8)
    assert o.to_dict()["components"]["HPG"]["meta"]["ticker"] == "HPG"


def test_share_moves_profit_between_parent_and_minority_only(run):
    a, b = run([("HPG", 0.6)]), run([("HPG", 0.9)])
    qa, qb = a.annual.set_index("line_id"), b.annual.set_index("line_id")
    for c in _fcols(a.annual):
        assert qa.loc["npat", c] == pytest.approx(qb.loc["npat", c])
        assert qa.loc["net_revenue", c] == pytest.approx(qb.loc["net_revenue", c])


def test_no_eligible_subsidiary_runs_direct_l1(run, folder):
    o = run([("ZZZ", 0.5)])
    assert isinstance(o, S.ForecastOutput) and o.meta["holding"]["applied"] is False
    assert {"HOLD-EXCL-01", "HOLD-NONE-01"} <= set(o.issues.code)
    plain = S.forecast("PAR", "nonfinancial", folder=folder, years=3, holding=False)
    assert o.annual.equals(plain.annual) and "holding" not in plain.meta


def test_holding_rejects_overrides(run):
    with pytest.raises(S.ServiceError):
        run([("HPG", 0.6)], overrides={"gross_margin": 0.2})


def test_holdings_config_is_valid():
    assert "VIC" in H.holding_tickers()
    spec = H.holding_spec("VIC")
    assert {s.ticker for s in spec.subsidiaries} == {"VHM", "VPL", "VEF", "VNB"}
    assert all(s.family in S.FAMILIES and 0 < s.share <= 1 and s.source for s in spec.subsidiaries)
    assert spec.window_quarters == 8
