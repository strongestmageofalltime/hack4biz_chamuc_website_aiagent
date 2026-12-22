"""Đọc bộ dữ liệu ban tổ chức. CHỈ ĐỌC: không mở file nào ở chế độ ghi, không tạo file cạnh dataset."""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from typing import Iterable

INT_FIELDS_SUFFIX = "_vnd"


def find_dataset(root: Path) -> Path | None:
    """Tìm thư mục chứa data/working_capital_cases.csv dưới thư mục dự án."""
    for p in sorted(root.glob("*/**/data/working_capital_cases.csv")):
        if p.relative_to(root).parts[0] not in (".venv", "var", "DUA_LEN_GITHUB"):  # bỏ qua các bản sao
            return p.parent.parent
    return None


def read_csv(path: Path) -> Iterable[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


class DatasetReader:
    def __init__(self, base: Path):
        self.base = base
        self.data = base / "data"

    def products(self) -> list[dict]:
        rows = list(read_csv(self.data / "financing_products.csv"))
        for r in rows:
            for k in ("lai_suat_nam_toi_thieu", "lai_suat_nam_toi_da", "phi_khoan_vay_pct", "ty_le_ung_truoc"):
                if not 0 <= float(r[k]) <= 1:
                    raise ValueError(f"{r['ma_san_pham']}.{k}={r[k]}: tỷ lệ phải ghi dạng thập phân (0.12 = 12%)")
        return rows

    def cases(self, ids: set[str] | None = None) -> dict[str, dict]:
        return {r["sme_id"]: r for r in read_csv(self.data / "working_capital_cases.csv")
                if ids is None or r["sme_id"] in ids}

    def _group(self, name: str, ids: set[str] | None, keep=lambda r: True) -> dict[str, list[dict]]:
        out: dict[str, list[dict]] = defaultdict(list)
        for r in read_csv(self.data / f"{name}.csv"):
            if (ids is None or r["sme_id"] in ids) and keep(r):
                out[r["sme_id"]].append(r)
        return out

    def snapshots(self, ids: set[str] | None = None) -> Iterable[tuple[str, dict]]:
        """Gói dữ liệu của từng SME theo khuôn dùng chung với bản nhập Excel."""
        cases = self.cases(ids)
        is_open = lambda r: int(r["con_lai_vnd"]) > 0  # noqa: E731
        weeks = self._group("weekly_cashflow_forecast", ids)
        ar = self._group("accounts_receivable", ids, is_open)
        ap = self._group("accounts_payable", ids, is_open)
        orders = self._group("sales_orders", ids)
        recurring = self._group("recurring_expenses", ids)
        monthly = self._group("monthly_financials", ids)
        docs = self._group("credit_file_items", ids)
        for sid, c in cases.items():
            yield sid, {
                "as_of": c["ngay_danh_gia"],
                "profile": c,
                "weeks": [{"index": int(w["tuan"]), "start": w["ngay_bat_dau"], "end": w["ngay_ket_thuc"],
                           "inflow": int(w["thu_ky_vong_vnd"]), "outflow": int(w["chi_ky_vong_vnd"])}
                          for w in sorted(weeks[sid], key=lambda w: int(w["tuan"]))],
                "items": [],
                "receivables": [{"ref": r["invoice_id"], "counterparty": r["ten_khach_hang"],
                                 "counterparty_type": r["phan_loai_khach"], "due": r["han_thanh_toan"],
                                 "expected": r["ngay_thu_du_kien"], "amount": int(r["con_lai_vnd"]),
                                 "status": r["trang_thai"], "confirmed": r["xac_nhan_cong_no"] == "1",
                                 "currency": r["ngoai_te"], "export_docs": r["bo_chung_tu_xuat"] == "1"}
                                for r in ar[sid]],
                "payables": [{"ref": r["bill_id"], "counterparty": r["ten_nha_cung_cap"], "due": r["han_thanh_toan"],
                              "amount": int(r["con_lai_vnd"]), "status": r["trang_thai"]} for r in ap[sid]],
                "orders": [{"ref": r["order_id"], "counterparty": r["ten_khach_hang"], "expected": r["ngay_thu_tien_du_kien"],
                            "delivery": r["ngay_giao_du_kien"], "amount": int(r["gia_tri_hop_dong_vnd"]),
                            "cost": int(r["chi_phi_thuc_hien_vnd"]), "advance": int(r["da_tam_ung_vnd"]),
                            "currency": r["ngoai_te"], "is_source": r["la_nguon_tai_tro_don_hang"] == "1"}
                           for r in orders[sid]],
                "recurring": [{"ref": r["expense_id"], "name": r["ten"], "kind": r["loai"],
                               "amount": int(r["so_tien_moi_ky_vnd"]), "day": int(r["ngay_trong_thang"]),
                               "next": r["ngay_thanh_toan_toi"]} for r in recurring[sid]],
                "monthly": [{"month": r["thang"], "revenue": int(r["doanh_thu_vnd"]), "cogs": int(r["gia_von_vnd"]),
                             "opex": int(r["chi_phi_van_hanh_vnd"]), "ebitda": int(r["ebitda_vnd"])}
                            for r in monthly[sid]],
                "documents": [{"code": r["ma_ho_so"], "name": r["ten_ho_so"], "status": r["trang_thai"]}
                              for r in docs[sid]],
            }

    def practice_cash(self) -> list[dict]:
        return list(read_csv(self.base / "practice_set" / "practice_t1_cashflow.csv"))

    def practice_eligibility(self) -> list[dict]:
        return list(read_csv(self.base / "practice_set" / "practice_t1_eligibility.csv"))
