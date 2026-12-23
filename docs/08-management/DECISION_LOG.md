# Nhật ký quyết định

## VietHung đã quyết

| Quyết định |
|---|
| Chín chức năng chính, cộng đăng nhập, quản trị và nhập dữ liệu |
| RM nhập Excel; hệ thống dựng 26 tuần từ lịch thu chi |
| Người duyệt khác người soạn |
| Bỏ sản phẩm không kịp ngày, rồi chọn chi phí thấp nhất; RM được nhập lãi và phí thật |
| Đồng ý hết hạn thì bản cũ vẫn đọc được; rút đồng ý thì ẩn |
| Quản trị viên cấp tài khoản |
| AI dùng mô hình như Qwen; VietHung thêm khóa sau |
| Không sửa hay viết gì vào thư mục dataset |
| Kho GitHub là private cho nhóm và chứa cả dataset |

## Tạm chọn, VietHung đổi được (22/12/2026)

| Lựa chọn | Lý do |
|---|---|
| JavaScript thuần, không React | Máy chưa có Node |
| SQLite mặc định, PostgreSQL chưa kiểm thử | Máy chưa có PostgreSQL |
| Git cục bộ qua dulwich, không push | Máy chưa có git |
| Lãi suất trần trong danh mục khi chưa có báo giá | Không ước tính thấp hơn chi phí thật |
| Khách trả sớm: chiết khấu 2%; nhà cung cấp: lùi 30 ngày | Giả định để có số ban đầu, RM sửa được |
| Phương án thiếu tiền chỉ được khuyến nghị nếu phủ từ 70% nhu cầu | Dưới mức này khoản vay không giải quyết được vấn đề |
| Chỉ ghép hai sản phẩm khi không sản phẩm nào đủ và hai nguồn khác nhau | Tránh dùng một nguồn cho hai khoản vay |
| Vay tuần hoàn không tài sản bảo đảm: tối đa 2 tỷ đồng | Theo `recommendation-logic.md` của dataset |
| Khoản thu lớn chưa có hóa đơn vẫn được xét, kèm điều kiện xác minh | Dataset có nhiều khoản chỉ hiện ở dự báo tuần |
| Phép thử trễ tính theo số dư cuối tuần | Dataset chỉ có tổng theo tuần |
| Ngày giải ngân tính theo ngày lịch | Đề bài không nói ngày làm việc |
| Nạp dataset không cần văn bản đồng ý, đánh giá vẫn cần | Dữ liệu là giả lập |
| Quản trị viên không xem nội dung hồ sơ | Hạn chế người thấy dữ liệu khách hàng |
| RM vẫn xem được dữ liệu cũ sau khi khách rút đồng ý, nhưng không đánh giá tiếp | Quyết định đã có chỉ nói về bản tư vấn, xem OPEN_QUESTIONS |
| Web chạy ngầm, tắt bằng `TAT_WEB.bat` | Lần trước web tắt theo cửa sổ đã mở nó |
| Nhật ký máy chủ chỉ ghi loại lỗi và vị trí mã | Nội dung lỗi có thể chứa dữ liệu khách hàng |
| RM kiêm người duyệt; tài khoản mới không còn vai trò REVIEWER | Yêu cầu ngày 23/12/2026 "người review là RM luôn"; thiết kế mục 1.4 cho phép một người đóng hai vai |
| Mặc định RM không tự duyệt bản của mình, bật được bằng `ALLOW_SELF_REVIEW` | Thiết kế mục 1.4: quy định hai người độc lập cần nghiệp vụ xác nhận; giữ kiểm soát hai người cho tới khi có xác nhận |
| Kiểm quyền trước khi trả kết quả cũ theo `Idempotency-Key` | Gửi lại khóa cũ sau khi bị gỡ phân công không được trả nội dung |
| Giao diện theo phong cách hệ thống ngân hàng doanh nghiệp, quy định trong `DESIGN.md`: đầu trang trắng, dải tiêu đề có đường dẫn vị trí, nền xám nhạt, thẻ viền mảnh bo 8 px, nút bo 8 px không chuyển màu, tab gạch chân | Yêu cầu 23/12/2026, sau khi xem website VPBank, Techcombank, Vietcombank, MB. Thay bản banner xanh chuyển màu trước đó. Dùng biểu tượng riêng, không dùng logo, ảnh hay câu chữ của ngân hàng |
| Doanh nghiệp tự đăng ký, chờ quản trị viên duyệt rồi mới đăng nhập được | Người dùng chọn ngày 23/12/2026 |
| Duyệt đăng ký có thể gắn vào hồ sơ cũ cùng mã số thuế hoặc tạo hồ sơ mới mã KH… | Tránh trùng hồ sơ cho cùng một doanh nghiệp |
| File doanh nghiệp gửi phải được RM phụ trách chấp nhận mới thành bộ số liệu; tick đồng ý chính sách không thay văn bản đồng ý UC05 | Người dùng chọn ngày 23/12/2026 |
| Trao đổi hai chiều theo hồ sơ, giữ toàn bộ lịch sử, có thông báo trong hệ thống và email | Người dùng chọn ngày 23/12/2026 |
| Google chỉ đăng nhập vào tài khoản đã có, khớp mã Google hoặc email đã xác minh; không tự tạo tài khoản | Tránh mở tài khoản không qua duyệt |
| Email ghi vào hộp thư đi trước rồi gửi sau khi lưu giao dịch; chưa có SMTP thì giữ lại | Không mất thư khi SMTP lỗi, không chặn người dùng chờ SMTP |
| Thư đặt lại mật khẩu: ẩn với quản trị viên, xóa nội dung sau khi gửi; mã chỉ lưu dạng băm, 30 phút, dùng một lần | Đường dẫn trong thư dùng được để chiếm tài khoản |
| Quên mật khẩu luôn trả lời giống nhau | Không lộ tài khoản nào tồn tại |
| Migration 0002 chỉ thêm cột cho users và smes, không dựng lại bảng | SQLite không cho xóa bảng đang bị khóa ngoại trỏ tới khi dựng lại |
| Giao diện bản 2: website công khai, cổng có thanh bên tối theo quyền, tham khảo Techcombank (xem `DESIGN.md`) | Yêu cầu ngày 23/12/2026 |
| Chưa giới hạn số lần đăng ký, quên mật khẩu theo địa chỉ IP | Chưa có hạ tầng đếm; cần làm trước khi mở ra Internet |
| Logo mới (chữ C mở và mũi tên vàng đi lên trên ô hai lớp xanh), favicon SVG, avatar chữ cái 8 màu trầm theo băm tên (`frontend/js/brand.js`, `frontend/brand.css`) | Logo cũ bị chê xấu; avatar không cần ảnh tải lên và không lộ dữ liệu ngoài họ tên |
| Chuyên viên có chức danh, đơn vị, giới thiệu (migration 0003); doanh nghiệp chỉ thấy chuyên viên được phân công, không thấy tên đăng nhập | Doanh nghiệp cần biết ai phụ trách và liên hệ thế nào |
| Quản trị viên sửa được thông tin tài khoản, nhật ký ghi tên các trường đã đổi, không ghi giá trị | Sửa sai thông tin mà không phải xóa tài khoản; nhật ký không chứa dữ liệu cá nhân |
| RM phụ trách sửa được địa chỉ, ngành, người liên hệ của doanh nghiệp; tên, mã số thuế, loại hình không sửa qua giao diện | Thông tin pháp lý cần đối chiếu giấy tờ |
| Dữ liệu mẫu `var/e2e.db` dùng họ tên và chức danh như khi vận hành; email dùng `example.com` | Yêu cầu ngày 23/12/2026: bỏ tên kiểu "Tài khoản thử" |
| Thứ tự lý do loại: doanh thu sàn đang giữ xét ngay sau phạm vi và đối tượng; vay tuần hoàn trượt điều kiện 10 ghi nhãn nguồn tài trợ, giải thích cụ thể để ở `note` | Theo tập luyện tập: khớp 684/684 lý do đầu tiên (trước 671/684) |
| Chia trang hồ sơ: tab "Số liệu và đánh giá" tách khỏi "Hồ sơ và đồng ý"; tab phương án có ba góc nhìn (khuyến nghị, so sánh, điều kiện); bảng 26 tuần, bản tư vấn cũ và form soạn mới gập lại; tài khoản tách "Mật khẩu và đăng nhập"; nhật ký có lọc và tải 50 dòng mỗi lần | Yêu cầu 23/12/2026: mỗi trang không quá nhiều thông tin. Các trang dài nhất giảm từ 2.700–6.000 px còn 1.000–1.700 px ở khổ 1.440 px |
| Thao tác không hoàn tác được (duyệt, từ chối, công bố, rút, khóa, đặt lại mật khẩu, duyệt đăng ký, chấp nhận file) hỏi xác nhận bằng hộp thoại; lỗi 422 hiện tên ô sai; bản tư vấn cảnh báo khi ngày nhận tiền đã qua hoặc số liệu cũ hơn 30 ngày | Kiểm thử trải nghiệm 23/12/2026, xem `docs/06-testing/QA_REPORT.md`. Không đổi nội dung hay luật tính của bản tư vấn |
| Bộ tính 1.1.0: chỉ thêm thông tin, không đổi kết luận. Khuyến nghị vay có rủi ro "dự báo chưa gồm trả gốc dư nợ hiện hữu"; cảnh báo ngày nhận/trả tiền rơi vào ngày nghỉ (01/01, 04–10/02, 30/04–01/05/2027); chỉ số tổng dư nợ/doanh thu và tổng dư nợ/EBITDA, không có ngưỡng; chi phí năm của chiết khấu trả sớm d/(1−d)×365/n; lưu ý lùi hạn trả có thể có phí phạt | Phản biện nghiệp vụ 23/12/2026 (`docs/01-product/PHAN_BIEN_NGHIEP_VU.md`); đổi luật kết luận chờ xác nhận |
| Bản tư vấn mang chỉ số nợ và rủi ro của đúng phương án được chọn (trước đây chọn khác phương án đứng đầu thì rủi ro rỗng) | Phản biện vòng 2, kiểm soát bốn mắt |
| Nghiệm thu 23/12/2026: bản doanh nghiệp đọc đổi ghi chú "Xin báo giá thật" thành lời giải thích cho khách (`CUSTOMER_TEXT`); lỗi mạng không còn nhắc `MO_WEB.bat`; giờ hiện năm 4 chữ số; thêm Giỗ Tổ Hùng Vương 16/04/2027 vào danh sách ngày nghỉ | `docs/06-testing/NGHIEM_THU.md` |
| Nghiệm thu vòng 2: ô dư nợ hiện hữu để trống là "Chưa khai báo", không tính tổng và tỷ lệ, thêm rủi ro cần tra cứu CIC; cảnh báo nhập cho phải thu và phải trả có ngày đã qua; lưới CSS co được trên màn 320 px | `docs/06-testing/NGHIEM_THU.md` mục N5–N7 |
| Rà soát giao diện 23/12/2026: màu và cỡ chữ chỉ khai báo trong `:root` (mã màu và cỡ chữ viết thẳng gộp về token); `--c-text-3` đậm hơn và chữ mục đang chọn dùng `--c-brand-hover` để đạt 4,5:1 trên nền tô màu; nhãn tab hồ sơ rút gọn để 7 tab nằm một dòng; ô chọn file tiếng Việt; bảng rộng giữ cột nhận diện khi cuộn dưới 960 px; lỗi gửi file không bị ẩn khi trang tự vẽ lại | Đo bằng công cụ quét tương phản, tràn ngang và nhãn trên 79 lượt trang ở 3 khổ màn hình |
| Bộ tính ghi độ nhạy của kết luận theo mức thu giảm 1–20%, chỉ hiện cho RM và người duyệt; không đổi kết luận | Đo trên 1.350 hồ sơ: thu giảm 5% đổi 45,7% kết luận. Đổi cách kết luận là việc của quản lý rủi ro (OPEN_QUESTIONS mục 8) |
| Danh sách hồ sơ chạy số truy vấn cố định cho cả trang | Đo: p50 67→31 ms, thông lượng đọc 38→62 yêu cầu/giây. Thử `modulepreload` cho giao diện nhưng không đo được lợi ích trên máy cục bộ nên bỏ |
| `PUBLIC_BASE_URL` https tự bật cookie `Secure` và HSTS; thêm `manage.py backup` / `restore`; thêm quy trình kiểm `.github/workflows/ci.yml` (chưa chạy trên GitHub) | Rà soát bảo mật và vận hành 23/12/2026 |
| Bộ tính 1.2.0: kết luận "Không nên vay" kèm danh sách việc nên làm thay (xử lý nợ quá hạn, vốn chủ đủ bù thiếu thật, mức cải thiện EBITDA mỗi tháng để hòa vốn, thu hồi phải thu quá hạn, đàm phán đối tác); chỉ là phép tính trên số liệu hồ sơ, không đổi kết luận, không đặt ngưỡng | Hội đồng giám khảo 23/12/2026: đề bài mục 2.4 yêu cầu SME0007 "đề xuất gì thay thế", mục 5.1 yêu cầu hành động phi tín dụng; trước đó trang chỉ ghi "0 biện pháp không vay" |
| Độ nhạy báo cả mức cuối còn giữ (`held_pct`) và mức đã đổi, vì chỉ thử 7 mức nên điểm đổi nằm giữa hai mức | Kiểm định độc lập: 146/300 hồ sơ đổi kết luận ở một mức nằm giữa hai bước thử |
| `MO_WEB.bat` nhận Python 3.12 trở lên (trước: chỉ 3.14) | Toàn bộ kiểm thử chạy trên 3.12; máy kiểm thử không có 3.14 nên lệnh cũ dừng ở "Máy chưa có Python 3.14" |
| HSTS mặc định không áp cho tên miền con (`HSTS_SUBDOMAINS`); sao lưu ghi file tạm rồi mới đổi tên; khôi phục dùng API backup trong khóa ghi | Kiểm định độc lập 23/12/2026 |
| Tư vấn trực tuyến: trợ lý tự động trả lời doanh nghiệp chỉ bằng mẫu cố định từ nội dung đã công bố, trạng thái dữ liệu và hướng dẫn; mọi câu về vay, lãi suất, chính sách, khiếu nại hay không nhận ra đều chuyển RM | VietHung chọn 23/12/2026 ("Chỉ nội dung đã duyệt"); giữ quy tắc người duyệt của đề bài mục 2.3 |
| Không có khóa AI thì nhận diện ý định bằng luật; có khóa thì mô hình chỉ phân loại câu luật không nhận ra vào nhãn cố định, không viết câu trả lời cho doanh nghiệp | VietHung chọn 23/12/2026 ("Luật cố định, có mô hình thì dùng") |
| Tin mới bằng hỏi định kỳ 4 giây, không dùng WebSocket | VietHung chọn 23/12/2026; chạy trên một tiến trình SQLite hiện có |
| Chuyển yêu cầu chỉ cho RM khác đã được phân công hồ sơ; RM không tự cấp quyền hồ sơ cho người khác | Phân công là việc của quản trị viên; tránh mở rộng quyền truy cập qua kênh chat |
| Có chữ "gấp" hoặc "khẩn" thì ưu tiên Khẩn; khiếu nại ưu tiên Cao; RM đổi được | Quy tắc đơn giản, dễ giải thích; ngưỡng SLA thật chờ đơn vị vận hành (OPEN_QUESTIONS) |
| Email báo tin nhắn không chứa nội dung tin | Yêu cầu không đưa thông tin tài chính nhạy cảm vào email |
| Tỷ lệ AI tự trả lời = câu trợ lý trả lời ÷ câu trợ lý tiếp nhận; thời gian phản hồi không tính yêu cầu RM chủ động mở | Định nghĩa ghi trên trang thống kê để không bị hiểu nhầm |

| Điều kiện viết cho RM có mã hóa đơn ("Trước khi vay, hỏi khách hàng trả sớm hóa đơn …") hiện cho doanh nghiệp bằng lời nói với họ ("anh/chị có thể đề nghị bên mua…"); chỉ đổi lời khi đọc, không đổi điều kiện đã lưu | Kiểm thử cuối QA-D03: doanh nghiệp không rõ ai phải hỏi ai; bản RM và người duyệt giữ nguyên để truy vết |
