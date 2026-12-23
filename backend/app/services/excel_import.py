"""File mẫu Excel và bộ kiểm tra. Có một lỗi là cả file bị từ chối, kèm vị trí từng lỗi."""
from __future__ import annotations

import io
import zipfile
from calendar import monthrange
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font
from openpyxl.worksheet.datavalidation import DataValidation

from ..domain.eligibility import KNOWN_COLLATERAL, KNOWN_INDUSTRIES
from ..domain.forecast import HORIZON_WEEKS

MAX_UNZIPPED = 50 * 1024 * 1024
MAX_AMOUNT = 10 ** 15

# (khóa, nhãn, kiểu, bắt buộc)
PROFILE = [
    ("ngay_danh_gia", "Ngày chốt số liệu", "date", True), ("tien_kha_dung_vnd", "Tiền khả dụng (đồng)", "money", True),
    ("chi_phi_van_hanh_thang_vnd", "Chi phí vận hành một tháng (đồng)", "money", True),
    ("doanh_thu_12_thang_vnd", "Doanh thu 12 tháng (đồng)", "money", True),
    ("loi_nhuan_gop_pct", "Biên lợi nhuận gộp (0.2 = 20%)", "ratio", False), ("nhom_no_cic", "Nhóm nợ CIC (1-5)", "cic", True),
    ("no_qua_han", "Đang có nợ quá hạn (0/1)", "flag", True), ("ma_nganh", "Mã ngành", "industry", True),
    ("so_nam_hoat_dong", "Số năm hoạt động", "count", True), ("so_thang_hoat_dong", "Số tháng hoạt động", "count", True),
    ("ngan_hang_chinh", "Ngân hàng giao dịch chính", "text", True), ("co_hoa_don_dien_tu", "Có hóa đơn điện tử (0/1)", "flag", True),
    ("du_no_hien_huu_vnd", "Dư nợ hiện hữu (đồng)", "money", False), ("han_muc_tong_vnd", "Tổng hạn mức (đồng)", "money", False),
    ("han_muc_chua_dung_vnd", "Hạn mức chưa dùng (đồng)", "money", False),
    ("lai_suat_han_muc_hien_huu", "Lãi suất hạn mức hiện hữu (0.1 = 10%)", "ratio", False),
    ("loai_tsbd", "Loại tài sản bảo đảm", "collateral", True), ("gia_tri_tsbd_vnd", "Giá trị tài sản bảo đảm (đồng)", "money", False),
    ("cong_no_xac_nhan_vnd", "Công nợ đã được khách mua xác nhận (đồng)", "money", False),
    ("doanh_thu_san_cho_ve_vnd", "Doanh thu sàn chờ về (đồng)", "money", False),
    ("chi_phi_don_hang_vnd", "Chi phí thực hiện hợp đồng đã ký (đồng)", "money", False),
    ("chung_tu_xuat_vnd", "Giá trị bộ chứng từ xuất khẩu (đồng)", "money", False),
    ("co_chuong_trinh_chuoi", "Người mua có chương trình chuỗi (0/1)", "flag", False),
    ("ngay_chi_trong_yeu", "Ngày phải chi quan trọng nhất", "date", False),
]
TABLES: dict[str, list[tuple[str, str, str, bool]]] = {
    "LichThuChi": [("ref", "Mã khoản", "text", True), ("on", "Ngày", "date", True), ("direction", "Thu hoặc Chi", "direction", True),
                   ("amount", "Số tiền (đồng)", "positive", True), ("kind", "Loại", "text", False), ("counterparty", "Đối tác", "text", False),
                   ("repeat", "Lặp lại (khong/tuan/thang)", "repeat", False), ("until", "Lặp đến ngày", "date", False)],
    "PhaiThu": [("ref", "Số hóa đơn", "text", True), ("counterparty", "Khách hàng", "text", True), ("due", "Hạn thanh toán", "date", True),
                ("expected", "Ngày dự kiến thu", "date", True), ("amount", "Còn phải thu (đồng)", "positive", True),
                ("confirmed", "Khách đã xác nhận (0/1)", "flag", True)],
    "PhaiTra": [("ref", "Số hóa đơn", "text", True), ("counterparty", "Nhà cung cấp", "text", True), ("due", "Hạn thanh toán", "date", True),
                ("amount", "Còn phải trả (đồng)", "positive", True)],
    "BaoCaoThang": [("month", "Tháng (yyyy-mm)", "month", True), ("revenue", "Doanh thu (đồng)", "money", True), ("cogs", "Giá vốn (đồng)", "money", True),
                    ("opex", "Chi phí vận hành (đồng)", "money", True)],
    "GiayTo": [("name", "Tên giấy tờ", "text", True), ("status", "Tình trạng (co_san/thieu)", "docstatus", True)],
}
CHOICES = {"direction": {"thu": "in", "chi": "out"}, "repeat": {"khong": "khong", "tuan": "tuan", "thang": "thang"},
           "docstatus": {"co_san": "co_san", "thieu": "thieu"}, "industry": {x: x for x in KNOWN_INDUSTRIES},
           "collateral": {x: x for x in KNOWN_COLLATERAL}, "flag": {"0": "0", "1": "1"}, "cic": {str(i): str(i) for i in range(1, 6)}}


class BadCell(ValueError):
    pass


def template() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "HoSo"
    ws.append(["Mã (không sửa)", "Nội dung", "Giá trị", "Bắt buộc"])
    for key, label, kind, req in PROFILE:
        ws.append([key, label, None, "Có" if req else ""])
        if kind in CHOICES:
            dv = DataValidation(type="list", formula1='"' + ",".join(sorted(CHOICES[kind])) + '"', allow_blank=not req)
            if len(dv.formula1) <= 255:
                ws.add_data_validation(dv)
                dv.add(ws.cell(ws.max_row, 3))
    for name, cols in TABLES.items():
        t = wb.create_sheet(name)
        t.append([c[1] for c in cols])
    for t in wb:
        t.freeze_panes = "A2"
        for c in t[1]:
            c.font = Font(bold=True)
            t.column_dimensions[c.column_letter].width = 30
    guide = wb.create_sheet("HuongDan")
    for line in ("Nhập số tiền là số nguyên đồng, không âm. Chiều thu hoặc chi ghi ở cột riêng.", "Ngày để dạng ngày của Excel hoặc yyyy-mm-dd.",
                 "LichThuChi cần đủ các khoản thu chi trong 26 tuần kể từ ngày chốt. Hóa đơn ở PhaiThu, PhaiTra chỉ để đối chiếu, không tự cộng vào dự báo.",
                 "Khoản lặp lại: ghi tuan hoặc thang và ngày kết thúc. Bỏ trống ngày kết thúc thì lặp đến hết 26 tuần.",
                 "Không nhập họ tên cá nhân, số tài khoản hoặc mã số thuế: hệ thống không cần các thông tin này."):
        guide.append([line])
    guide.column_dimensions["A"].width = 120
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _convert(v: Any, kind: str) -> Any:
    if isinstance(v, str):
        v = v.strip()
    if kind == "text":
        s = str(v)
        if len(s) > 200:
            raise BadCell("Dài quá 200 ký tự")
        return s
    if kind == "date":
        if isinstance(v, datetime):
            return v.date()
        if isinstance(v, date):
            return v
        try:
            return date.fromisoformat(str(v))
        except ValueError:
            raise BadCell("Không phải ngày hợp lệ (dùng yyyy-mm-dd)") from None
    if kind == "month":
        s = v.strftime("%Y-%m") if isinstance(v, (date, datetime)) else str(v)
        try:
            date.fromisoformat(s + "-01")
        except ValueError:
            raise BadCell("Tháng phải ghi dạng yyyy-mm") from None
        return s
    if kind in CHOICES:
        if isinstance(v, bool):
            v = int(v)
        if isinstance(v, float) and v.is_integer():
            v = int(v)
        s = str(v).lower()
        if s not in CHOICES[kind]:
            raise BadCell("Giá trị phải là một trong: " + ", ".join(sorted(CHOICES[kind])))
        return CHOICES[kind][s]
    try:
        if isinstance(v, bool):
            raise InvalidOperation
        d = Decimal(str(v))
        if not d.is_finite():
            raise InvalidOperation
    except InvalidOperation:
        raise BadCell("Không phải số") from None
    if kind == "ratio":
        if not 0 <= d <= 1:
            raise BadCell("Tỷ lệ phải từ 0 đến 1, ví dụ 0.2 cho 20%")
        return str(d)
    if d < 0:
        raise BadCell("Số âm không được chấp nhận")
    if d != d.to_integral_value():
        raise BadCell("Phải là số nguyên, không có phần lẻ")
    if d > MAX_AMOUNT:
        raise BadCell("Số quá lớn, kiểm tra lại đơn vị đồng")
    if kind == "positive" and d == 0:
        raise BadCell("Số tiền phải lớn hơn 0")
    return int(d)


def _repeat(row: dict, end: date) -> list[date]:
    first, mode = row["on"], row.get("repeat") or "khong"
    if mode == "khong":
        return [first]
    until, out, n = min(row.get("until") or end, end), [], 0
    while True:
        if mode == "tuan":
            d = first + timedelta(days=7 * n)
        else:
            y, m = divmod(first.month - 1 + n, 12)
            d = date(first.year + y, m + 1, min(first.day, monthrange(first.year + y, m + 1)[1]))
        if d > until:
            return out
        out.append(d)
        n += 1


def parse(content: bytes, max_rows: int) -> tuple[dict | None, dict]:
    """Trả về (gói dữ liệu hoặc None, báo cáo kiểm tra)."""
    errors: list[dict] = []
    warnings: list[dict] = []

    def err(sheet: str, row: int | None, column: str, message: str) -> None:
        errors.append({"sheet": sheet, "row": row, "column": column, "message": message})

    def report(rows: int = 0) -> dict:
        return {"errors": errors[:500], "error_count": len(errors), "warnings": warnings[:200], "rows": rows}

    try:
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            if sum(i.file_size for i in z.infolist()) > MAX_UNZIPPED:
                err("-", None, "-", "File giải nén quá lớn")
                return None, report()
        raw = load_workbook(io.BytesIO(content), read_only=True)
        cached = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except Exception:  # openpyxl ném nhiều loại lỗi khác nhau với file hỏng
        err("-", None, "-", "Không đọc được file. Cần file .xlsx theo mẫu")
        return None, report()

    def rows_of(name: str, width: int) -> list[tuple[int, list]]:
        out = []
        pairs = zip(raw[name].iter_rows(min_row=2, max_col=width, values_only=True),
                    cached[name].iter_rows(min_row=2, max_col=width, values_only=True))
        for n, (a, b) in enumerate(pairs, start=2):
            if n > max_rows + 1:
                err(name, n, "-", f"Vượt quá {max_rows} dòng")
                break
            cells = []
            for i in range(width):
                x, y = (a[i] if i < len(a) else None), (b[i] if i < len(b) else None)
                if isinstance(x, str) and x.startswith("="):
                    if y is None:
                        err(name, n, chr(65 + i), "Công thức chưa có kết quả. Mở file bằng Excel, lưu lại rồi nhập")
                        y = Ellipsis  # đã báo lỗi, bỏ qua các bước sau
                    x = y
                if isinstance(x, str) and x.startswith("#"):
                    err(name, n, chr(65 + i), "Ô đang báo lỗi công thức")
                    x = Ellipsis
                cells.append(None if x == "" else x)
            if any(c is not None for c in cells):
                out.append((n, cells))
        return out

    for name in ["HoSo", *TABLES]:
        if name not in raw.sheetnames:
            err(name, None, "-", "Thiếu trang tính này")
    if errors:
        return None, report()

    profile: dict[str, Any] = {}
    spec = {k: (label, kind, req) for k, label, kind, req in PROFILE}
    seen_row: dict[str, int] = {}
    total = 0
    for n, cells in rows_of("HoSo", 3):
        key, value = cells[0], cells[2]
        if key not in spec:
            err("HoSo", n, "A", "Mã không có trong mẫu")
            continue
        if key in seen_row:
            err("HoSo", n, "A", f"Trùng với dòng {seen_row[key]}")
            continue
        seen_row[key] = n
        if value is None or value is Ellipsis:
            continue
        try:
            v = _convert(value, spec[key][1])
            profile[key] = v.isoformat() if isinstance(v, date) else str(v)
        except BadCell as e:
            err("HoSo", n, "C", str(e))
    flagged = {(e["sheet"], e["row"]) for e in errors}
    for key, (label, _, req) in spec.items():
        if key not in profile:
            if req and ("HoSo", seen_row.get(key)) not in flagged:
                err("HoSo", seen_row.get(key), "C", f"Thiếu: {label}")
            profile[key] = ""

    data: dict[str, list[dict]] = {}
    for name, cols in TABLES.items():
        data[name], refs, same = [], {}, {}
        for n, cells in rows_of(name, len(cols)):
            total += 1
            row, ok = {"_row": n}, True
            for i, (key, label, kind, req) in enumerate(cols):
                v = cells[i]
                if v is Ellipsis:
                    ok = False
                elif v is None:
                    if req:
                        err(name, n, chr(65 + i), f"Thiếu: {label}")
                        ok = False
                    row[key] = None
                else:
                    try:
                        row[key] = _convert(v, kind)
                    except BadCell as e:
                        err(name, n, chr(65 + i), str(e))
                        ok = False
            if not ok:
                continue
            uid = row.get("ref") or row.get("month") or row.get("name")
            if uid in refs:
                err(name, n, "A", f"Trùng mã với dòng {refs[uid]}")
                continue
            refs[uid] = n
            twin = tuple(str(row.get(k)) for k in ("on", "due", "direction", "amount", "counterparty"))
            if "amount" in row and twin in same:
                warnings.append({"sheet": name, "row": n, "column": "-", "message": f"Giống hệt dòng {same[twin]} trừ mã, kiểm tra có nhập lặp không"})
            same.setdefault(twin, n)
            data[name].append(row)
    if not data["LichThuChi"] and not errors:
        err("LichThuChi", None, "-", "Chưa có khoản thu chi nào để dự báo")
    as_of = date.fromisoformat(profile["ngay_danh_gia"]) if profile["ngay_danh_gia"] else None
    items: list[dict] = []
    if as_of:
        end = as_of + timedelta(days=7 * HORIZON_WEEKS - 1)
        for r in data["LichThuChi"]:
            if r["on"] < as_of:
                err("LichThuChi", r["_row"], "B", "Ngày trước ngày chốt số liệu")
                continue
            if r.get("until") and r["until"] < r["on"]:
                err("LichThuChi", r["_row"], "H", "Ngày kết thúc trước ngày bắt đầu")
                continue
            if r["on"] > end:
                warnings.append({"sheet": "LichThuChi", "row": r["_row"], "column": "B", "message": "Sau 26 tuần nên không vào dự báo"})
                continue
            days = _repeat(r, end)
            items += [{"ref": r["ref"] if len(days) == 1 else f"{r['ref']}#{i}", "on": d.isoformat(), "direction": r["direction"],
                       "amount": r["amount"], "kind": r.get("kind") or "", "counterparty": r.get("counterparty") or ""} for i, d in enumerate(days, 1)]
        # Không chặn nhập, nhưng báo để RM biết vì sao dòng đó không dùng làm nguồn thu hay để xin lùi hạn
        for r in data["PhaiThu"]:
            if r["expected"] < as_of:
                warnings.append({"sheet": "PhaiThu", "row": r["_row"], "column": "D",
                                 "message": "Ngày dự kiến thu đã qua so với ngày chốt số liệu: không được tính là nguồn thu. Cập nhật ngày dự kiến"})
            elif r["due"] < as_of:
                warnings.append({"sheet": "PhaiThu", "row": r["_row"], "column": "C", "message": "Khoản phải thu đã quá hạn thanh toán: cần xác minh khả năng thu"})
        for r in data["PhaiTra"]:
            if r["due"] < as_of:
                warnings.append({"sheet": "PhaiTra", "row": r["_row"], "column": "C",
                                 "message": "Khoản phải trả đã quá hạn: không xét xin lùi hạn trả, kiểm tra phí phạt chậm trả"})
    if errors:
        return None, report(total)

    def overdue(d: date) -> str:
        return "qua_han" if d < as_of else "chua_den_han"

    payload = {
        "as_of": as_of.isoformat(), "profile": profile, "weeks": [], "items": items,
        "receivables": [{"ref": r["ref"], "counterparty": r["counterparty"], "counterparty_type": "", "due": r["due"].isoformat(),
                         "expected": r["expected"].isoformat(), "amount": r["amount"], "status": overdue(r["due"]), "confirmed": r["confirmed"] == "1",
                         "currency": "VND", "export_docs": False} for r in data["PhaiThu"]],
        "payables": [{"ref": r["ref"], "counterparty": r["counterparty"], "due": r["due"].isoformat(), "amount": r["amount"], "status": overdue(r["due"])}
                     for r in data["PhaiTra"]],
        "orders": [], "recurring": [],
        "monthly": [{k: r[k] for k in ("month", "revenue", "cogs", "opex")} | {"ebitda": r["revenue"] - r["cogs"] - r["opex"]} for r in data["BaoCaoThang"]],
        "documents": [{"code": "", "name": r["name"], "status": r["status"]} for r in data["GiayTo"]],
    }
    return payload, report(total)
