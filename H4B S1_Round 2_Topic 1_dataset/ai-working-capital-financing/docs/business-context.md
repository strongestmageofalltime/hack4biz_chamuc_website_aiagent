# Bối cảnh nghiệp vụ

## Vấn đề cần giải

Doanh nghiệp vừa và nhỏ thường có lãi trên hợp đồng nhưng thiếu tiền vào đúng tuần phải trả nhà cung cấp, lương hoặc nguyên liệu. Hợp đồng đã ký không tự thành tiền mặt. Nếu không nhìn thấy lỗ hổng sớm, doanh nghiệp hoặc từ chối đơn có lãi, hoặc vay kênh đắt và chậm hơn mức cần.

Agent không được giao nhiệm vụ “quản lý mọi dòng tiền”. Nhiệm vụ là một quyết định: **có cần vốn lưu động không, cần bao nhiêu, lấy từ kênh nào, và có nên vay hay không.**

## Chân dung trong bộ dữ liệu

Bộ dữ liệu gồm nhiều kiểu doanh nghiệp và nhiều tình huống vốn lưu động: có hồ sơ cần vốn, có hồ sơ không cần, có hồ sơ không nên vay hoặc không đủ điều kiện vay. Tình huống của từng hồ sơ không được ghi sẵn: agent phải tự nhận diện từ số dư, công nợ, giao dịch, báo cáo tháng và hồ sơ tín dụng. `pain_points` chỉ là danh mục mã khó khăn dùng chung, không gắn với từng doanh nghiệp.

Tỷ lệ các kiểu hồ sơ trong 1.000 hồ sơ thị trường không phản ánh thị trường. Đừng suy ra thị phần từ các tỷ lệ này.

## Hộ kinh doanh

50 hồ sơ `loai_hinh = Hộ kinh doanh` nằm trong 350 hồ sơ `pham_vi_tu_van = chi_vpbank`, mã từ SME1301. Các hộ này hoạt động từ 6 tháng trở lên. Ngành ưu tiên theo thông cáo VPBank ngày 21/10/2026 được mã hóa là dược, phân phối hàng tiêu dùng, ẩm thực, xây dựng và nông sản. Hồ sơ ngoài các ngành đó chỉ còn kênh thấu chi hóa đơn nếu có hóa đơn điện tử và nhu cầu nằm trong trần 500 triệu.

Giấy tờ của hộ dùng giấy chứng nhận đăng ký hộ kinh doanh, không dùng giấy chứng nhận đăng ký doanh nghiệp.

## Quy trình người dùng

1. Chốt ngày đánh giá 03/12/2026 và lấy tiền khả dụng trên tài khoản thanh toán VND.
2. Dự báo ít nhất 13 tuần, trong bộ này là 26 tuần để thấy cả vòng thu của khoản đột biến.
3. Đặt mức tiền an toàn bằng khoảng 14 ngày chi phí vận hành, tối thiểu 30 triệu.
4. Nhu cầu vốn là số tiền phải thêm vào đầu kỳ để số dư thấp nhất không thủng mức an toàn.
5. So sánh kênh theo bốn câu: đủ điều kiện không, phủ bao nhiêu phần lỗ hổng, hết bao nhiêu tiền, tiền về trước ngày chi bắt buộc không.
6. Nếu biên gộp không đủ trả chi phí vận hành, dừng vay dù có tài sản.
7. Nếu vay, liệt kê giấy tờ còn thiếu và nêu lợi nhuận gộp giữ được so với chi phí vốn.

## Lợi ích đo được

Với hồ sơ có doanh thu gắn với khoản chi (đơn hàng, lô hàng, công nợ):

- `doanh_thu_bao_toan_vnd` là doanh thu sẽ mất nếu không có tiền để thực hiện.
- `loi_nhuan_gop_bao_toan_vnd` là phần biên gộp của doanh thu đó.
- `chi_phi_von_tham_chieu_vnd` là lãi và phí của phương án tham chiếu trong đúng số ngày dùng vốn.
- Lợi ích ròng tham chiếu = biên gộp giữ được trừ chi phí vốn.

Hồ sơ lỗ vận hành có biên gộp bảo toàn âm. Đó là bằng chứng để không vay, không phải để tìm một khoản vay rẻ hơn.

## Danh mục khó khăn

`pain_points` chỉ gồm danh mục khó khăn dùng chung (`la_danh_muc = 1`). Ví dụ: khách trả chậm, sàn giữ doanh thu, hạn mức đã dùng hết, nợ quá hạn, lỗ vận hành. Bộ dữ liệu không gắn sẵn khó khăn cho từng SME: agent phải tự nhận diện từ giao dịch, công nợ, báo cáo tháng và hồ sơ tín dụng.

Checklist `credit_file_items` là đầu ra của bước chuẩn bị hồ sơ. `co_san` hoặc `thieu` là trạng thái giả lập, không phải kết quả thẩm định thật.
