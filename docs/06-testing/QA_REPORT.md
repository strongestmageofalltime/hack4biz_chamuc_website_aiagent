# Báo cáo kiểm thử trải nghiệm (23/12/2026)

Thử trực tiếp trên trình duyệt, máy chủ thử `127.0.0.1:8010`, cơ sở dữ liệu `var/e2e.db` (dữ liệu giả lập, không có khách hàng thật). Khổ 1.440 × 900 và 375 × 812 (điện thoại).

Mức độ: **P0** chặn dùng hoặc lộ dữ liệu, **P1** gây sai quyết định hoặc thao tác nhầm không hoàn tác được, **P2** khó dùng hoặc gây hiểu nhầm, **P3** thẩm mỹ, câu chữ.

## Vòng 1: thử theo vai trò

| Vai trò | Kịch bản đã chạy |
|---|---|
| Khách | Trang chủ, giải pháp, đăng nhập trống, sai mật khẩu, đăng ký trống, đường dẫn đặt lại mật khẩu sai, địa chỉ không tồn tại, mở thẳng trang hồ sơ khi chưa đăng nhập |
| Doanh nghiệp | Tổng quan, hồ sơ, dữ liệu, kết quả tư vấn, trao đổi, chuyên viên; gửi file Excel hỏng; gọi thẳng API của RM, quản trị, hồ sơ doanh nghiệp khác, gửi tin vào hồ sơ khác, tải file của người khác, ghi không có mã CSRF |
| RM | Danh sách hồ sơ, mở hồ sơ không được giao, hồ sơ chưa có đồng ý, ghi nhận đồng ý với ngày sai, đánh giá, phép thử tiền về trễ với số ngày sai, trợ lý AI khi chưa có khóa, công bố |
| RM duyệt | Hàng chờ duyệt, từ chối không ghi lý do, duyệt |
| Quản trị | Bảng điều khiển, tài khoản (khóa rồi thử đăng nhập bằng tài khoản bị khóa, mở khóa, tạo tài khoản thiếu thông tin), phân công, hộp thư đi, đăng ký, nhật ký có lọc |
| Chung | Tiêu đề bảo mật HTTP, cookie, truy cập `.env`, `/docs`; nhãn ô nhập, nút không tên, tiêu đề trang, độ tương phản; tràn ngang và menu trên điện thoại |

## Danh sách vấn đề

| # | Mức | Vấn đề | Nguyên nhân | Cách xử lý | Trạng thái |
|---|---|---|---|---|---|
| 1 | P1 | Duyệt, từ chối, công bố, rút bản tư vấn, rút đồng ý, chấp nhận hoặc từ chối file, khóa tài khoản, đặt lại mật khẩu, duyệt hoặc từ chối đăng ký, bỏ gắn Google đều chạy ngay khi bấm | Nút gọi máy chủ không có bước xác nhận | Hộp xác nhận (`confirmBox`, tùy chọn `ask` của `action()`): nói rõ hậu quả, nút Hủy được chọn sẵn, phím Esc để hủy | Đã sửa, đã thử: duyệt, công bố, khóa và mở khóa |
| 2 | P1 | Lỗi nhập liệu chỉ báo "Dữ liệu gửi lên chưa hợp lệ", không nói ô nào sai | Lỗi 422 có danh sách trường nhưng giao diện không đọc | `ApiError` đổi tên trường thành tên ô, ví dụ "Kiểm tra lại: Tên đăng nhập, Họ và tên" | Đã sửa, đã thử: tạo tài khoản |
| 3 | P1 | Ghi nhận đồng ý: không kiểm ngày hết hạn trước ngày đồng ý, ngày đồng ý trong tương lai, số văn bản trống | Chỉ máy chủ kiểm, giao diện không kiểm | Kiểm ở giao diện, con trỏ nhảy vào ô sai (máy chủ vẫn kiểm) | Đã sửa, đã thử cả 4 trường hợp |
| 4 | P2 | Bản tư vấn ghi "Ngày nhận tiền dự kiến 17/12/2026" khi hôm nay là 23/12, không cảnh báo | Bản tư vấn là ảnh chụp tại ngày chốt số liệu | Hiện cảnh báo khi ngày nhận tiền đã qua hoặc số liệu cũ hơn 30 ngày. Nội dung bản tư vấn giữ nguyên | Đã sửa, đã thử trên trang doanh nghiệp |
| 5 | P2 | Nút "Đánh giá nhu cầu vốn" vẫn bấm được khi chưa có đồng ý; bấm rồi mới báo lỗi | Nút không xét tình trạng đồng ý | Nút bị khóa, có chú thích lý do | Đã sửa, đã thử |
| 6 | P2 | Tab Dòng tiền khi chưa có đồng ý dẫn sang "Số liệu và đánh giá", trong khi đồng ý nằm ở tab "Hồ sơ và đồng ý" | Liên kết cố định | Liên kết đúng việc cần làm: "Ghi nhận văn bản đồng ý" | Đã sửa, đã thử |
| 7 | P2 | Đường dẫn đặt lại mật khẩu bị cắt vẫn cho nhập mật khẩu, bấm rồi mới báo lỗi chung | Không kiểm mã trước khi hiện form | Báo ngay "Đường dẫn không hợp lệ", kèm nút gửi yêu cầu mới | Đã sửa, đã thử |
| 8 | P2 | Mở hồ sơ không được giao: trang lỗi chỉ có nút "Thử lại" (thử lại cũng vô ích) | Mọi lỗi dùng chung một trang | Lỗi 403/404 có nút "Về trang chính"; lỗi mạng giữ nút "Thử lại" | Đã sửa, đã thử |
| 9 | P2 | Bảng điều khiển quản trị: "Việc cần làm" chỉ có đăng ký, không thấy 4 thư chưa gửi | Chỉ đọc danh sách đăng ký | Gom cả thư lỗi, thư chưa gửi, tài khoản bị tạm khóa, RM chưa được giao hồ sơ | Đã sửa, đã thử |
| 10 | P2 | Thanh tab hồ sơ trên điện thoại không cuộn tới tab đang mở | Thanh cuộn ngang luôn bắt đầu từ trái | Kéo tab đang mở vào giữa khi mở trang | Đã sửa, đã thử ở 375 px |
| 11 | P3 | Thông báo lỗi của trang trước vẫn hiện sau khi chuyển trang | Thông báo tự tắt sau 9 giây | Ẩn thông báo lỗi khi chuyển trang; thông báo thành công giữ nguyên | Đã sửa, đã thử |
| 12 | P3 | Khung trống đầu trang Tài khoản của quản trị | Vùng hiện mật khẩu tạm bị gói vào một khung | Vùng này chỉ hiện khi có nội dung | Đã sửa, đã thử |
| 13 | P3 | Dòng "…nằm ở tab Số liệu và đánh giá ." bị vỡ dòng | Dùng khung thông báo cho một câu chỉ dẫn | Đổi thành đoạn chữ thường | Đã sửa, đã thử |
| 14 | P3 | Ô tìm hồ sơ bị cắt gợi ý "Mã hoặc tên doanh ngh" | Ô quá hẹp | Ô rộng tối đa 360 px | Đã sửa |
| 15 | P3 | Chữ chân trang tương phản 4,39:1, dưới chuẩn AA 4,5:1 | Màu chữ phụ trên nền xám | Dùng màu chữ đậm hơn: chữ 7,03:1, liên kết 6,16:1 | Đã sửa |
| 16 | P3 | Thiếu `Permissions-Policy` và `Cross-Origin-Opener-Policy` | Chưa khai báo | Thêm hai tiêu đề | Đã sửa, đã kiểm bằng curl |

## Đã đạt, không cần sửa

- **Phân quyền:**
  - Doanh nghiệp gọi API của RM hoặc quản trị nhận 403.
  - Đọc hoặc ghi hồ sơ, file của doanh nghiệp khác nhận 404, không lộ hồ sơ có tồn tại hay không.
  - Ghi không có mã CSRF nhận 403.
  - Quản trị không mở được trang hồ sơ của RM.
  - Tài khoản bị khóa không đăng nhập được, câu báo lỗi không nói rõ tài khoản bị khóa.
- **Bảo mật:**
  - Có CSP chỉ cho `'self'`, `X-Frame-Options: DENY`, `nosniff`, `no-referrer`; API trả `no-store`.
  - Không lộ `.env` hay `/docs`.
- **Accessibility:**
  - Trang có `lang="vi"`, có liên kết "Đến nội dung chính".
  - Mỗi trang một `h1`; không có ô nhập thiếu nhãn, không có nút thiếu tên.
  - Thông báo dùng `role="status"`.
- **Điện thoại:** không trang nào tràn ngang, bảng cuộn trong khung, menu mở và đóng được.
- **Kiểm tra nhập:** phép thử tiền về trễ, từ chối bản tư vấn không có lý do, gửi file sai mẫu (báo lỗi theo từng ô) đều báo đúng.

## Vòng 3: hồi quy

| Kiểm tra | Kết quả |
|---|---|
| `scripts\run_tests.py` | 143 đạt (AI 16, API 53, tính toán 39, cổng 29, khởi động 6) |
| `scripts\verify_dataset.py` | 27/27 file dataset không đổi |
| `scripts\check_practice.py` | Số dư 50/50, đủ điều kiện 684/684, lý do đầu tiên 684/684 |
| `scripts\audit_dataset.py` | 1.350 hồ sơ, 0 vi phạm bất biến |
| RM: 6 trang chung, cộng 9 tab × 5 hồ sơ | 51/51 mở được, không lỗi |
| Doanh nghiệp: 9 trang | 9/9 mở được |
| Quản trị: 11 trang | 11/11 mở được |
| Lỗi JavaScript trong console | Không có. Các dòng 401/403/404/422 trong console là của các phép thử quyền và nhập sai có chủ ý |

Dữ liệu thử đã thay đổi trong quá trình thử:
- SME1332 có văn bản đồng ý `VB-DY-2026-1332` và một lần đánh giá.
- Bản tư vấn số 1 của SME0009 đã được Phạm Thu Hà duyệt và Lê Minh Anh công bố.
- Tài khoản `songhong` bị khóa rồi mở lại.
- songhong có thêm một file sai mẫu `sai.xlsx`.

## Hạn chế còn lại

- **Chưa thử được trên máy chủ thật:**
  - Email và đăng nhập Google chưa có khóa SMTP/OAuth trên máy thử, nên chỉ kiểm được thư nằm trong Hộp thư đi.
  - Trợ lý AI chưa có khóa API, chỉ kiểm được trạng thái "chưa kết nối".
- **HSTS** chỉ có ý nghĩa khi chạy HTTPS; cần bật ở lớp proxy khi triển khai.
- **Chưa kiểm:** trình đọc màn hình thật, Safari và Firefox. Chỉ kiểm bằng script và trên Chromium.
- **Cảnh báo số liệu cũ** dựa trên giờ của máy người dùng.
- **Chưa làm, cần chốt trước:**
  - Các tính năng mới trong `docs/01-product/DE_XUAT_TINH_NANG.md`.
  - Câu hỏi nghiệp vụ về phương án phủ 45–70% nhu cầu.
- **Đề xuất thêm từ lần thử này** (là chức năng mới, chưa làm):
  - Quản trị chưa thấy danh sách hồ sơ kèm RM phụ trách từng hồ sơ, nên khó phát hiện hồ sơ chỉ có một RM (không duyệt chéo được).
  - RM chưa được nhắc khi doanh nghiệp đã gửi số liệu mới nhưng hồ sơ chưa đánh giá. Ví dụ KH00001 đang ở trạng thái này.
