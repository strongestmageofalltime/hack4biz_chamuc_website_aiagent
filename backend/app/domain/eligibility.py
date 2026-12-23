"""Mười điều kiện ràng buộc của Phụ lục A. Trả về mọi lý do, theo đúng thứ tự 1 đến 10.

Dữ liệu thiếu hoặc mã lạ luôn cho kết quả "cần xác minh", không bao giờ âm thầm cho qua.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Mapping

HARD = {"bat_dong_san", "may_moc", "so_tiet_kiem"}
INVENTORY = {"hang_ton"}
AGRI = {"dat_nong_nghiep", "kho_nong_san"}
KNOWN_COLLATERAL = HARD | INVENTORY | AGRI | {"khong"}
KNOWN_REQUIREMENTS = {"khong", "cung", "hang_ton", "dat_nong_nghiep", "tuy_chon"}
KNOWN_INDUSTRIES = {
    "thuc_pham", "duoc_phan_phoi", "logistics", "phan_phoi_fmcg", "bao_bi", "f_and_b", "nong_san",
    "xay_dung", "co_khi", "go_noi_that", "ban_le_tmdt", "dich_vu_b2b", "det_may",
}
KNOWN_FORMS = {"TNHH MTV", "DNTN", "CP", "TNHH", "Hộ kinh doanh"}
HOUSEHOLD = "Hộ kinh doanh"
HOME_BANK_DEFAULT = "VPBank"
REV_UNSECURED_REVENUE = 20_000_000_000

SOURCE_FIELD = {
    "han_muc_hien_huu": "han_muc_chua_dung_vnd",
    "khoan_phai_thu": "cong_no_xac_nhan_vnd",
    "don_hang": "chi_phi_don_hang_vnd",
    "chuoi_cung_ung": "cong_no_xac_nhan_vnd",
    "chung_tu_xuat": "chung_tu_xuat_vnd",
    "san_tmdt": "doanh_thu_san_cho_ve_vnd",
}
ASSET_SOURCES = {"tsbd_cung": HARD, "hang_ton_hoac_tsbd": HARD | INVENTORY, "nong_san": AGRI}
UNSECURED_SOURCES = {"tin_chap", "tin_chap_co_dieu_kien"}

PASS, FAIL, VERIFY = "du_dieu_kien", "khong_du", "can_xac_minh"


@dataclass(frozen=True)
class Reason:
    condition: int
    status: str
    text: str
    fields: tuple[str, ...] = ()
    note: str = ""  # giải thích thêm cho RM; `text` giữ đúng nhãn của tập luyện tập


@dataclass(frozen=True)
class Eligibility:
    status: str
    reasons: tuple[Reason, ...]

    @property
    def first(self) -> Reason | None:
        return next((r for r in self.reasons if r.status == self.status), None)


def _missing(v: Any) -> bool:
    return v is None or v == ""


def _num(v: Any) -> Decimal | None:
    if _missing(v):
        return None
    try:
        return Decimal(str(v))
    except ArithmeticError:
        return None


def in_scope(case: Mapping, product: Mapping, home_bank: str = HOME_BANK_DEFAULT) -> bool | None:
    scope = case.get("pham_vi_tu_van")
    if scope == "thi_truong":
        if product.get("pham_vi") not in ("thi_truong", "tu_van_vpbank"):
            return None
        return product["pham_vi"] == "thi_truong"
    if scope == "chi_vpbank":
        return None if _missing(product.get("nha_cung_cap")) else product["nha_cung_cap"] == home_bank
    return None


def source_value(case: Mapping, product: Mapping) -> int | None:
    """Giá trị nguồn trước tỷ lệ ứng. None = không gắn nguồn (tín chấp)."""
    src = product.get("nguon_tai_san")
    if src in SOURCE_FIELD:
        v = _num(case.get(SOURCE_FIELD[src]))
        return None if v is None else int(v)
    if src in ASSET_SOURCES:
        return int(_num(case.get("gia_tri_tsbd_vnd")) or 0) if case.get("loai_tsbd") in ASSET_SOURCES[src] else 0
    return None


def evaluate(case: Mapping, product: Mapping, home_bank: str = HOME_BANK_DEFAULT) -> Eligibility:
    out: list[Reason] = []

    def fail(n: int, text: str, *f: str, note: str = "") -> None:
        out.append(Reason(n, FAIL, text, f, note))

    def verify(n: int, text: str, *f: str) -> None:
        out.append(Reason(n, VERIFY, text, f))

    pid = product.get("ma_san_pham")
    # 1. Phạm vi và đối tượng
    scope = in_scope(case, product, home_bank)
    if scope is None:
        verify(1, "Chưa rõ phạm vi tư vấn của hồ sơ hoặc sản phẩm", "pham_vi_tu_van")
    elif not scope:
        fail(1, "Sản phẩm ngoài phạm vi tư vấn của hồ sơ", "pham_vi_tu_van")
    form, target = case.get("loai_hinh"), product.get("doi_tuong")
    if form not in KNOWN_FORMS or target not in ("all", "doanh_nghiep", "ho_kinh_doanh"):
        verify(1, "Chưa xác định được loại hình của khách hàng", "loai_hinh")
    elif target == "doanh_nghiep" and form == HOUSEHOLD:
        fail(1, "Sản phẩm chỉ dành cho doanh nghiệp", "loai_hinh")
    elif target == "ho_kinh_doanh" and form != HOUSEHOLD:
        fail(1, "Sản phẩm chỉ dành cho hộ kinh doanh", "loai_hinh")
    # 9b. Doanh thu sàn đang chờ về: đây là quy tắc chọn kênh cho nhu cầu này, nên xét ngay sau phạm vi và đối tượng
    # (thứ tự theo tập luyện tập: lý do này đứng trước CIC, thời gian hoạt động, doanh thu)
    src, pending = product.get("nguon_tai_san"), _num(case.get("doanh_thu_san_cho_ve_vnd"))
    if src == "tin_chap":
        if pending is None:
            verify(9, "Chưa rõ có doanh thu sàn đang chờ về không", "doanh_thu_san_cho_ve_vnd")
        elif pending > 0:
            fail(9, "Doanh thu sàn đang bị giữ nên dùng kênh ứng doanh thu sàn, không dùng tín chấp chung",
                 "doanh_thu_san_cho_ve_vnd")
    # 2. Nợ quá hạn và CIC
    overdue, cic, cic_max = _num(case.get("no_qua_han")), _num(case.get("nhom_no_cic")), _num(product.get("cic_toi_da"))
    if overdue not in (0, 1):
        verify(2, "Chưa có thông tin nợ quá hạn", "no_qua_han")
    elif overdue == 1:
        fail(2, "Đang có nợ quá hạn - kênh không nhận hồ sơ mới", "no_qua_han")
    if cic is None or not 1 <= cic <= 5 or cic_max is None:
        verify(2, "Chưa có nhóm nợ CIC hợp lệ", "nhom_no_cic")
    elif cic > cic_max:
        fail(2, f"Nhóm nợ CIC {cic} vượt trần {cic_max}", "nhom_no_cic")
    # 3. Thời gian hoạt động
    for have, need, unit in (("so_thang_hoat_dong", "so_thang_hoat_dong_toi_thieu", "tháng"),
                             ("so_nam_hoat_dong", "so_nam_hoat_dong_toi_thieu", "năm")):
        a, b = _num(case.get(have)), _num(product.get(need))
        if b is None or (a is None and b > 0):
            verify(3, f"Chưa có số {unit} hoạt động", have)
        elif b > 0 and a < b:
            fail(3, f"Chưa đủ số {unit} hoạt động", have)
    # 4. Doanh thu
    rev, rev_min = _num(case.get("doanh_thu_12_thang_vnd")), _num(product.get("doanh_thu_toi_thieu_vnd"))
    if rev_min is None or (rev is None and rev_min > 0):
        verify(4, "Chưa có doanh thu 12 tháng", "doanh_thu_12_thang_vnd")
    elif rev_min > 0 and rev < rev_min:
        fail(4, "Doanh thu 12 tháng dưới mức tối thiểu", "doanh_thu_12_thang_vnd")
    # 5. Ngành
    industry, allowed = case.get("ma_nganh"), str(product.get("nganh_ap_dung") or "")
    if not allowed:
        verify(5, "Sản phẩm chưa khai ngành áp dụng", "nganh_ap_dung")
    elif allowed != "all" and industry not in allowed.split("|"):
        if industry in KNOWN_INDUSTRIES:
            fail(5, "Sản phẩm không áp dụng cho ngành này", "ma_nganh")
        else:
            verify(5, "Mã ngành của khách hàng chưa có trong danh mục", "ma_nganh")
    # 6. Điều kiện riêng
    if pid == "P-VPB-OD-HDDT":
        e = _num(case.get("co_hoa_don_dien_tu"))
        if e not in (0, 1):
            verify(6, "Chưa rõ khách hàng có dùng hóa đơn điện tử không", "co_hoa_don_dien_tu")
        elif e == 0:
            fail(6, "Chưa dùng hóa đơn điện tử", "co_hoa_don_dien_tu")
    if pid == "P-VPB-LIMIT":
        if _missing(case.get("ngan_hang_chinh")):
            verify(6, "Chưa rõ ngân hàng giao dịch chính", "ngan_hang_chinh")
        elif case["ngan_hang_chinh"] != home_bank:
            fail(6, f"Hạn mức hiện hữu không thuộc {home_bank}", "ngan_hang_chinh")
    # 7. Chương trình chuỗi
    scf_need, scf = _num(product.get("yeu_cau_chuong_trinh_scf")), _num(case.get("co_chuong_trinh_chuoi"))
    if scf_need not in (0, 1) or (scf_need == 1 and scf not in (0, 1)):
        verify(7, "Chưa rõ người mua có chương trình tài trợ chuỗi không", "co_chuong_trinh_chuoi")
    elif scf_need == 1 and scf == 0:
        fail(7, "Người mua chưa mở chương trình tài trợ chuỗi", "co_chuong_trinh_chuoi")
    # 8. Tài sản bảo đảm
    req, held = product.get("yeu_cau_tsbd"), case.get("loai_tsbd")
    if req not in KNOWN_REQUIREMENTS:
        verify(8, "Yêu cầu tài sản bảo đảm của sản phẩm không rõ", "yeu_cau_tsbd")
    elif req in ("cung", "hang_ton", "dat_nong_nghiep"):
        ok = {"cung": HARD, "hang_ton": HARD | INVENTORY, "dat_nong_nghiep": AGRI}[req]
        if held not in KNOWN_COLLATERAL:
            verify(8, "Chưa rõ loại tài sản bảo đảm", "loai_tsbd")
        elif held not in ok:
            fail(8, {"cung": "Thiếu tài sản bảo đảm cứng",
                     "hang_ton": "Không có hàng tồn hoặc tài sản mà sản phẩm nhận",
                     "dat_nong_nghiep": "Thiếu tài sản nông nghiệp"}[req], "loai_tsbd")
    # 9. Nguồn tài trợ
    if src in SOURCE_FIELD or src in ASSET_SOURCES:
        fld = SOURCE_FIELD.get(src, "gia_tri_tsbd_vnd")
        if _num(case.get(fld)) is None or (src in ASSET_SOURCES and held not in KNOWN_COLLATERAL):
            verify(9, "Chưa có giá trị nguồn tài trợ", fld)
        elif (source_value(case, product) or 0) <= 0:
            fail(9, "Không có nguồn tài trợ phù hợp với sản phẩm", fld)
    elif src not in UNSECURED_SOURCES:
        verify(9, "Nguồn tài trợ của sản phẩm không rõ", "nguon_tai_san")
    # 10. Vay tuần hoàn
    if pid == "P-VPB-REV" and held not in HARD | INVENTORY:
        if held not in KNOWN_COLLATERAL or cic is None or rev is None:
            verify(10, "Chưa đủ dữ liệu để xét vay tuần hoàn", "loai_tsbd", "nhom_no_cic", "doanh_thu_12_thang_vnd")
        elif not (cic == 1 and rev >= REV_UNSECURED_REVENUE):
            # Tập luyện tập ghi lý do này bằng nhãn chung về nguồn tài trợ; giải thích cụ thể nằm ở `note`
            fail(10, "Không có nguồn tài trợ phù hợp với sản phẩm", "loai_tsbd", "nhom_no_cic", "doanh_thu_12_thang_vnd",
                 note="Vay tuần hoàn cần tài sản bảo đảm cứng hoặc hàng tồn, hoặc CIC nhóm 1 và doanh thu 12 tháng từ 20 tỷ đồng")

    status = FAIL if any(r.status == FAIL for r in out) else VERIFY if out else PASS
    return Eligibility(status, tuple(out))
