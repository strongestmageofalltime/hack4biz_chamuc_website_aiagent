# Nghiệm thu độc lập và kiểm thử căng thẳng (23/12/2026)

Đánh giá hệ thống như một sản phẩm mới được bàn giao. Không coi các lần sửa trước là đúng sẵn.

**Môi trường:**
- Máy chủ thử `127.0.0.1:8010`, cơ sở dữ liệu `var/e2e.db`.
- Đủ 5 tài khoản: quản trị, 2 RM, 2 doanh nghiệp.
- Trình duyệt trong ứng dụng.

**Cách kiểm:**
- Gọi API thật bằng kịch bản ngoài dự án: 39 kiểm tra, có chạy song song nhiều luồng.
- Quét từng trang trên trình duyệt.
- Mô phỏng mất kết nối trên trang.

## Kết quả

| Hạng mục | Cách kiểm | Kết quả |
|---|---|---|
| Phân quyền | 9 kiểm tra: chưa đăng nhập; SME sang hồ sơ khác, vào hàng duyệt, vào trang quản trị, tự chạy đánh giá, tự công bố; RM vào quản trị; quản trị xem số liệu tài chính; ghi không có CSRF | Đạt 9/9, đều bị chặn ở máy chủ |
| File lỗi | Chưa tick chính sách; file rỗng; file .exe; file Excel hỏng; file 5 MB + 10 byte | Đạt 5/5. Có thông báo rõ, không lỗi 500 |
| Thao tác lặp | Bấm đánh giá 2 lần cùng `Idempotency-Key`; soạn bản thứ hai khi đang có bản mở; gửi duyệt lại bằng revision cũ | Đạt: chỉ tạo một bản ghi; trả 409 đúng chỗ |
| Xung đột đồng thời | 4 luồng duyệt cùng lúc; 3 luồng công bố cùng lúc | Đạt: mỗi lần đúng 1 thành công, còn lại 409. Cơ sở dữ liệu chỉ có 1 dòng duyệt |
| Bốn mắt | Người soạn tự duyệt; duyệt khi chưa gửi; từ chối không có lý do | Đạt: 403, 409, 422 |
| Hành trình yêu cầu sửa | Soạn → gửi → yêu cầu sửa → soạn bản mới → duyệt → công bố | Đạt. Bản cũ chuyển "Cần soạn lại", bản công bố trước chuyển "Đã có bản mới hơn" |
| Liên thông | Sau khi công bố: doanh nghiệp thấy đúng bản, có thông báo, có thư trong hộp thư đi, nhật ký ghi duyệt và công bố; tin nhắn của doanh nghiệp hiện ở hộp trao đổi của RM | Đạt |
| Phiên | Dùng lại cookie sau khi đăng xuất; sai mật khẩu với tài khoản có thật và không có thật | Đạt: 401. Không phân biệt được tài khoản có tồn tại hay không |
| Mất kết nối | Chặn `fetch` rồi bấm Gửi tin nhắn; sau đó trả lại kết nối và bấm lại | Đạt sau khi sửa: có thông báo rõ, nội dung đang gõ còn nguyên, gửi lại thành công. Khóa chống trùng được giữ khi lỗi mạng nên thử lại an toàn |
| Quét giao diện | RM 52 trang, doanh nghiệp 9, quản trị 9, RM kiểm soát 7. Tìm chữ `undefined`, `NaN`, `[object`, `Invalid Date`, trang 404, thông báo lỗi, lỗi JavaScript | Đạt. Trang sai vai trò hiện "Không có trang này" đúng chủ ý |
| Dấu vết bản demo | Tìm `TODO`, `mock`, `demo`, `placeholder`, `fake`, `console.log`, `alert(`, đường dẫn `#` rỗng | Không còn. `_DUMMY` trong `core.py` là băm giả để thời gian đăng nhập sai bằng nhau, không phải dữ liệu giả |

## Vấn đề phát hiện và đã sửa

| # | Vấn đề | Bằng chứng | Gốc rễ | Mức | Sửa | Tiêu chí nghiệm thu |
|---|---|---|---|---|---|---|
| N1 | Danh sách ngày nghỉ thêm ở vòng phản biện thiếu Giỗ Tổ Hùng Vương 16/04/2027 | Bộ luật Lao động 2019 Điều 112 có 6 dịp nghỉ; danh sách cũ có 3 dịp nằm trong 26 tuần mà bỏ sót dịp này | Lập danh sách theo trí nhớ, không đối chiếu từng dịp | Trung bình | Thêm 16/04/2027 | `test_holidays_in_horizon` kiểm đủ các dịp |
| N2 | Doanh nghiệp đọc ghi chú công việc của RM: "Xin báo giá thật: chi phí đang tính theo mức lãi trần của danh mục minh họa" | Trang "Kết quả tư vấn" của `thinhnguyen` | Điều kiện viết cho RM được chép nguyên vào bản doanh nghiệp đọc | Cao (uy tín, dễ hiểu sai) | Khi đọc, bản cho doanh nghiệp đổi thành "Lãi và phí ở trên ước tính theo mức lãi suất cao nhất của sản phẩm. Chi phí thực tế theo báo giá chính thức của tổ chức cấp vốn". Bản RM và người duyệt giữ nguyên. Áp dụng cả cho bản đã công bố | `test_full_flow_and_supersede`: bản doanh nghiệp không còn "minh họa" hay "Xin báo giá" |
| N3 | Mất mạng thì mọi người dùng, kể cả doanh nghiệp, thấy "Web đang tắt. Bấm đúp file MO_WEB.bat trong thư mục dự án…" | Mô phỏng chặn `fetch` | Câu hướng dẫn cho người chạy máy thử bị dùng làm thông báo cho người dùng | Cao (lộ chi tiết vận hành, không chuyên nghiệp) | "Mất kết nối tới hệ thống. Kiểm tra mạng rồi thử lại sau ít phút." Hướng dẫn `MO_WEB.bat` vẫn có trong README cho người cài | Quét không còn `MO_WEB` trong giao diện; chạy lại mô phỏng mất mạng |
| N4 | Giờ công bố hiện năm 2 chữ số ("17:48 23/12/26"), khác định dạng dd/mm/yyyy ở các chỗ khác | Trang "Kết quả tư vấn" | `dateStyle: "short"` của `Intl` | Thấp | Ghi rõ từng thành phần ngày giờ, năm 4 chữ số | Trang hiện "17:58 23/12/2026" |

## Đã kiểm lại, không phải lỗi

- **Bốn luồng duyệt cùng lúc, kịch bản báo "không thấy lượt duyệt".** Do kịch bản đọc nhầm trường `reviews`; trường đúng là `review`. Cơ sở dữ liệu có đúng 1 dòng duyệt. Đã sửa kịch bản.
- **Lo ngại lấy bản ghi duyệt đầu tiên khi một bản tư vấn có nhiều lượt duyệt.** Không xảy ra được. Mỗi bản chỉ rời trạng thái chờ duyệt một lần; yêu cầu sửa thì đóng bản đó và RM soạn bản mới. Đã chạy hành trình thật để xác nhận.
- **Tab trợ lý AI khi chưa có khóa.** Trang báo rõ là chưa kết nối và vẫn cho xem bảng dẫn chứng. Không phải nút giả.

## Phản biện tính năng

| Chức năng | Đánh giá |
|---|---|
| Bảng 26 tuần, so sánh phương án, thử tiền về trễ | Cần, là lõi của đề bài |
| Biện pháp không vay | Cần. Từ vòng phản biện có thêm chi phí năm, để không bị coi là rẻ |
| Bốn mắt, nhật ký, khóa chống trùng | Cần cho môi trường ngân hàng. Kiểm thử căng thẳng cho thấy chạy đúng khi có tranh chấp |
| Trợ lý AI | Có ích nhưng chưa dùng được khi pháp chế chưa xác nhận nơi xử lý dữ liệu (`PHAN_BIEN_NGHIEP_VU.md` mục 4). Nên giữ tắt mặc định |
| Lịch sử bản tư vấn ở trang doanh nghiệp | Cần cho truy vết. Số bản có thể nhảy (ví dụ 2 → 5) vì các bản bị yêu cầu sửa không công bố. Chấp nhận được, không sửa |
| Không đề xuất thêm chức năng mới | Các thiếu hụt còn lại là chính sách hoặc dữ liệu, đã liệt kê bên dưới |

## Đối chiếu với thiết kế

- **Người duyệt là RM khác cùng phụ trách hồ sơ, theo tài liệu phân tích thiết kế.** Đúng, và người soạn bị chặn tự duyệt ở máy chủ.
- **Điều kiện Phụ lục A và luật tham chiếu.** `check_practice` khớp 50/50 và 684/684. `audit_dataset` không có vi phạm bất biến.
- **Thay đổi của vòng phản biện chỉ thêm cảnh báo và chỉ số, không đổi kết luận.** Đúng: 1.111 / 120 / 117 / 2, như trước.

## Hồi quy

- Vòng 1: 148 kiểm thử tự động đạt (AI 16, API 54, tính toán 43, cổng doanh nghiệp 29, khởi động 6).
- Vòng 2: 151 kiểm thử tự động đạt (API 56, cổng doanh nghiệp 30), kịch bản 1 đạt 39/39, kịch bản 2 đạt 47 kiểm tra (một kiểm tra lỗi do kịch bản, đã kiểm lại bằng tay).
- Đối chiếu luyện tập đạt 50/50 và 684/684.
- Kiểm toán dataset: 0 vi phạm.
- Dataset nguyên vẹn: 27/27 file trùng mã băm.
- Kịch bản căng thẳng chạy lại sau khi sửa: 39/39 đạt.

## Vòng 2: những phần vòng 1 chưa chạm tới

Kịch bản thứ hai (47 kiểm tra) chạy trên máy chủ thật. Phần Excel và tính toán chạy trực tiếp qua bộ nhập và bộ tính, gồm 10 tình huống dữ liệu biên.

| Hạng mục | Kết quả |
|---|---|
| Đăng ký | Đạt. Chặn khi thiếu tick chính sách, mật khẩu yếu, email sai, mã số thuế có chữ, trùng tên đăng nhập. Chưa duyệt thì không đăng nhập được; duyệt lần hai bị chặn |
| Duyệt đăng ký → RM → dữ liệu | Đạt. RM được phân công thấy hồ sơ, có thư báo duyệt. Doanh nghiệp gửi file; gửi lại đúng file đó bị 409 `DUPLICATE_FILE`. Chưa có văn bản đồng ý thì RM không chấp nhận file và không đánh giá được, đúng chính sách dữ liệu |
| Số liệu mới về giữa chừng | Đạt. Bản tư vấn soạn trên số liệu cũ không gửi duyệt được (409 `STALE_DATA`). Hồ sơ báo lần đánh giá đã cũ. Doanh nghiệp nhận thông báo file được chấp nhận |
| Quên mật khẩu | Đạt. Trả lời giống hệt cho email có và không có tài khoản; không tạo thư cho email lạ. Thư được đánh dấu nhạy cảm và quản trị viên không đọc được mã. Mã sai và mã dùng lần hai bị từ chối. Mật khẩu cũ và phiên cũ hết hiệu lực |
| Khóa khi đang đăng nhập | Đạt. Phiên đang mở bị cắt ngay; mở khóa thì đăng nhập lại được; quản trị viên không tự khóa chính mình |
| Rút đồng ý | Đạt. Không đánh giá, không soạn tư vấn được, doanh nghiệp không còn thấy bản tư vấn. Doanh nghiệp vẫn nhắn tin được để xin đồng ý lại |
| Mã độc trong tin nhắn | Đạt. `<img onerror>` và `<script>` hiện dạng chữ ở trang RM: không có thẻ nào được chèn, không có mã nào chạy |
| Dữ liệu biên | Không lỗi 500. Biên gộp 100% không chia cho 0 (lợi ích để trống). Doanh thu 0 cho "chưa đủ dữ liệu". Nhóm nợ 5 cho "Không nên vay" |
| Màn hình hẹp | Quét lại ở 375 px và 320 px: RM 36 trang, doanh nghiệp 9, quản trị 9, công khai 8. Đạt sau khi sửa N7. Ở 712 px bố cục giữ nguyên |

### Vấn đề phát hiện và đã sửa

| # | Vấn đề | Bằng chứng | Gốc rễ | Mức | Sửa | Tiêu chí nghiệm thu |
|---|---|---|---|---|---|---|
| N5 | Ô dư nợ hiện hữu để trống thì hiện "Dư nợ hiện hữu 0 đồng" và tính tỷ lệ như doanh nghiệp không có nợ | File Excel hợp lệ không điền `du_no_hien_huu_vnd` (trường không bắt buộc). Mọi khách hàng do RM tạo đều gặp, dataset thì không vì 1.350 hồ sơ đều có dư nợ | `_int(...) or 0` coi trống là 0. Thay đổi ở vòng phản biện mới đúng với dataset | Cao (người duyệt hiểu sai đòn bẩy) | Để trống thì ghi "Chưa khai báo"; tổng dư nợ và tỷ lệ là "Chưa tính được"; thêm rủi ro "Chưa khai báo dư nợ hiện hữu … Cần tra cứu CIC trước khi đề xuất". Là rủi ro, không phải điều kiện, nên không đổi nhãn kết luận | `test_blank_existing_debt_is_undeclared_not_zero`; kịch bản trên máy chủ thật |
| N6 | Phải thu có ngày dự kiến thu đã qua, phải thu và phải trả đã quá hạn được nhận mà không báo gì. Bộ tính bỏ qua đúng các dòng này, nhưng RM không biết vì sao | 3 dòng như vậy: `report.warnings` rỗng | Thiếu kiểm tra chéo với ngày chốt số liệu cho trang PhaiThu và PhaiTra | Trung bình | Thêm 3 cảnh báo không chặn nhập, có trang tính, dòng, cột. Giao diện RM và doanh nghiệp đã hiện bảng cảnh báo sẵn | `test_excel_warns_on_past_dated_receivables_and_payables` |
| N7 | Trang tràn ngang trên điện thoại: hộp soạn tin nhắn rộng 940 px trên màn 375 px (RM và doanh nghiệp); thẻ "Chuyên viên phụ trách" rộng 396 px | Đo `scrollWidth` trên trình duyệt | (1) `.composer` là lưới không khai cột, nên cột tự giãn theo nội dung lớn nhất của `.form`. (2) Các lưới `minmax(380px / 320px / 220px / 200px / 190px, 1fr)` không co được dưới mức tối thiểu. QA vòng trước kết luận "không tràn ở 375 px" là chưa quét đủ trang | Trung bình | `grid-template-columns: minmax(0, 1fr)` cho các lưới một cột; `minmax(min(Npx, 100%), 1fr)` cho các lưới tự xếp | `test_css_grids_shrink_on_narrow_screens` (bài kiểm này bắt thêm lưới 190 px còn sót); quét lại 62 trang ở 320–375 px |

### Đã kiểm lại, không phải lỗi

- **Phải thu "hạn trước ngày hóa đơn".** Kịch bản đặt nhầm cột; mẫu chỉ có hạn thanh toán và ngày dự kiến thu. Thu trước hạn là hợp lệ.
- **RM không chấp nhận được file khi chưa có văn bản đồng ý.** Đúng chính sách dữ liệu: chỉ dùng số liệu sau khi ngân hàng ghi nhận văn bản đồng ý. Kịch bản sắp sai thứ tự bước.
- **Gửi tin nhắn sau khi khóa rồi mở khóa bị lỗi.** Kịch bản dùng lại phiên đã bị cắt. Phiên mới gửi được bình thường.

## Hạn chế còn tồn tại

1. **Ngày nhận tiền đã qua.** Dataset chốt số liệu ngày 03/12/2026, nên mọi bản tư vấn soạn sau ngày 17/12/2026 đều có ngày nhận tiền đã qua. Hệ thống chỉ cảnh báo, không chặn công bố; chặn thì hồ sơ của ban tổ chức không còn dùng được. Khi có số liệu thật, nên xem xét chặn.
2. **Chỉ kiểm bằng giả lập.** Chưa kiểm gửi thư thật qua SMTP và đăng nhập Google thật, vì chưa có khóa trong `.env`.
3. **Kiểm đồng thời trên SQLite.** Kết quả đúng nhờ kiểm `revision`. Khi chuyển sang cơ sở dữ liệu nhiều người dùng cần chạy lại.
4. **Các mục còn chờ chuyên gia.** Ở `PHAN_BIEN_NGHIEP_VU.md` và `OPEN_QUESTIONS.md`: nguồn trả nợ chỉ có trong dự báo, ngưỡng nợ/EBITDA, phương án phủ 45–70% nhu cầu, lịch trả gốc, thưởng Tết, mục đích sử dụng vốn, dịch vụ AI ở nước ngoài.
5. **Dữ liệu thử đã đổi.** Trong lúc kiểm, `var/e2e.db` có thêm các bản tư vấn số 3–6 của SME1091, vài lần đánh giá lại, và các doanh nghiệp tự đăng ký `dn…` (KH00002 trở đi) đã rút đồng ý.
6. **Chưa có kiểm thử giao diện tự động.** Dự án không dùng Node; giao diện được kiểm bằng trình duyệt và bằng bài kiểm đọc trực tiếp `styles.css`.
