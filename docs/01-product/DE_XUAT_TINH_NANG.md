# Đề xuất tính năng (23/12/2026)

Đề xuất dựa trên lần chạy toàn bộ 1.350 hồ sơ (`scripts/audit_dataset.py`), 16 khó khăn trong `pain_points.csv` (mã P01–P16) và lần dùng thử web theo từng vai trò. Chưa làm mục nào dưới đây. Mỗi mục cần Product Owner chọn trước khi triển khai.

Mức ưu tiên: **A** nên làm trước vì chặn nghiệp vụ hoặc gây sai quyết định, **B** giảm nhiều thao tác tay, **C** có thì tốt.

## Câu hỏi nghiệp vụ cần chốt trước

| Vấn đề | Số liệu | Lựa chọn |
|---|---|---|
| Phương án chỉ phủ 45–70% nhu cầu | 4 hồ sơ. Luật tham chiếu ghi `tai_tro_mot_phan_va_von_chu` (vay một phần, phần còn lại là vốn chủ); hệ thống đang kết luận "Không nên vay" (DECISION_LOG: dưới 70% không xử lý được thiếu hụt) | (1) Giữ như hiện tại. (2) Thêm kết luận "Vay một phần, bù bằng vốn chủ", hiện số vốn chủ cần góp và hỏi RM xác nhận chủ doanh nghiệp có số tiền đó |
| Khuyến nghị vay đều kèm điều kiện | 1.111/1.111 hồ sơ vay là "Nên vay, kèm điều kiện" vì 983 hồ sơ còn dùng lãi trần của danh mục minh họa | Khi có báo giá thật (mục RM-1) kết luận tự thành "Nên vay"; không cần đổi luật |

## Doanh nghiệp (SME)

| # | Tính năng | Khó khăn | Ưu tiên |
|---|---|---|---|
| SME-1 | **Danh sách giấy tờ còn thiếu và tải lên từng giấy tờ.** Dataset có 1.343 giấy tờ ở trạng thái `thieu`; hiện doanh nghiệp chỉ đọc được trong bản tư vấn. Mỗi giấy tờ có trạng thái Chờ gửi / Đã gửi / RM đã nhận / Cần bổ sung | P08 | A |
| SME-2 | **Ký văn bản đồng ý dữ liệu trên hệ thống.** Hiện RM nhập tay số văn bản (UC05). Doanh nghiệp xem nội dung, xác nhận bằng mã gửi qua email, hệ thống lưu bản PDF và mã băm; RM vẫn duyệt | Bước 2 tiến trình đang phải liên hệ ngoài hệ thống | A |
| SME-3 | **Nhắc hạn**: email và thông báo trước 30 ngày khi văn bản đồng ý hết hạn, khi số liệu chốt quá 30 ngày, khi khoản vay khuyến nghị gần ngày cần tiền | P05, P11 | B |
| SME-4 | **Cập nhật nhanh khoản thu bị trễ**: doanh nghiệp đánh dấu hóa đơn khách hàng báo trả chậm, hệ thống chạy lại phép thử tiền về trễ cho RM | P01, P03 | B |
| SME-5 | **Tự mô phỏng**: thử "nếu khách trả chậm N ngày" hoặc "nếu nhà cung cấp cho lùi N ngày" trên số liệu đã được RM chấp nhận, chỉ để xem, không đổi bản tư vấn | P05, P12 | C |
| SME-6 | Nhiều người dùng cho một doanh nghiệp (kế toán, giám đốc) với quyền xem hoặc gửi | Hiện mỗi hồ sơ chỉ một tài khoản | C |

## Chuyên viên khách hàng (RM)

| # | Tính năng | Khó khăn | Ưu tiên |
|---|---|---|---|
| RM-1 | **Kho báo giá dùng chung**: báo giá lãi và phí theo sản phẩm, có ngày hiệu lực, dùng lại cho mọi hồ sơ thay vì nhập từng hồ sơ. Giảm số hồ sơ phải tính theo lãi trần (983/1.111) | P14 | A |
| RM-2 | **Hàng việc trong ngày** trên trang đầu: hồ sơ có tuần âm trong 2 tuần tới, đồng ý sắp hết hạn, file chờ kiểm tra, bản chờ duyệt, tin chưa trả lời; sắp theo ngày cần tiền | P11, P13 | A |
| RM-3 | **Lọc danh sách hồ sơ** theo kết luận, tuần âm đầu tiên, nhóm CIC, phạm vi tư vấn; hiện chỉ có tìm theo tên | — | B |
| RM-4 | **Ghi chép cuộc gọi, cuộc gặp** theo hồ sơ, gắn với điều kiện trong khuyến nghị (ví dụ "đã hỏi khách trả sớm hóa đơn AR-…": đồng ý/từ chối) và tự cập nhật thỏa thuận khi tính lại | P01, P12 | B |
| RM-5 | **Phương án kết hợp hai nguồn được chủ động đề xuất** khi nguồn đầu đủ điều kiện nhưng không đủ tiền (luật tham chiếu: "goi_y_ket_hop") | P06, P07 | B |
| RM-7 | Đánh dấu trong danh sách hồ sơ: "Có số liệu mới, chưa đánh giá" (ví dụ KH00001) | Phát hiện khi thử 23/12/2026 | B |
| RM-6 | Xuất bản tư vấn ra PDF có số phiên bản, người duyệt, mã băm số liệu để gửi khách hoặc lưu hồ sơ tín dụng | — | C |

## RM duyệt (người thứ hai)

| # | Tính năng | Khó khăn | Ưu tiên |
|---|---|---|---|
| RV-1 | **So sánh bản nháp với số liệu**: hiện từng con số trong lời giải thích cạnh số tính được, đánh dấu số không khớp (hệ thống đã kiểm cho câu trả lời AI, chưa kiểm cho lời RM viết) | Tránh công bố số sai | A |
| RV-2 | Danh mục kiểm tra khi duyệt (đồng ý còn hạn, báo giá thật, giấy tờ đủ, nguồn trả nợ đã xác nhận) phải tick đủ mới bấm Duyệt | P08 | B |
| RV-3 | Thời hạn duyệt: bản chờ quá 2 ngày làm việc báo cho cả hai RM | — | C |

## Quản trị viên

| # | Tính năng | Khó khăn | Ưu tiên |
|---|---|---|---|
| AD-1 | **Giới hạn số lần đăng ký và quên mật khẩu theo IP** (đã ghi ở DECISION_LOG) | Bảo mật trước khi mở ra Internet | A |
| AD-2 | **Phân công tự động theo tải**: gợi ý hai RM ít hồ sơ nhất cùng chi nhánh khi duyệt đăng ký | — | B |
| AD-3 | Chuyển hồ sơ khi RM nghỉ: chuyển một lần toàn bộ hồ sơ, bản nháp và hội thoại sang RM khác, có ghi nhật ký | — | B |
| AD-4 | Xuất nhật ký thao tác theo bộ lọc ra CSV cho kiểm toán nội bộ | — | C |
| AD-6 | Danh sách hồ sơ kèm RM phụ trách, đánh dấu hồ sơ chỉ có một RM (không duyệt chéo được) | Phát hiện khi thử 23/12/2026 | B |
| AD-5 | Quản lý danh mục sản phẩm trên giao diện (hiện đọc từ dataset), có lịch sử thay đổi điều kiện và lãi suất | P14 | C |

## Quản lý chi nhánh (vai trò mới, nếu cần)

| # | Tính năng | Khó khăn | Ưu tiên |
|---|---|---|---|
| QL-1 | Bảng tổng hợp: số hồ sơ theo kết luận, tổng nhu cầu vốn theo tuần, sản phẩm được khuyến nghị nhiều nhất, tỷ lệ bản tư vấn được công bố. Chỉ số liệu tổng, không mở nội dung hồ sơ | P05, P16 | C |

## Đã có, không cần làm lại

Dự báo 26 tuần và nhu cầu vốn (khớp luật tham chiếu 1.350/1.350), phép thử tiền về trễ, biện pháp không cần vay (dời hạn trả, xin trả sớm), kiểm điều kiện từng sản phẩm (khớp tập luyện tập 684/684 cả kết quả lẫn lý do đầu tiên), không khuyên vay khi nợ quá hạn hoặc lỗ kéo dài, duyệt hai người, trao đổi hai chiều, gửi dữ liệu có RM kiểm.
