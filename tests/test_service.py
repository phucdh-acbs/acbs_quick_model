"""Lớp thư viện (quick_model.service) và REST API (quick_model_api) trên dữ liệu mẫu HPG, TCB (BCTC công khai)."""
import json
from pathlib import Path

import pandas as pd
import pytest

from quick_model import service as S

DATA = Path(__file__).resolve().parents[1] / "examples" / "data"
HPG, TCB = DATA / "hpg", DATA / "tcb"
NF_TABLES = {"INCOME_STATEMENT": "is", "BALANCE_SHEET": "bs", "CASH_FLOW": "cf", "STX_FSC_NOTECOMPANY": "note"}


def _frames(folder: Path, suffixes: dict) -> dict:
    return {t: pd.read_csv(folder / f"{folder.name}_{s}.csv") for t, s in suffixes.items()}


def test_folder_and_frames_give_same_forecast():
    a = S.forecast("HPG", "nonfinancial", folder=HPG, years=3)
    b = S.forecast("HPG", "nonfinancial", frames=_frames(HPG, NF_TABLES), years=3)
    assert a.status["ok"] and len(a.meta["forecast_years"]) == 3
    pd.testing.assert_frame_equal(a.annual, b.annual)
    npat = next(r for r in a.to_dict()["annual"]["rows"] if r["line_id"] == "npat_parent")
    assert npat["values"][f"{a.meta['forecast_years'][0]} F"] is not None
    json.dumps(a.to_dict())  # JSON được (NaN -> null)


def test_override_changes_forecast():
    base = S.forecast("HPG", "nonfinancial", folder=HPG, years=2)
    y0 = base.meta["forecast_years"][0]
    o = S.forecast("HPG", "nonfinancial", folder=HPG, years=2, overrides={"gross_margin": {y0: 0.30}})
    assert o.assumptions.set_index("assumption_id").loc["gross_margin", "source"] == "analyst"
    gp = lambda r: r.annual.set_index("line_id").loc["gross_profit", f"{y0} F"]  # noqa: E731
    assert gp(o) > gp(base)


def test_bank_and_explain():
    r = S.forecast("TCB", "bank", folder=TCB, years=2)
    assert r.status["ok"]
    assert r.explain("npat_parent", r.meta["forecast_years"][0])["headline"]


def test_usable_and_flags_do_not_depend_on_publishable():
    """v2.6.8: status.usable = có kết quả dùng được (không lỗi chặn), kể cả khi thiếu vốn; flags nêu các lưu ý."""
    from quick_model.engine.validation import Issue
    r = S.forecast("HPG", "nonfinancial", folder=HPG, years=2)
    assert r.status["usable"] is True and r.status["usable"] == r.status["ok"]
    assert isinstance(r.status["flags"], list) and "publishable" in r.status
    assert not any(str(x).startswith("unclassified_") for x in r.annual["line_id"])  # dòng chưa phân loại ẩn khi bằng 0
    json.dumps(r.to_dict()["status"])
    neg = [Issue("warning", "negative_npat", None, "npat", "2026", "LNST âm")]
    assert S._flags({"feasible": False, "balanced": True}, neg) == ["funding_gap", "negative_earnings"]
    assert S._flags({"feasible": True, "balanced": False}, []) == ["not_balanced"]
    assert S._flags({"feasible": True, "balanced": True}, []) == []


def test_input_errors():
    with pytest.raises(S.ServiceError):
        S.forecast("HPG", "insurance", folder=HPG)
    with pytest.raises(S.ServiceError):
        S.forecast("HPG", "nonfinancial", folder=HPG, overrides={"khong_ton_tai": 1})
    with pytest.raises(S.ServiceError):
        S.forecast("XYZ", "nonfinancial", folder=HPG)  # không có dữ liệu của mã


def test_api():
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    from quick_model_api.app import app
    c = TestClient(app)
    assert c.get("/health").json()["status"] == "ok"
    assert c.get("/v1/families/bank/data-contract").json()["tables"]["INCOME_STATEMENT"]["required"]
    stm = {t: json.loads(df.to_json(orient="records"))
           for t, df in _frames(TCB, {"INCOME_STATEMENT": "is", "BALANCE_SHEET": "bs"}).items()}
    r = c.post("/v1/forecast", json={"ticker": "TCB", "family": "bank", "years": 2, "statements": stm})
    assert r.status_code == 200, r.text
    assert r.json()["status"]["ok"]
    e = c.post("/v1/explain", json={"ticker": "TCB", "family": "bank", "years": 2, "statements": stm,
                                    "line": "toi", "period": r.json()["meta"]["forecast_years"][0]})
    assert e.status_code == 200, e.text
    assert c.post("/v1/forecast", json={"ticker": "TCB", "family": "bank", "statements": {}}).status_code == 422


def test_small_funding_gap_is_info_only_and_material_gap_is_warning():
    """v2.7.0 (phi tài chính): thiếu vốn dưới 10% tổng tài sản chỉ ghi nhận (info), trên ngưỡng mới là cảnh báo."""
    from quick_model.families.nonfinancial.engine import NEGATIVE_CHECK, FUNDING_GAP_MATERIAL, NonFinancialEngine
    assert FUNDING_GAP_MATERIAL == 0.10

    def col(gap):
        c = {l: 1.0 for l in NEGATIVE_CHECK}
        c.update(balance_residual=0.0, cash_close=5.0, cash=5.0, funding_gap=gap, gross_profit=1.0, npat=1.0, equity_parent=1.0,
                 cfo=1.0, cfi=-0.5, total_assets=1000.0, depreciation=1.0, capex=-1.0)
        return c
    out = NonFinancialEngine.output_checks(pd.DataFrame({"2026": col(50.0), "2027": col(150.0)}), ["2026", "2027"], 1.0)
    by = {i.period: (i.code, i.severity) for i in out if i.code.startswith("funding_gap")}
    assert by == {"2026": ("funding_gap_minor", "info"), "2027": ("funding_gap", "warning")}
    assert S._flags({"feasible": False, "funding_gap_material": False}, []) == ["funding_gap_minor"]
    assert S._flags({"feasible": False, "funding_gap_material": True}, []) == ["funding_gap"]
    assert S._flags({"feasible": False}, []) == ["funding_gap"]  # ngân hàng: chưa phân mức, giữ như cũ
