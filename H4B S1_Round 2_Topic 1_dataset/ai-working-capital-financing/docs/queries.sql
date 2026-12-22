-- Đội thi: sqlite3 data/working_capital.sqlite

-- 1. Hồ sơ đội thi được đọc
SELECT sme_id, ten_doanh_nghiep, loai_hinh, nganh, pham_vi_tu_van, tien_kha_dung_vnd
FROM working_capital_cases
WHERE sme_id = 'SME0001';

-- 2. Dự báo đội thi: tự tính mức thiếu từ số dư cuối và quy tắc mức an toàn
SELECT tuan, cua_so, ngay_bat_dau, so_du_dau_vnd, thu_ky_vong_vnd, chi_ky_vong_vnd, so_du_cuoi_vnd
FROM weekly_cashflow_forecast
WHERE sme_id = 'SME0001'
ORDER BY CAST(tuan AS INTEGER);

-- 3. Sản phẩm VPBank và nguồn lãi suất
SELECT ma_san_pham, nhom, co_so_lai_suat, lai_suat_nam_toi_thieu, lai_suat_thang_cong_khai, han_muc_toi_da_vnd
FROM financing_products
WHERE nha_cung_cap = 'VPBank'
ORDER BY nhom;

-- 4. Đối soát số dư sao kê với số dư ngày chốt
SELECT a.sme_id,
       a.so_du_dau_ky_vnd,
       a.so_du_so_sach_vnd,
       SUM(CASE WHEN t.huong = 'ghi_co' THEN CAST(t.so_tien_vnd AS INTEGER)
                ELSE -CAST(t.so_tien_vnd AS INTEGER) END) AS bien_dong
FROM bank_accounts a
JOIN bank_transactions t ON t.account_id = a.account_id
WHERE a.loai_tien = 'VND'
  AND t.trang_thai = 'thanh_cong'
  AND t.ngay < '2026-12-03'
GROUP BY a.account_id;
