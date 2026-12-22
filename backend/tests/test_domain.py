from datetime import date, timedelta
from decimal import Decimal

import pytest
from app.domain import eligibility as el
from app.domain import financing as fin
from app.domain.forecast import (CashItem, analyze, ceil_to, intraweek_warnings, round_half_up, run_balances, safety_buffer, week_of,
                                 weeks_from_items)
from app.domain.recommend import assess, simulate_delay

D0 = date(2026, 12, 3)
FACT_QUOTE = {"quotes": {"P-VPB-FACT": {"rate": "0.137", "fee": "0.004"}}}


# --- Dự báo ---
def test_week_boundaries():
    assert [week_of(D0, date(2026, 12, d)) for d in (2, 3, 9, 10)] == [0, 1, 1, 2]
    assert week_of(D0, date(2027, 2, 11)) == 11
    assert week_of(D0, D0 + timedelta(days=181)) == 26 and week_of(D0, D0 + timedelta(days=182)) == 27


def test_rounding_and_buffer():
    assert round_half_up(Decimal("0.5")) == 1 and round_half_up(Decimal("2.5")) == 3
    assert ceil_to(1, 1_000_000) == 1_000_000 and ceil_to(0, 1_000_000) == 0
    assert safety_buffer(0) == 30_000_000
    assert safety_buffer(1_879_381_000) == 877_044_000


def test_items_outside_horizon_are_ignored():
    items = [CashItem("a", D0 - timedelta(days=1), "in", 5), CashItem("b", D0 + timedelta(days=182), "in", 7), CashItem("c", D0, "out", 3)]
    w = weeks_from_items(D0, items)
    assert len(w) == 26 and sum(x.inflow for x in w) == 0 and w[0].outflow == 3


def test_episodes_and_recovery():
    p = analyze(10, [5, -1, -3, 2, -4], 1)
    assert [(e.start_week, e.end_week, e.trough_week, e.recovery_week) for e in p.episodes] == [(2, 3, 3, 4), (5, 5, 5, None)]
    assert not p.recovers and p.deficit == 4 and p.first_negative_week == 2
    zero = analyze(0, [0, 0], 0)
    assert zero.episodes == () and zero.deficit == 0 and zero.need == 0


def test_intraweek_negative_is_reported_even_when_week_closes_positive():
    items = [CashItem("chi", D0 + timedelta(days=1), "out", 100), CashItem("thu", D0 + timedelta(days=3), "in", 200)]
    assert run_balances(50, weeks_from_items(D0, items))[0] == 150
    w = intraweek_warnings(D0, 50, items)
    assert [(x["week"], x["balance"], x["item_ref"]) for x in w] == [(1, -50, "chi")]


def test_same_day_outflow_counts_first():
    items = [CashItem("thu", D0, "in", 100), CashItem("chi", D0, "out", 60)]
    assert intraweek_warnings(D0, 10, items)[0]["balance"] == -50


# --- Tập luyện tập của ban tổ chức ---
def test_practice_cash_all_rows(dataset):
    rows = dataset.practice_cash()
    snaps = dict(dataset.snapshots({r["case_id"] for r in rows}))
    bad = []
    for r in rows:
        s = snaps[r["case_id"]]
        b, out = int(s["profile"]["tien_kha_dung_vnd"]), []
        for w in s["weeks"]:
            b += w["inflow"] - w["outflow"]
            out.append(b)
        p = analyze(0, out, 0)
        if (str(p.min_balance), str(p.trough_week), str(p.first_negative_week or "")) != (r["so_du_thap_nhat_vnd"], r["tuan_so_du_thap_nhat"], r["tuan_am_dau_tien"]):
            bad.append(r["case_id"])
    assert len(rows) == 50 and bad == []


def test_practice_eligibility_all_rows(dataset, products):
    rows, prod = dataset.practice_eligibility(), {p["ma_san_pham"]: p for p in products}
    cases = dataset.cases({r["case_id"] for r in rows})
    bad = [r for r in rows if (el.evaluate(cases[r["case_id"]], prod[r["ma_san_pham"]]).status == el.PASS) != (r["phu_hop"] == "1")]
    assert len(rows) == 684 and bad == []


# --- Bốn hồ sơ kiểm soát trên dữ liệu thật của ban tổ chức ---
@pytest.mark.parametrize("sme,opening,low,trough,first,last,final,need", [
    ("SME0009", 679_344_000, -4_959_512_000, 4, 4, 20, 1_979_481_000, 5_306_000_000),
    ("SME1091", 1_722_765_000, -3_157_704_000, 4, 3, 10, 2_457_649_000, 4_035_000_000),
    ("SME0007", 231_134_000, -3_076_525_000, 26, 4, 26, -3_076_525_000, 3_349_000_000),
    ("SME1332", 59_487_000, -403_672_000, 2, 1, 3, 105_328_000, 434_000_000),
])
def test_control_positions(snapshots, products, sme, opening, low, trough, first, last, final, need):
    p = assess(snapshots[sme], products)["position"]
    assert (p["opening"], p["min_balance"], p["trough_week"], p["final_balance"], p["need"]) == (opening, low, trough, final, need)
    assert [(e["start_week"], e["end_week"]) for e in p["episodes"]] == [(first, last)]


def test_sme1091_loan_and_delays(snapshots, products):
    r = assess(snapshots["SME1091"], products, FACT_QUOTE)
    o = r["options"][0]
    leg = o["legs"][0]
    assert (leg["product_id"], leg["principal"], leg["draw"], leg["repay"], leg["days"]) == ("P-VPB-FACT", 4_035_000_000, "2026-12-17", "2027-02-11", 56)
    assert (leg["interest"], leg["fee"], o["total_due"]) == (84_812_384, 16_140_000, 4_135_952_384)
    assert o["receipt"]["ref"] == "AR-SME1091-0061" and o["receipt"]["amount"] == 5_519_000_000
    assert o["balances"][10] == 3_384_271_616 and o["min_balance"] == 877_296_000
    s = simulate_delay(r, 0, [7, 14, 30])
    d7, d14, d30 = s["scenarios"]
    assert d7["balances"][10] == d14["balances"][10] == -2_134_728_384
    assert (d30["min_balance"], d30["trough_week"]) == (-2_232_245_384, 13)
    assert s["first_breach"] == {"zero": {"days": 7, "week": 11}, "buffer": {"days": 7, "week": 11}}


def test_sme0007_is_do_not_borrow(snapshots, products):
    r = assess(snapshots["SME0007"], products)
    assert r["position"]["ebitda_12m"] == -2_772_152_000
    assert r["verdict"]["code"] == "do_not_borrow" and r["recommendation"] is None
    assert all(o["problems"] for o in r["options"])


def test_sme0009_home_bank_alternative(snapshots, products):
    r = assess(snapshots["SME0009"], products)
    top, alt = r["options"][r["recommendation"]["index"]], r["home_bank_alternative"]
    assert top["products"] == ["P-MB-WC"] and r["options"][alt["option"]]["products"] == ["P-VPB-REV"]
    assert alt["extra_cost"] == r["options"][alt["option"]]["cost"] - top["cost"] > 0
    # Báo giá ở lãi suất hòa vốn làm chi phí hai bên gần như bằng nhau.
    q = assess(snapshots["SME0009"], products, {"quotes": {"P-VPB-REV": {"rate": alt["break_even_rate"], "fee": "0.01"}}})
    rev = next(o for o in q["options"] if o["products"] == ["P-VPB-REV"])
    assert abs(rev["cost"] - top["cost"]) < 200_000


def test_sme1332_household_and_agreed_deferral(snapshots, products):
    r = assess(snapshots["SME1332"], products)
    o = r["options"][0]
    assert o["products"] == ["P-VPB-OD-HDDT"] and o["timing"] == "can_xac_nhan_gio"
    assert o["receipt"]["amount"] >= o["total_due"]
    assert any("AP-SME1332-0035" in c for c in r["recommendation"]["conditions"])
    a = assess(snapshots["SME1332"], products, {"agreed": ["AP-SME1332-0035"]})
    assert a["verdict"]["code"] == "non_credit" and a["non_credit"][a["recommendation"]["index"]]["ref"] == "AP-SME1332-0035"


def test_every_case_runs_and_recommendations_are_consistent(dataset, products):
    n = 0
    for sid, s in dataset.snapshots():
        r = assess(s, products)
        n += 1
        rec = r["recommendation"]
        if rec and rec["kind"] == "loan":
            o = r["options"][rec["index"]]
            assert not o["problems"] and o["receipt"], sid
            status = {e["product_id"]: e["status"] for e in r["eligibility"]}
            for leg in o["legs"]:
                assert status[leg["product_id"]] == el.PASS, sid
                assert leg["draw"] < leg["repay"] and (leg["capacity"] is None or leg["principal"] <= leg["capacity"]), sid
            if o["covers"]:
                assert o["cost"] == min(x["cost"] for x in r["options"] if x["covers"] and not x["problems"]), sid
        if s["profile"]["no_qua_han"] == "1":
            assert r["verdict"]["code"] in ("do_not_borrow", "no_gap", "buffer_only", "non_credit"), sid
    assert n == 1350


# --- Khoản vay ---
def test_upfront_fee_principal():
    p = fin.principal_for(4_035_000_000, Decimal("0.004"), True)
    assert p == 4_051_204_820
    assert p - Decimal(p) * Decimal("0.004") >= 4_035_000_000 > (p - 1) - Decimal(p - 1) * Decimal("0.004")
    assert fin.principal_for(100, Decimal("0.004"), False) == 100
    with pytest.raises(ValueError):
        fin.principal_for(1, Decimal(1), True)


def test_delay_past_horizon_is_uncollected():
    r = fin.delay_test([100] * 26, D0, D0 + timedelta(days=175), 60, 30, 10)
    assert r.uncollected == 60 and r.new_week is None and r.balances[25] == 40 and r.balances[24] == 100
    same = fin.delay_test([100] * 26, D0, D0, 60, 0, 10)
    assert same.balances == tuple([100] * 26)
    with pytest.raises(ValueError):
        fin.delay_test([1], D0, D0, 1, -1, 0)


# --- Điều kiện sản phẩm: dữ liệu thiếu hoặc lạ ---
def _pair(snapshots, products, sme, pid, **change):
    return {**snapshots[sme]["profile"], **change}, next(p for p in products if p["ma_san_pham"] == pid)


@pytest.mark.parametrize("change,status", [
    ({}, el.PASS), ({"nhom_no_cic": ""}, el.VERIFY), ({"nhom_no_cic": "9"}, el.VERIFY), ({"no_qua_han": ""}, el.VERIFY), ({"no_qua_han": "1"}, el.FAIL),
    ({"loai_hinh": "Hợp tác xã"}, el.VERIFY), ({"pham_vi_tu_van": "la"}, el.VERIFY), ({"cong_no_xac_nhan_vnd": ""}, el.VERIFY),
    ({"cong_no_xac_nhan_vnd": "0"}, el.FAIL), ({"doanh_thu_12_thang_vnd": "7999999999"}, el.FAIL), ({"doanh_thu_12_thang_vnd": "8000000000"}, el.PASS),
    ({"so_thang_hoat_dong": "23"}, el.FAIL), ({"nhom_no_cic": "2"}, el.PASS), ({"nhom_no_cic": "3"}, el.FAIL),
])
def test_factoring_boundaries(snapshots, products, change, status):
    assert el.evaluate(*_pair(snapshots, products, "SME1091", "P-VPB-FACT", **change)).status == status


def test_unknown_collateral_and_industry_need_verification(snapshots, products):
    assert el.evaluate(*_pair(snapshots, products, "SME0009", "P-MB-WC", loai_tsbd="tau_bien")).status == el.VERIFY
    assert el.evaluate(*_pair(snapshots, products, "SME1332", "P-VPB-HKD", ma_nganh="du_lich")).status == el.VERIFY


def test_inventory_does_not_replace_hard_collateral(snapshots, products):
    e = el.evaluate(*_pair(snapshots, products, "SME0009", "P-VCB-OD"))
    assert e.status == el.FAIL and {r.condition for r in e.reasons} >= {8}


def test_all_reasons_are_listed_in_order(snapshots, products):
    e = el.evaluate(*_pair(snapshots, products, "SME1332", "P-VPB-FACT", no_qua_han="1"))
    order = [r.condition for r in e.reasons]
    assert order == sorted(order) and {1, 2, 3, 4, 9} <= set(order)


def test_missing_core_data_gives_insufficient(snapshots, products):
    s = {**snapshots["SME1091"], "profile": {**snapshots["SME1091"]["profile"], "chi_phi_van_hanh_thang_vnd": ""}}
    r = assess(s, products)
    assert r["verdict"]["code"] == "insufficient_data" and "Chi phí vận hành tháng" in r["missing"]


def test_every_evidence_reference_exists(snapshots, products):
    for s in snapshots.values():
        r = assess(s, products)
        keys = list(r["position"]["evidence"].values()) + [k for c in r["causes"] for k in c["evidence"]] + [w["evidence"] for w in r["weeks"]]
        keys += [k for o in r["options"] for k in o["evidence"].values()] + [k for n in r["non_credit"] for k in n["evidence"].values()]
        assert set(keys) <= set(r["evidence"])
