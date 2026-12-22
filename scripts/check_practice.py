"""Đối chiếu bộ tính toán với tập luyện tập của ban tổ chức. In đúng số khớp và số lệch.

    .venv\\Scripts\\python scripts\\check_practice.py
"""
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "backend"))
sys.stdout.reconfigure(encoding="utf-8")

from app.domain import eligibility as el  # noqa: E402
from app.services.dataset_reader import DatasetReader, find_dataset, read_csv  # noqa: E402


def main() -> int:
    base = find_dataset(ROOT)
    if base is None:
        print("KHÔNG CHẠY ĐƯỢC: không tìm thấy dataset")
        return 2
    ds = DatasetReader(base)
    cases, products = ds.cases(), {p["ma_san_pham"]: p for p in ds.products()}

    flows: dict[str, list] = {}
    for w in read_csv(ds.data / "weekly_cashflow_forecast.csv"):
        flows.setdefault(w["sme_id"], []).append((int(w["tuan"]), int(w["thu_ky_vong_vnd"]) - int(w["chi_ky_vong_vnd"])))
    ok = 0
    cash = ds.practice_cash()
    for r in cash:
        b, balances = int(cases[r["case_id"]]["tien_kha_dung_vnd"]), []
        for _, d in sorted(flows[r["case_id"]]):
            b += d
            balances.append(b)
        neg = next((str(i) for i, x in enumerate(balances, 1) if x < 0), "")
        got = (str(min(balances)), str(balances.index(min(balances)) + 1), neg)
        want = (r["so_du_thap_nhat_vnd"], r["tuan_so_du_thap_nhat"], r["tuan_am_dau_tien"])
        ok += got == want
        if got != want:
            print("LỆCH số dư", r["case_id"], got, want)
    print(f"Số dư: khớp {ok}/{len(cash)}")

    rows = ds.practice_eligibility()
    flag = reason = scope_ok = 0
    diff: Counter = Counter()
    for r in rows:
        e = el.evaluate(cases[r["case_id"]], products[r["ma_san_pham"]])
        got = "1" if e.status == el.PASS else "0"
        text = e.first.text if e.first else "Đạt điều kiện hồ sơ"
        flag += got == r["phu_hop"]
        reason += text == r["ly_do"]
        if got != r["phu_hop"] or text != r["ly_do"]:
            diff[(r["ma_san_pham"], got, text, r["phu_hop"], r["ly_do"])] += 1
    listed = {(r["case_id"], r["ma_san_pham"]) for r in rows}
    expected = {(c["case_id"], p) for c in cash for p, prod in products.items() if el.in_scope(cases[c["case_id"]], prod)}
    print(f"Đủ điều kiện: khớp {flag}/{len(rows)}; lý do đầu tiên khớp {reason}/{len(rows)}")
    print(f"Tập sản phẩm trong phạm vi trùng khớp: {listed == expected}")
    for k, n in diff.most_common():
        print("LỆCH", n, k)
    return 0 if ok == len(cash) and flag == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
