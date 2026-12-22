# Dữ liệu hackathon — AI Working Capital Financing Agent

Bộ dữ liệu giả lập cho bài toán vốn lưu động của doanh nghiệp vừa và nhỏ tại Việt Nam. Ngày chốt số liệu là **03/12/2026**. Đơn vị tiền là **VND**, trừ một số tài khoản và hóa đơn xuất khẩu ghi bằng USD rồi quy đổi theo tỷ giá cố định của bộ dữ liệu.

Đây không phải dữ liệu khách hàng và không phải sao kê thật. Lãi suất chỉ là số công khai khi `financing_products.co_so_lai_suat` ghi `cong_khai`. Các mức còn lại là minh họa, không phải biểu phí.

## Vì sao bài toán được thu hẹp

Đề bài ban đầu gộp nhiều nghiệp vụ dòng tiền: chi tiêu và ngân sách, công nợ phải thu/phải trả, và thanh khoản. Góp ý chuyên gia là SME không nên ôm cả cụm nghiệp vụ đó. Việc hữu ích hơn là đi trọn một quyết định.

Bộ dữ liệu đi theo đề xuất đó: **AI Working Capital Financing Agent**.

Một SME có hợp đồng hoặc kỳ thanh toán sắp tới. Agent phải làm bốn việc, trên cùng một hồ sơ:

1. Xác định có thiếu vốn lưu động trong kỳ dự báo hay không, và thiếu bao nhiêu.
2. So sánh các kênh tài trợ mà doanh nghiệp thực sự đủ điều kiện.
3. Đề xuất phương án rẻ, kịp ngày chi, và phủ được lỗ hổng. Đôi khi phương án đúng là không vay.
4. Chỉ ra hồ sơ còn thiếu nếu muốn trình khoản tài trợ, rồi nêu lợi ích ròng bằng tiền.

Chi tiêu định kỳ, hóa đơn và công nợ vẫn có trong dữ liệu vì chúng là đầu vào của dự báo tiền. Chúng không phải sản phẩm riêng để thi.

## Quy mô

1.350 hồ sơ. 1.000 hồ sơ đầu là SME đa ngân hàng. 300 hồ sơ tiếp theo là doanh nghiệp chỉ được đối chiếu sản phẩm VPBank. 50 hồ sơ cuối là hộ kinh doanh, cũng nằm trong tập VPBank.

Mỗi hồ sơ có khách hàng, nhà cung cấp, tài khoản, sao kê 12 tháng, công nợ, chi phí định kỳ và dự báo 26 tuần. Số dòng từng file nằm trong `data/manifest.json`.

Đội thi nhận `data/`, `docs/`, `samples/` và `practice_set/`. Đáp án và tình huống thiết kế do ban tổ chức giữ, không phát cho đội.

|File đội thi|Vai trò|
|-|-|
|`data/working_capital_cases.csv`|Một dòng một hồ sơ. Không có tình huống thiết kế, nhu cầu vốn đã tính, nhãn hay đoạn giải thích.|
|`data/weekly_cashflow_forecast.csv`|26 tuần số dư, thu và chi. Không có cột mức thiếu.|
|`data/financing_products.csv`|Điều kiện sản phẩm. Cột `co_so_lai_suat` nói số nào lấy từ website, số nào là minh họa.|
|`data/bank_transactions.csv`|Sao kê từ 01/12/2025 đến trước 03/12/2026.|
|`data/working_capital.sqlite`|Các bảng đội thi được phép đọc.|

Các bảng còn lại trong `data/`: hồ sơ rút gọn, khách hàng, nhà cung cấp, tài khoản, phải thu, phải trả, chi phí định kỳ, đơn hàng, lãi lỗ 12 tháng, checklist hồ sơ và khó khăn vận hành. Checklist phát cho đội không có cột nhóm sản phẩm mà ban tổ chức đã chọn.

Đề bài, điều kiện sản phẩm bắt buộc và tiêu chí chấm nằm trong **đề bài Vòng 2, Chủ đề 1 (bản Light)**. Khi tài liệu trong gói này khác đề bài, đề bài được ưu tiên. Tập luyện tập 50 hồ sơ (`practice_set/`) cho số dư tham chiếu và kết quả đủ điều kiện để đội tự kiểm tra.

## Cách mở

SQLite phù hợp hơn Excel với file sao kê (khoảng 208.000 dòng).

```bash
sqlite3 data/working_capital.sqlite
```

```sql
SELECT case_id, ten_doanh_nghiep, loai_hinh, nganh, pham_vi_tu_van, tien_kha_dung_vnd
FROM working_capital_cases
WHERE sme_id = 'SME0001';
```

Một số truy vấn mẫu nằm trong `docs/queries.sql`. Đáp án không nằm trong SQLite phát cho đội.

CSV dùng UTF-8 có BOM để Excel hiển thị tiếng Việt. Khóa nối là `sme_id`. Hóa đơn và giao dịch có khóa riêng.

## Luồng nghiệp vụ

```text
Hồ sơ SME
  → dự báo tuần (tiền đầu kỳ, thu, chi, mức an toàn)
  → nhu cầu vốn = số tiền cần bơm để số dư không xuống dưới mức an toàn
  → với mỗi sản phẩm: đủ điều kiện không, vay được bao nhiêu, hết bao nhiêu tiền, có kịp ngày chi không
  → chọn phương án tham chiếu hoặc từ chối
  → checklist giấy tờ còn thiếu
  → lợi nhuận gộp giữ được trừ chi phí vốn
```

`docs/recommendation-logic.md` mô tả một luật tham chiếu minh bạch. Đội thi được phép ra phương án khác nếu giải thích được bằng chi phí, thời gian và rủi ro.

1.000 hồ sơ thị trường được phân tầng theo nhiều tình huống kinh doanh, không theo tần suất thị trường. 350 hồ sơ `pham_vi_tu_van = chi_vpbank` chỉ được tư vấn trên sản phẩm VPBank. Agent đạt yêu cầu khi đi từ số dư, công nợ, ngày chi và chính sách sản phẩm ra kết luận.

Nhu cầu vốn không được ghi sẵn. Đội tự tính từ số dư cuối tuần và quy tắc mức an toàn trong `docs/recommendation-logic.md`.

## Những gì cố ý không mô phỏng

* Thuế GTGT, thuế thu nhập doanh nghiệp, thưởng Tết.
* Thị phần ngân hàng thật. Tên ngân hàng trong 1.000 hồ sơ thị trường chỉ để sản phẩm có chủ thể quen thuộc.
* Lãi suất tuyệt đối cho những nhóm VPBank mà website chỉ nêu mức giảm so với lãi suất cơ sở. Xem `docs/vpbank-public-snapshot.md`.
* `NhanhVon` và `VonLinhHoat` là tổ chức cho vay giả lập.
* Tỷ giá USD/VND cố định **25.400**, chỉ để quy đổi trong bộ dữ liệu.
* Số dư USD không được tự động cộng vào dự báo VND.
* Dự báo tuần là mô hình doanh thu chạy đều cộng khoản đột biến. Không cộng thêm một lần nữa các hóa đơn mở, vì phần thu của vòng vốn đã nằm trong dự báo.
* Sao kê quá khứ khớp số dư đầu kỳ và số dư ngày 03/12/2026. Sao kê không phải là dự báo.

## Gợi ý đầu bài cho đội thi

* Với một hồ sơ trong `data/`, chỉ ra tuần tiền xuống dưới mức an toàn và số tiền thiếu. Mức an toàn không nằm sẵn trong file.
* Loại các sản phẩm không đủ CIC, năm hoạt động, doanh thu, tài sản hoặc ngành.
* Chọn kênh phủ ít nhất 70% lỗ hổng, chi phí tiền thấp và kịp ngày `ngay_chi_trong_yeu`.
* Viết một đoạn giải thích cho chủ doanh nghiệp, không chỉ in mã sản phẩm.
* Liệt kê giấy tờ `thieu` trong `credit_file_items`.
* Tính lợi ích ròng từ biên gộp của doanh thu sẽ mất nếu thiếu tiền, trừ chi phí vốn của phương án được chọn. Cột lợi ích không có trong file đội thi.
* Chỉ ra các hồ sơ không nên vay dù ngân hàng có thể duyệt, và các hồ sơ không đủ điều kiện tín dụng.

