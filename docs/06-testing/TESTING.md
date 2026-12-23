# Kiểm thử

Kiểm thử trải nghiệm trên trình duyệt theo từng vai trò: `docs/06-testing/QA_REPORT.md`.
Nghiệm thu độc lập, kiểm thử căng thẳng (phân quyền, file lỗi, thao tác lặp, đồng thời, mất kết nối, liên thông): `docs/06-testing/NGHIEM_THU.md`.
Kiểm định tổng thể (giao diện, dữ liệu, độ nhạy, bảo mật, hiệu năng, vận hành, Go/No-Go): `docs/06-testing/KIEM_DINH_TONG_THE.md`. Chất lượng dữ liệu: `python -B scripts\profile_dataset.py`.

Chạy lại lần cuối ngày 23/12/2026 (bộ tính 1.2.0) trên Windows 10, Python 3.12.0 (32-bit), SQLite.

| Lệnh | Kết quả |
|---|---|
| `python scripts\run_tests.py` | 188 đạt: AI 17, API 58, tính toán 46, giao diện 36, khởi động 8, tư vấn trực tuyến 23 |
| `python -B scripts\check_practice.py` | Số dư khớp 50/50; đủ điều kiện khớp 684/684; lý do đầu tiên khớp 684/684 (từ 23/12/2026, trước đó 671/684) |
| `python -B scripts\audit_dataset.py` | 1.350 hồ sơ: số dư thấp nhất, tuần đáy, mức an toàn, nhu cầu vốn, tuần âm đầu tiên đều khớp luật tham chiếu 1.350/1.350; 0 vi phạm bất biến |
| `python -B scripts\profile_dataset.py` | 0 lỗi toàn vẹn (khóa trùng, khóa ngoại, số dư cộng trừ, doanh thu 12 tháng) |
| `python -B scripts\verify_dataset.py` | 27/27 file dataset không đổi, trước và sau |

13 dòng lệch lý do trước đây (10 dòng P-VPB-REV, 3 dòng P-TCB-OD) đã sửa: xem DECISION_LOG ngày 23/12/2026.

### Kiểm toàn bộ dataset (`scripts/audit_dataset.py`)

Dataset không có đáp án từng hồ sơ, nên script tự tính lại theo `docs/recommendation-logic.md` từ số tuần của dataset, độc lập với bộ tính, rồi so. Bất biến được kiểm cho mọi hồ sơ: số dư trong file khớp chuỗi thu chi; nhu cầu 0 thì kết luận "Không cần vốn"; nợ quá hạn không được khuyên vay; sản phẩm bị loại luôn có lý do; hồ sơ chỉ VPBank không xét ngân hàng khác; hộ kinh doanh không đạt sản phẩm chỉ cho doanh nghiệp; phương án được chọn chỉ dùng sản phẩm đạt điều kiện, không vượt giá trị nguồn, vay tuần hoàn tín chấp không quá 2 tỷ, rẻ nhất trong các phương án đủ tiền, phủ từ 70%.

Kết quả 23/12/2026: 1.111 "Nên vay, kèm điều kiện", 120 "Không cần vốn", 117 "Không nên vay", 2 "Chỉ thiếu tiền dự phòng". Lý do "Không nên vay": 50 không có sản phẩm nào nhận hồ sơ, 28 vướng thời điểm nhận tiền hoặc không có nguồn trả nợ, 25 EBITDA âm và không phục hồi, 14 chỉ phủ dưới 70%. 25 hồ sơ thiếu hụt cơ cấu theo luật tham chiếu đều không được khuyên vay. Khác luật tham chiếu: 4 hồ sơ phủ 45–70% (xem OPEN_QUESTIONS).

## Kiểm thử tự động bao gồm

- Bốn hồ sơ kiểm soát SME0007, SME0009, SME1091, SME1332, và chạy đủ 1.350 hồ sơ để kiểm tính nhất quán.
- Mốc tuần, làm tròn, phí trừ trước, tiền về trễ, khoản rơi ra ngoài 26 tuần.
- Phân quyền từng vai trò, khóa đăng nhập, phiên hết hạn, đổi mật khẩu lần đầu.
- Đồng ý hết hạn và bị rút, dữ liệu đổi trước khi duyệt, hai người duyệt cùng lúc, gửi trùng, công bố lỗi giữa chừng.
- Excel đúng, sai ô, quá nhiều dòng, file hỏng.
- `test_portal.py`: đăng ký chờ duyệt, duyệt tạo hoặc gắn hồ sơ, từ chối, kiểm dữ liệu đăng ký; quên và đặt lại mật khẩu (mã băm, hết hiệu lực, hủy mã cũ, thu hồi phiên); kiểm state Google và khớp tài khoản; doanh nghiệp gửi file, RM chấp nhận cần văn bản đồng ý; trao đổi hai chiều ngoài phạm vi bị chặn; thông báo riêng từng người; hộp thư đi khi chưa có SMTP; thông tin chuyên viên doanh nghiệp thấy được; quản trị viên sửa tài khoản; RM sửa liên hệ hồ sơ được phân công.
- AI: phản hồi giả để kiểm che tên, thay số, từ chối câu trả lời sai. Không phải mô hình thật.

## Đã thử tay trên trình duyệt

- SME1091: đánh giá, trình, từ chối thiếu lý do bị chặn, duyệt, công bố, SME đọc ở bề ngang 375 px.
- SME0007: kết luận không nên vay, form soạn chỉ có lựa chọn không vay.
- Khách hàng mới: file Excel lỗi bị từ chối đúng ô, file đúng được nhận, nhập báo giá rồi tính lại, rút đồng ý thì không đánh giá tiếp được.
- `MO_WEB.bat`: mở như bấm đúp, chạy từ thư mục khác, bấm lần hai khi web đang chạy, chưa có tài khoản, thiếu `.venv`, web vẫn sống sau khi cửa sổ mở nó bị tắt cưỡng bức.
- Trang Nhật ký khi trống và khi có hơn 5.000 dòng; thông báo khi web tắt, mở lại rồi bấm Thử lại.
- Quản trị cấp tài khoản; người dùng buộc phải đổi mật khẩu tạm.

Lỗi tìm thấy khi thử tay và đã sửa: sau khi đăng nhập hoặc đổi mật khẩu, trang không chuyển nếu địa chỉ đang mở trùng trang đích.

Chưa thử tay: trang SME0009 và SME1332. Phần tính của hai hồ sơ này đã có kiểm thử tự động.

## Thử tay giao diện mới (23/12/2026)

Trên `var/e2e.db` dựng bằng `scripts/seed_e2e.py`, trình duyệt nhân Chromium, bề ngang khoảng 1.000 px:

- Đăng nhập, danh sách hồ sơ, Dòng tiền và nhu cầu (biểu đồ), So sánh phương án, Soạn và duyệt tư vấn của SME1091.
- RM thứ nhất soạn và gửi duyệt; RM thứ hai thấy số bản chờ trên menu, mở Chờ duyệt, duyệt; RM thứ nhất công bố; SME đọc bản đã công bố.
- Trang Quản trị: chỉ cấp được RM, SME, quản trị.

Thử lại sau khi đổi sang bộ giao diện theo `DESIGN.md` (khổ 1280 px): đăng nhập, danh sách hồ sơ, So sánh phương án, Dòng tiền và nhu cầu (biểu đồ), Soạn và duyệt tư vấn, hàng chờ duyệt của RM thứ hai, trang duyệt, quản trị, trang đọc của doanh nghiệp. Ở khổ 375 px, trang đọc của doanh nghiệp không tràn ngang.

Chưa thử tay: trang Thử tiền về trễ, Trợ lý AI, nhập Excel, và các trang của RM ở khổ điện thoại.

## Thử tay giao diện bản 2 (23/12/2026)

Trên `var/e2e.db` (đã nâng lên migration 0002, dữ liệu cũ còn nguyên), khổ 1440 px:

- Trang chủ công khai, trang đăng nhập (không có nút Google vì chưa cấu hình).
- Đăng ký doanh nghiệp mới: mã số thuế sai báo lỗi ngay dưới ô; gửi thành công; đăng nhập bằng email khi chưa duyệt báo "đang chờ duyệt".
- Quản trị: bảng điều khiển, duyệt đăng ký kèm hai RM, hộp thư đi có hai thư ở trạng thái chưa cấu hình SMTP.
- Doanh nghiệp: tổng quan tiến trình, gửi file sai mẫu (thấy bảng lỗi), gửi file đúng mẫu (chờ RM), gửi trao đổi.
- RM: thấy số file chờ và tin mới trên thanh bên; chấp nhận khi chưa có văn bản đồng ý bị máy chủ chặn; ghi nhận đồng ý rồi chấp nhận; trả lời doanh nghiệp; trang thông báo.
- Khổ 375 px: thanh bên ẩn, mở bằng nút Menu.

Thử thêm (cùng ngày): RM sửa chức danh, đơn vị, giới thiệu ở Tài khoản của tôi; doanh nghiệp mở Chuyên viên phụ trách thấy đúng thông tin; quản trị viên sửa số điện thoại của RM; RM mở phần cập nhật thông tin liên hệ của hồ sơ; avatar chữ cái ở thanh trên và thanh bên.

Chưa thử tay ở bản 2: quên mật khẩu và đặt lại qua trình duyệt (đã có kiểm thử API), trang Tài khoản của tôi, đăng nhập Google thật, gửi email thật, trang Giải pháp và Quy trình ở khổ điện thoại.

## Chưa kiểm thử

Google OAuth và SMTP với khóa thật, mô hình AI thật, PostgreSQL, nhiều người dùng tải nặng, trình duyệt ngoài nhân Chromium.

## Tư vấn trực tuyến AI–RM (23/12/2026)

`backend/tests/test_support.py` kiểm:

- nhận diện ý định không phụ thuộc dấu;
- AI chỉ trả lời câu thường gặp và không báo RM;
- AI chỉ giải thích bản tư vấn đã công bố;
- chuyển chuyên viên kèm tóm tắt, và AI im lặng khi đang chờ hoặc RM đang tư vấn;
- tiếp nhận, giải quyết, đánh giá một lần, mở lại, rồi AI tiếp nhận lại;
- RM nhắn trước thì tiếp quản hội thoại;
- ghi chú nội bộ và bàn giao không lộ sang doanh nghiệp (hội thoại, xem trước, số chưa đọc);
- chuyển chỉ cho RM được phân công;
- tìm kiếm, lọc;
- trợ lý cho RM không gửi gì;
- mô hình chỉ chọn nhãn, nhãn lạ hoặc lỗi thì chuyển chuyên viên;
- bản nháp có số hoặc ngụ ý đã duyệt bị bỏ;
- tệp đính kèm kiểm định dạng, phạm vi, chống dùng lại;
- tài khoản trợ lý không đăng nhập được;
- email không chứa nội dung tin.

Thử trên trình duyệt (máy chủ thật, `var/e2e.db`), doanh nghiệp SME1091 và RM Lê Minh Anh:

1. Doanh nghiệp chào, AI trả lời.
2. Doanh nghiệp hỏi bản tư vấn, AI tóm tắt bản số 7 đã công bố kèm câu "không phải quyết định cấp tín dụng".
3. Doanh nghiệp hỏi giảm lãi suất "gấp", AI chuyển với ưu tiên Khẩn và trạng thái đổi ngay.
4. Doanh nghiệp gửi tệp PDF, AI không chen vào.
5. RM thấy yêu cầu đứng đầu hộp thư với tóm tắt và bối cảnh, bấm trợ lý lấy bản nháp, tiếp nhận, đưa nháp vào khung, sửa, gửi.
6. RM ghi chú nội bộ và tải được tệp.
7. Tin doanh nghiệp gửi qua API hiện trên trang RM trong 5 giây, không tải lại.
8. RM giải quyết. Doanh nghiệp không thấy ghi chú, thấy "Đã xem", đánh giá 4 sao.
9. Quản trị viên thấy 3 câu, AI tự trả lời 66,7%, tiếp nhận sau 1,6 phút, phản hồi đầu sau 2,2 phút, hài lòng 4/5.

Lỗi tìm thấy và đã sửa khi thử:

- Thẻ yêu cầu in "[object HTMLHeadingElement]" vì `append` không trải mảng.
- Bấm tiếp nhận làm mất bản nháp của trợ lý vì cả cột bên phải bị vẽ lại.

Chưa kiểm: mô hình AI thật (chưa có khóa), nhiều tiến trình máy chủ, gửi email thật.

