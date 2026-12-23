"""Kiểm toàn bộ 1.350 hồ sơ của dataset qua bộ tính: đối chiếu với luật tham chiếu và kiểm các bất biến nghiệp vụ.

    .venv\\Scripts\\python -B scripts\\audit_dataset.py            (in tóm tắt)
    .venv\\Scripts\\python -B scripts\\audit_dataset.py --chi-tiet (in từng hồ sơ lệch)

Chỉ đọc dataset. Không ghi gì vào thư mục dataset. Mã thoát 0 khi không vi phạm bất biến nào.
Dataset không công bố đáp án từng hồ sơ, nên phần "đối chiếu luật tham chiếu" là tự tính lại theo
`docs/recommendation-logic.md` bằng số tuần của dataset, độc lập với bộ tính của hệ thống.
"""
import sys
from collections import Counter, defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "backend"))
sys.stdout.reconfigure(encoding="utf-8")

from app.domain import eligibility as el  # noqa: E402
from app.domain.recommend import assess  # noqa: E402
from app.services.dataset_reader import DatasetReader, find_dataset, read_csv  # noqa: E402

MILLION = 1_000_000


def ceil_million(x: int) -> int:
    return -(-x // MILLION) * MILLION


def ref_position(case: dict, weeks: list[tuple[int, int, int, int]]) -> dict:
    """Luật tham chiếu: số dư theo tuần, mức an toàn, nhu cầu (recommendation-logic.md, mục Nhu cầu vốn)."""
    b, balances = int(case["tien_kha_dung_vnd"]), []
    for _, inflow, outflow, _ in weeks:
        b += inflow - outflow
        balances.append(b)
    opex = Decimal(case["chi_phi_van_hanh_thang_vnd"])
    buffer = max(int((opex * 14 / 30 / 1000).quantize(Decimal("1"), ROUND_HALF_UP)) * 1000, 30_000_000)  # làm tròn đến nghìn
    low = min(balances)
    return {"balances": balances, "min": low, "trough": balances.index(low) + 1, "buffer": buffer, "need": ceil_million(max(0, buffer - low)),
            "first_negative": next((i for i, x in enumerate(balances, 1) if x < 0), None)}


def main() -> int:
    detail = "--chi-tiet" in sys.argv
    base = find_dataset(ROOT)
    if base is None:
        print("KHÔNG CHẠY ĐƯỢC: không tìm thấy dataset")
        return 2
    ds = DatasetReader(base)
    cases, products = ds.cases(), ds.products()
    weekly: dict[str, list] = defaultdict(list)
    for w in read_csv(ds.data / "weekly_cashflow_forecast.csv"):
        weekly[w["sme_id"]].append((int(w["tuan"]), int(w["thu_ky_vong_vnd"]), int(w["chi_ky_vong_vnd"]), int(w["so_du_cuoi_vnd"])))

    stats: Counter = Counter()
    verdicts: Counter = Counter()
    by_scope: dict[str, Counter] = defaultdict(Counter)
    problems: dict[str, list[str]] = defaultdict(list)  # vi phạm bất biến: phải bằng 0
    notes: dict[str, list[str]] = defaultdict(list)  # khác luật tham chiếu: hệ thống chủ đích làm khác, cần đọc

    for sid, snap in ds.snapshots():
        case, wk = cases[sid], sorted(weekly[sid])
        stats["cases"] += 1
        # 1. Dữ liệu: số dư cuối tuần trong file khớp chuỗi thu - chi từ tiền khả dụng
        ref = ref_position(case, wk)
        if [w[3] for w in wk] != ref["balances"]:
            problems["Số dư cuối tuần trong file không khớp thu - chi"].append(sid)
        try:
            r = assess(snap, products)
        except Exception as e:  # noqa: BLE001 - kiểm toán phải chạy hết, ghi lại hồ sơ lỗi
            problems["Bộ tính lỗi khi chạy"].append(f"{sid}: {type(e).__name__}")
            continue
        code = r["verdict"]["code"]
        verdicts[code] += 1
        by_scope[case["pham_vi_tu_van"]][code] += 1
        pos = r["position"]
        if pos is None:
            problems["Thiếu vị thế tiền mặt"].append(sid)
            continue
        # 2. Vị thế tiền mặt so với luật tham chiếu
        for key, mine, theirs in (("số dư thấp nhất", pos["min_balance"], ref["min"]), ("tuần đáy", pos["trough_week"], ref["trough"]),
                                  ("mức an toàn", pos["buffer"], ref["buffer"]), ("nhu cầu vốn", pos["need"], ref["need"]),
                                  ("tuần âm đầu tiên", pos["first_negative_week"], ref["first_negative"])):
            if mine == theirs:
                stats["khớp " + key] += 1
            else:
                problems[f"Lệch {key} với luật tham chiếu"].append(f"{sid}: {mine} / {theirs}")
        # 3. Bất biến của kết luận
        if pos["need"] == 0 and code not in ("no_gap",):
            problems["Nhu cầu bằng 0 nhưng kết luận không phải Không cần vốn"].append(f"{sid}: {code}")
        if pos["need"] > 0 and code == "no_gap":
            problems["Có nhu cầu nhưng kết luận Không cần vốn"].append(sid)
        if case["no_qua_han"] == "1" and code in ("borrow", "borrow_with_conditions"):
            problems["Nợ quá hạn mà vẫn khuyên vay"].append(sid)
        status = {e["product_id"]: e["status"] for e in r["eligibility"]}
        for e in r["eligibility"]:
            if e["status"] == el.FAIL and not any(x["status"] == el.FAIL for x in e["reasons"]):
                problems["Sản phẩm bị loại mà không có lý do"].append(f"{sid} {e['product_id']}")
            if case["pham_vi_tu_van"] == "chi_vpbank" and e["provider"] != "VPBank":
                problems["Hồ sơ chỉ VPBank mà xét sản phẩm ngân hàng khác"].append(f"{sid} {e['product_id']}")
            if case["loai_hinh"] == "Hộ kinh doanh" and e["product_id"] != "P-EXIST" and e["status"] == el.PASS:
                prod = next(p for p in products if p["ma_san_pham"] == e["product_id"])
                if prod["doi_tuong"] == "doanh_nghiep":
                    problems["Hộ kinh doanh đạt sản phẩm chỉ dành cho doanh nghiệp"].append(f"{sid} {e['product_id']}")
        rec = r["recommendation"]
        if rec and rec["kind"] == "loan":
            o = r["options"][rec["index"]]
            stats["có phương án vay"] += 1
            if o["problems"]:
                problems["Phương án được chọn còn vấn đề"].append(sid)
            for leg in o["legs"]:
                if status.get(leg["product_id"]) != el.PASS:
                    problems["Phương án dùng sản phẩm chưa đạt điều kiện"].append(f"{sid} {leg['product_id']}")
                if leg["capacity"] is not None and leg["principal"] > leg["capacity"]:
                    problems["Số tiền vay vượt giá trị nguồn"].append(f"{sid} {leg['product_id']}")
                if leg["product_id"] == "P-VPB-REV" and case["loai_tsbd"] not in el.HARD | el.INVENTORY and leg["principal"] > 2_000_000_000:
                    problems["Vay tuần hoàn tín chấp vượt trần 2 tỷ"].append(sid)
            if o["covers"] and o["cost"] != min(x["cost"] for x in r["options"] if x["covers"] and not x["problems"]):
                problems["Có phương án đủ tiền rẻ hơn phương án được chọn"].append(sid)
            if Decimal(o["coverage"]) < Decimal("0.70") and code in ("borrow", "borrow_with_conditions"):
                problems["Khuyên vay khi chỉ phủ dưới 70% nhu cầu"].append(f"{sid}: {o['coverage']}")
        # 4. Ghi đè vì thiếu hụt cơ cấu (bước 4 của luật tham chiếu): hệ thống báo, RM xác nhận
        gm, opex_ratio = Decimal(case["loi_nhuan_gop_pct"]), Decimal(case["chi_phi_van_hanh_tren_doanh_thu"])
        if gm > 1:  # dataset ghi phần trăm hoặc tỷ lệ: đưa về cùng đơn vị
            gm /= 100
        structural = gm < opex_ratio - Decimal("0.005") and pos["need"] > int(case["chi_phi_van_hanh_thang_vnd"])
        if structural:
            stats["thiếu hụt cơ cấu theo luật tham chiếu"] += 1
            if code in ("borrow", "borrow_with_conditions"):
                notes["Luật tham chiếu ghi đè thành Không nên vay, hệ thống vẫn khuyên vay"].append(sid)

    n = stats["cases"]
    print(f"Đã chạy {n} hồ sơ")
    for key in ("số dư thấp nhất", "tuần đáy", "mức an toàn", "nhu cầu vốn", "tuần âm đầu tiên"):
        print(f"  Vị thế tiền mặt, {key}: khớp luật tham chiếu {stats['khớp ' + key]}/{n}")
    print(f"  Có phương án vay: {stats['có phương án vay']}; thiếu hụt cơ cấu theo luật tham chiếu: {stats['thiếu hụt cơ cấu theo luật tham chiếu']}")
    print("Kết luận:", ", ".join(f"{k} {v}" for k, v in verdicts.most_common()))
    for scope, c in by_scope.items():
        print(f"  {scope}:", ", ".join(f"{k} {v}" for k, v in c.most_common()))
    print(f"Vi phạm bất biến: {sum(len(v) for v in problems.values())}")
    for k, v in problems.items():
        print(f"  {k}: {len(v)}  vd: {', '.join(v[:5])}")
        if detail:
            print("    " + "\n    ".join(v))
    for k, v in notes.items():
        print(f"Khác luật tham chiếu (cần đọc): {k}: {len(v)}  vd: {', '.join(v[:8])}")
        if detail:
            print("    " + ", ".join(v))
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
