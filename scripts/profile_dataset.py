"""Kiểm chất lượng dữ liệu của gói dữ liệu ban tổ chức: khóa trùng, khóa ngoại, cộng trừ khớp, giá trị thiếu, ngoại lai.

    .venv\\Scripts\\python -B scripts\\profile_dataset.py

Chỉ đọc. Không ghi gì vào thư mục dataset (SQLite mở bằng mode=ro&immutable=1).
Mã thoát 0 khi không có lỗi toàn vẹn (khóa trùng, khóa ngoại mồ côi, số dư không khớp).
Các mục "ghi nhận" (ô trống, ngoại lai) là đặc điểm của dữ liệu, không phải lỗi; in ra để người dùng hệ thống biết.
"""
import json
import sqlite3
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "backend"))
sys.stdout.reconfigure(encoding="utf-8")

from app.services.dataset_reader import find_dataset, read_csv  # noqa: E402

base = find_dataset(ROOT)
if base is None:
    sys.exit("Không tìm thấy dataset")
D = base / "data"
T = {p.stem: list(read_csv(p)) for p in sorted(D.glob("*.csv"))}
errors, notes = [], []


def err(msg):
    errors.append(msg)


def i(v):
    return int(v) if v not in ("", None) else None


# 1. Số dòng khớp manifest và khớp SQLite
manifest = json.loads((D / "manifest.json").read_text(encoding="utf-8"))
con = sqlite3.connect(f"file:{(D / 'working_capital.sqlite').as_posix()}?mode=ro&immutable=1", uri=True)
for name, n in manifest["so_dong"].items():
    if len(T[name]) != n:
        err(f"{name}: CSV {len(T[name])} dòng, manifest ghi {n}")
    try:
        m = con.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
        if m != n:
            err(f"{name}: SQLite {m} dòng, manifest ghi {n}")
    except sqlite3.Error as e:
        notes.append(f"{name}: không đọc được bảng SQLite ({e})")
con.close()

# 2. Khóa chính không trùng
PK = {"sme_profiles": ("sme_id",), "working_capital_cases": ("sme_id",), "customers": ("customer_id",), "suppliers": ("supplier_id",),
      "bank_accounts": ("account_id",), "bank_transactions": ("txn_id",), "accounts_receivable": ("invoice_id",), "accounts_payable": ("bill_id",),
      "recurring_expenses": ("expense_id",), "sales_orders": ("order_id",), "monthly_financials": ("sme_id", "thang"),
      "weekly_cashflow_forecast": ("sme_id", "tuan"), "financing_products": ("ma_san_pham",), "credit_file_items": ("sme_id", "ma_ho_so")}
for name, cols in PK.items():
    c = Counter(tuple(r[k] for k in cols) for r in T[name])
    dup = [k for k, v in c.items() if v > 1]
    if dup:
        err(f"{name}: {len(dup)} khóa {cols} bị trùng, ví dụ {dup[:3]}")

# 3. Khóa ngoại
smes = {r["sme_id"] for r in T["sme_profiles"]}
for name, rows in T.items():
    if rows and "sme_id" in rows[0] and name != "sme_profiles":
        orphan = {r["sme_id"] for r in rows} - smes
        if orphan and name != "pain_points":
            err(f"{name}: {len(orphan)} sme_id không có trong sme_profiles")
cust = {r["customer_id"] for r in T["customers"]}
sup = {r["supplier_id"] for r in T["suppliers"]}
acc = {r["account_id"] for r in T["bank_accounts"]}
for name, col, keys in (("accounts_receivable", "customer_id", cust), ("accounts_payable", "supplier_id", sup), ("bank_transactions", "account_id", acc)):
    orphan = {r[col] for r in T[name] if r[col]} - keys
    if orphan:
        err(f"{name}.{col}: {len(orphan)} mã không có trong bảng gốc")
if {r["sme_id"] for r in T["working_capital_cases"]} != smes:
    err("working_capital_cases và sme_profiles không cùng tập doanh nghiệp")

# 4. Cộng trừ khớp
bad = sum(1 for r in T["accounts_receivable"] if i(r["gia_tri_vnd"]) - i(r["da_thu_vnd"]) != i(r["con_lai_vnd"]))
if bad:
    err(f"accounts_receivable: {bad} dòng giá trị − đã thu ≠ còn lại")
bad = sum(1 for r in T["accounts_payable"] if i(r["gia_tri_vnd"]) - i(r["da_tra_vnd"]) != i(r["con_lai_vnd"]))
if bad:
    err(f"accounts_payable: {bad} dòng giá trị − đã trả ≠ còn lại")
bad = sum(1 for r in T["monthly_financials"] if i(r["doanh_thu_vnd"]) - i(r["gia_von_vnd"]) - i(r["chi_phi_van_hanh_vnd"]) != i(r["ebitda_vnd"]))
if bad:
    err(f"monthly_financials: {bad} dòng doanh thu − giá vốn − chi phí ≠ EBITDA")
weeks = defaultdict(list)
for r in T["weekly_cashflow_forecast"]:
    weeks[r["sme_id"]].append(r)
bal = chain = 0
for sid, ws in weeks.items():
    ws.sort(key=lambda r: int(r["tuan"]))
    for a, b in zip(ws, ws[1:] + [None]):
        if i(a["so_du_dau_vnd"]) + i(a["thu_ky_vong_vnd"]) - i(a["chi_ky_vong_vnd"]) != i(a["so_du_cuoi_vnd"]):
            bal += 1
        if b and i(b["so_du_dau_vnd"]) != i(a["so_du_cuoi_vnd"]):
            chain += 1
if bal:
    err(f"weekly_cashflow_forecast: {bal} tuần số dư đầu + thu − chi ≠ số dư cuối")
if chain:
    err(f"weekly_cashflow_forecast: {chain} lần số dư đầu tuần sau ≠ số dư cuối tuần trước")
wk = Counter(len(v) for v in weeks.values())
notes.append(f"weekly_cashflow_forecast: số tuần mỗi hồ sơ {dict(wk)}")

# 5. Hồ sơ và tài chính tháng nhất quán
fin = defaultdict(list)
for r in T["monthly_financials"]:
    fin[r["sme_id"]].append(r)
prof = {r["sme_id"]: r for r in T["sme_profiles"]}
gap = []
for c in T["working_capital_cases"]:
    p = prof[c["sme_id"]]
    for k in ("ten_doanh_nghiep", "doanh_thu_12_thang_vnd", "nhom_no_cic", "pham_vi_tu_van"):
        if c[k] != p[k]:
            err(f"{c['sme_id']}: {k} ở cases khác sme_profiles")
    last12 = sorted(fin[c["sme_id"]], key=lambda r: r["thang"])[-12:]
    s = sum(i(r["doanh_thu_vnd"]) for r in last12)
    if s and abs(s - i(c["doanh_thu_12_thang_vnd"])) / s > 0.01:
        gap.append(c["sme_id"])
notes.append(f"doanh_thu_12_thang lệch tổng 12 tháng gần nhất quá 1%: {len(gap)} hồ sơ" + (f", ví dụ {gap[:3]}" if gap else ""))

# 6. Ô trống theo cột (chỉ in cột có ô trống)
for name, rows in T.items():
    if not rows:
        continue
    empty = {k: sum(1 for r in rows if r[k] == "") for k in rows[0]}
    empty = {k: v for k, v in empty.items() if v}
    if empty:
        notes.append(f"{name}: ô trống " + ", ".join(f"{k} {v}/{len(rows)}" for k, v in sorted(empty.items(), key=lambda x: -x[1])[:6]))

# 7. Giá trị âm ở cột tiền không được âm
for name, cols in (("accounts_receivable", ("gia_tri_vnd", "con_lai_vnd")), ("accounts_payable", ("gia_tri_vnd", "con_lai_vnd")),
                   ("working_capital_cases", ("doanh_thu_12_thang_vnd", "du_no_hien_huu_vnd", "han_muc_tong_vnd", "han_muc_chua_dung_vnd"))):
    for k in cols:
        n = sum(1 for r in T[name] if r[k] and int(r[k]) < 0)
        if n:
            err(f"{name}.{k}: {n} giá trị âm")
n = sum(1 for c in T["working_capital_cases"] if i(c["han_muc_chua_dung_vnd"]) > i(c["han_muc_tong_vnd"]))
if n:
    err(f"working_capital_cases: {n} hồ sơ hạn mức chưa dùng lớn hơn hạn mức tổng")

# 8. Ngoại lai (IQR × 3) ở các cột quyết định, chỉ ghi nhận
for k in ("doanh_thu_12_thang_vnd", "tien_kha_dung_vnd", "du_no_hien_huu_vnd", "chi_phi_van_hanh_thang_vnd"):
    v = sorted(int(c[k]) for c in T["working_capital_cases"] if c[k])
    q1, q3 = statistics.quantiles(v, n=4)[0], statistics.quantiles(v, n=4)[2]
    hi = q3 + 3 * (q3 - q1)
    notes.append(f"cases.{k}: trung vị {statistics.median(v):,.0f}, ngoài Q3+3·IQR {sum(1 for x in v if x > hi)} hồ sơ, lớn nhất {v[-1]:,}")

# 9. Ngày: hạn thanh toán không trước ngày hóa đơn
for name in ("accounts_receivable", "accounts_payable"):
    n = sum(1 for r in T[name] if r["han_thanh_toan"] < r["ngay_hoa_don"])
    if n:
        err(f"{name}: {n} dòng hạn thanh toán trước ngày hóa đơn")
n = sum(1 for r in T["accounts_receivable"] if r["ngay_thu_du_kien"] and r["ngay_thu_du_kien"] < r["ngay_hoa_don"])
if n:
    err(f"accounts_receivable: {n} dòng ngày dự kiến thu trước ngày hóa đơn")

# 10. Phân tầng tình huống (không phải tần suất thị trường)
notes.append("phạm vi tư vấn: " + str(dict(Counter(c["pham_vi_tu_van"] for c in T["working_capital_cases"]))))
notes.append("nhóm nợ CIC: " + str(dict(sorted(Counter(c["nhom_no_cic"] for c in T["working_capital_cases"]).items()))))

print(f"Dataset {manifest['phien_ban']}, ngày cơ sở {manifest['ngay_co_so']}, {sum(len(v) for v in T.values())} dòng CSV")
print("\nGhi nhận:")
for n in notes:
    print(" -", n)
print(f"\nLỗi toàn vẹn: {len(errors)}")
for e in errors:
    print(" x", e)
sys.exit(1 if errors else 0)
