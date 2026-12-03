"""Family con real_estate (L1 BĐS v1.0, thư viện v2.7.2): chạy trên dữ liệu HPG công khai (không phải
DN BĐS, chỉ để kiểm cơ chế) và kiểm các thành phần riêng; L1 phi tài chính không đổi (test_l1_frozen)."""

import math
from pathlib import Path

import pytest

from quick_model import service as S
from quick_model.engine.registry import get_template
from quick_model.families.real_estate.revenue import growth
from quick_model.periods import period_days

HPG = Path(__file__).resolve().parents[1] / "examples" / "data" / "hpg"
NLG = HPG.parent / "nlg"  # BCTC công khai của một DN phát triển dự án


def test_template_inherits_nonfinancial_and_overrides_revenue_margin():
    t, p = get_template("real_estate"), get_template("nonfinancial")
    assert t.family == "real_estate" and t.lineage == ("real_estate", "nonfinancial")
    assert t.default_specs["revenue_yoy_growth"]["stat"] == "signal_growth"
    assert t.default_specs["gross_margin"]["stat"] == "wavg_decay"
    assert t.default_specs["financial_income_run_rate"] == p.default_specs["financial_income_run_rate"]
    assert t.quarterly_engine["revenue_components"]["builder"] == "ttm_signal"
    assert "revenue_yoy_growth" not in t.quarterly_engine["anchor"]["assumptions"]


def test_growth_clips_signals_and_treats_missing_as_zero():
    sig = {"a": {"coef": 0.5, "clip": [-1, 1]}, "b": {"coef": -0.2, "clip": [-1, 1]}}
    g, parts = growth(0.1, sig, {"a": 5.0, "b": None}, [-2, 2])
    assert g == pytest.approx(0.1 + 0.5 * 1.0)
    assert parts["b"]["used"] == 0.0 and parts["b"]["value"] is None
    assert growth(0.0, sig, {"a": 1.0}, [-0.1, 0.1])[0] == pytest.approx(0.1)


def test_real_estate_runs_on_nonfinancial_data_and_flags_non_developer():
    r = S.forecast("HPG", "real_estate", folder=HPG, years=3)
    assert r.status["usable"] and r.status["balanced"]
    assert list(r.issues[r.issues.code == "RE-CLS-01"].severity) == ["info"]  # nhóm BĐS chỉ công bố
    a = r.assumptions.set_index("assumption_id")
    y = [c for c in a.columns if str(c)[:4].isdigit()]
    g = a.loc["revenue_yoy_growth", y].astype(float)
    assert all(math.isfinite(x) for x in g)
    # doanh thu quý dự phóng chia đều theo ngày trong cùng khối 4 quý (không mùa vụ)
    q = r.quarterly.set_index("line_id")
    f = [c for c in q.columns if c.endswith(" F")][:4]
    per_day = [q.loc["net_revenue", c] / period_days(c[:-2]) for c in f]
    assert len(f) == 4 and max(per_day) / min(per_day) == pytest.approx(1.0, rel=1e-6)



def test_multiplier_ratio_and_log_forms():
    from quick_model.families.real_estate.revenue import later_model, multiplier
    sig = {"re_revenue_vs_mean3": {"coef": -0.5, "clip": [-1, 1]}, "re_rev_last": {"coef": 0.2, "clip": [-1, 2]}}
    ratio = {"form": "ratio", "const": 1.1, "signals": sig, "clip_growth": [0.1, 5]}
    x, _ = multiplier(ratio, {"re_revenue_vs_mean3": 0.2, "re_rev_last": None})  # thiếu yếu tố = trung tính (0)
    assert x == pytest.approx(1.1 - 0.1)
    assert multiplier({**ratio, "form": "log"}, {})[0] == pytest.approx(math.exp(1.1))
    assert set(later_model(ratio)["signals"]) == {"re_revenue_vs_mean3"}  # không khai báo later: chỉ hồi về trung bình
    assert later_model({**ratio, "later": {"form": "log"}}) == {"form": "log"}


def test_blend_is_weighted_average_of_components():
    from quick_model.families.real_estate.revenue import multiplier, signal_names
    sig = {"re_adv_change": {"coef": 0.5, "clip": [-1, 1]}}
    log = {"form": "log", "const": 0.0, "signals": sig, "clip_growth": [-1, 1]}
    lvl = {"form": "ratio", "const": 1.2, "signals": {"re_inventory_growth": {"coef": 0.1, "clip": [-1, 1]}},
           "clip_growth": [0.1, 5]}
    b = {"form": "blend", "weights": [0.5, 0.5], "components": [log, lvl]}
    x, parts = multiplier(b, {"re_adv_change": 0.2, "re_inventory_growth": 1.0})
    assert x == pytest.approx(0.5 * math.exp(0.1) + 0.5 * 1.3)
    assert len(parts["components"]) == 2
    assert signal_names(b) == ["re_adv_change", "re_inventory_growth"]


def test_stale_quarter_interest_rate_limited_in_both_families():  # v2.7.2: phi tài chính và BĐS
    for tid in ("real_estate", "nonfinancial"):
        assert get_template(tid).quarterly_engine["quarter_stats"]["interest_rate"]["max_age_quarters"] == 4


def test_real_estate_sample_developer_runs_and_is_publishable():
    r = S.forecast("NLG", "real_estate", folder=NLG, years=3)
    assert r.status["usable"] and r.status["publishable"] and r.meta["model_version"] == S.MODEL_VERSION
    assert "phát triển dự án" in r.issues[r.issues.code == "RE-CLS-01"].message.iloc[0]
    assert S.data_contract("real_estate") == S.data_contract("nonfinancial")  # cùng bảng, cột GBQ


def test_ticker_family_routes_listed_tickers_to_nonfinancial(monkeypatch):  # v2.7.3 (L1 BĐS v1.1)
    tf = get_template("real_estate").ticker_family
    assert tf == {"VIC": "nonfinancial"}  # L1 BĐS v1.3: VHM về L1 BĐS; L1 trực tiếp của VIC (holding=False) là phi tài chính
    monkeypatch.setitem(tf, "NLG", "nonfinancial")  # kiểm cách định tuyến trên BCTC mẫu sẵn có
    routed = S.forecast("nlg", "real_estate", folder=NLG, years=2)
    plain = S.forecast("NLG", "nonfinancial", folder=NLG, years=2)
    assert routed.meta["family"] == "nonfinancial" and routed.meta["requested_family"] == "real_estate"
    assert "FAM-ROUTE-01" in set(routed.issues.code) and "RE-CLS-01" not in set(routed.issues.code)
    assert routed.annual.equals(plain.annual)
    monkeypatch.delitem(tf, "NLG")
    assert S.forecast("NLG", "real_estate", folder=NLG, years=2).meta["family"] == "real_estate"
