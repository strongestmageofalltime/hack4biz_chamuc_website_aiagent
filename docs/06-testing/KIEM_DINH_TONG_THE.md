# Kiểm định tổng thể trước UAT (23/12/2026)

Tài liệu gộp các đầu ra được yêu cầu (báo cáo kiểm định, danh sách cải tiến, kết quả kiểm thử, kiểm định bảo mật, kiểm định dữ liệu và mô hình, nghiệm thu cuối) để không lặp lại các tài liệu đã có. Tài liệu liên quan:

| Nội dung được yêu cầu | Nằm ở |
|---|---|
| Luật nghiệp vụ và phản biện | `docs/01-product/PHAN_BIEN_NGHIEP_VU.md` (mục 1–21), `docs/01-product/PRODUCT.md` |
| Đối chiếu yêu cầu với hệ thống | `docs/06-testing/NGHIEM_THU.md` mục "Đối chiếu với thiết kế" |
| Lịch sử thay đổi | `docs/08-management/DECISION_LOG.md` |
| Kế hoạch kiểm thử | `docs/06-testing/TESTING.md` |
| Danh sách kiểm sẵn sàng, triển khai, xử lý sự cố | `docs/09-operations/RUNBOOK.md` |
| Tiến độ, bàn giao, việc chờ quyết | `docs/08-management/PROGRESS.md`, `HANDOFF.md`, `OPEN_QUESTIONS.md` |
| Hệ thống thiết kế giao diện | `DESIGN.md` |

Các vòng nghiệm thu trước (QA_REPORT, NGHIEM_THU vòng 1–2, phản biện nghiệp vụ hai vòng) không lặp lại ở đây. Chỉ ghi những gì có bằng chứng mới.

Mốc khôi phục trước vòng này: `var/checkpoints/truoc-vong-master-20261223-1835.tgz` (mã nguồn, tài liệu, script; không gồm dataset và `var/`).

## 1. Vấn đề phát hiện và xử lý

| Mã | Mức | Vòng | Bằng chứng | Nguyên nhân | Xử lý | Tiêu chí nghiệm thu | Kết quả |
|---|---|---|---|---|---|---|---|
| K1 | P1 | Giao diện | Doanh nghiệp gửi file sai mẫu: thông báo "File có 1 lỗi theo mẫu. Xem chi tiết rồi gửi lại." hiện rồi biến mất ngay; đo `notice.hidden = true` sau 0 ms | Sau khi gửi, trang vẽ lại bằng sự kiện đổi địa chỉ; bộ định tuyến ẩn mọi thông báo lỗi khi đổi trang, kể cả khi vẫn ở trang cũ | Chỉ ẩn lỗi khi đường dẫn đổi (`app.js`); vẽ trang trước rồi mới báo (`portal.js`); bảng lỗi chuyển lên ngay dưới nút gửi | Gửi file sai mẫu thì thông báo còn hiện và bảng lỗi nằm ngay dưới nút | Đạt trên trình duyệt (375 px); kiểm thử `test_error_notice_survives_same_page_redraw` |
| K2 | P1 | Dữ liệu và mô hình | Thu theo tuần thấp hơn dự báo 1% làm đổi 85/1.350 kết luận (6,3%); thấp hơn 5% đổi 617 (45,7%); 10% đổi 1.009 (74,7%), gần như toàn bộ từ "Nên vay, kèm điều kiện" sang "Không nên vay" | Kết luận dựa trên một dự báo điểm và ngưỡng phủ 70%; không có thông tin về độ bất định | Mỗi lần đánh giá ghi độ nhạy (mức giảm 1, 2, 3, 5, 10, 15, 20% đầu tiên làm đổi kết luận); hiện trong khung kết luận cho RM và trong bản tư vấn cho người duyệt; doanh nghiệp không thấy. Không đổi kết luận, không đặt ngưỡng | Độ nhạy đúng là bước đầu tiên đổi kết luận; số liệu gốc không bị sửa; doanh nghiệp không nhận trường này | Đạt: SME1091 đổi ở 3%, KH00001 ở 1%, SME0007 giữ nguyên tới 20%; kiểm thử miền và API. Cách xử lý kết luận khi độ nhạy thấp chờ quản lý rủi ro (OPEN_QUESTIONS mục 8) |
| K3 | P1 | Bảo mật | `COOKIE_SECURE` mặc định `false`; chạy sau HTTPS mà quên đặt thì cookie phiên gửi được qua http; không có HSTS | Cờ bảo mật phụ thuộc thao tác tay | `secure_cookies` tự bật khi `PUBLIC_BASE_URL` là https; gửi HSTS chỉ khi đó | https: cookie có `Secure; HttpOnly; SameSite=Strict` và có HSTS; http: không HSTS | Đạt: `test_https_deployment_forces_secure_cookie_and_hsts` |
| K4 | P2 | Hiệu năng | Danh sách hồ sơ p50 67 ms với 8 dòng; 3 truy vấn mỗi dòng, mỗi lần nạp cả JSON kết quả khoảng 38 KB; 25 người đồng thời p95 1.419 ms | N+1 truy vấn | Gộp thành số truy vấn cố định, chỉ lấy hai trường của kết quả | Số truy vấn không tăng theo số dòng; nội dung danh sách khớp từng hồ sơ | Đạt: 7 truy vấn cho 4 dòng, kiểm thử chặn tối đa 10; p50 31 ms với 10 dòng; 62 yêu cầu/giây; p95 708 ms ở 25 luồng; 10/10 dòng khớp trang chi tiết (tên, loại hình, phạm vi, nguồn, trạng thái đồng ý) |
| K5 | P2 | Vận hành | Không có cách sao lưu hay khôi phục ngoài chép file tay khi web đang chạy | Chưa làm | `manage.py backup` (sao lưu nóng, kiểm toàn vẹn) và `restore` (chặn khi web chạy, chặn file hỏng, sao lưu bản hiện tại trước) | Khôi phục cho dữ liệu y hệt bản sao | Đạt: 23 bảng khớp số dòng sau khôi phục trên bản sao `e2e.db`; `test_backup_and_restore_round_trip` |
| K6 | P2 | Giao diện | Bảy tab hồ sơ rộng 983 px trong khung 961 px ở 1280 px, tab "Soạn và duyệt tư vấn" bị cắt | Nhãn dài | Nhãn ngắn ("Số liệu", "Dòng tiền", "Phương án", "Tiền về trễ", "Tư vấn"), tên đầy đủ ở `title` | Không cuộn ngang ở 1280 px | Đạt: 641/641 px |
| K7 | P2 | Giao diện | Tương phản 4,33:1 (mục đang chọn của thanh chọn) và 4,29:1 (chú thích trên dòng được khuyến nghị), dưới 4,5:1 của WCAG AA | Chữ `--c-brand` và `--c-text-3` trên nền `--c-brand-tint` | `--c-text-3` #6B7385 → #626A7C; mục đang chọn dùng `--c-brand-hover` | Mọi cặp chữ/nền đạt 4,5:1 | Đạt: công cụ quét 0 lỗi tương phản; `test_text_tokens_meet_wcag_aa_on_every_surface` kiểm 56 cặp |
| K8 | P2 | Giao diện | Ô chọn file hiện "Choose File / No file chosen" bằng tiếng Anh | Ô file mặc định của trình duyệt | `filePick()` trong `ui.js`: nút "Chọn file", tên file và dung lượng; ô gốc vẫn nhận bàn phím | Không còn ô file mặc định | Đạt: chọn file thật hiện "sai.xlsx · 1 KB"; `test_file_inputs_use_vietnamese_picker` |
| K9 | P2 | Giao diện | Khổ 768 px: cột "Nhu cầu vốn" và "Tư vấn" của danh sách bị đẩy khỏi màn hình; bảng so sánh phương án cuộn mất tên phương án | Bảng rộng, cột tên tối thiểu 220 px | Dưới 960 px: đệm ô nhỏ hơn, cột tên 160 px, giữ cột nhận diện (mã, tuần, số thứ tự kèm tên phương án) khi cuộn ngang | Cuộn ngang vẫn thấy dòng đang đọc là gì | Đạt trên trình duyệt (768 px) |
| K10 | P3 | Giao diện | Mã màu và cỡ chữ viết thẳng rải rác trong CSS, trong đó 17, 22, 30, 34 px lệch thang chữ | Sửa dần qua nhiều vòng | Gộp về token trong `:root`, ghi vào `DESIGN.md` | Không còn mã màu hay cỡ chữ viết thẳng ngoài `:root`; mọi token dùng đều có khai báo | Đạt: `test_css_uses_design_tokens_only` |
| K11 | P3 | Giao diện | Tiêu đề trang chủ ngắt "…cách bù / rẻ nhất"; "Đang tải…" nháy mỗi lần mở; hàng việc cần làm của quản trị viên không trông như liên kết; thanh cuộn dày dưới tab trên điện thoại; thanh chọn ba nút xuống hai dòng trên 375 px; ô tìm kiếm cắt chữ gợi ý | Chi tiết trình bày | Ngắt dòng cân, chữ 400; vòng quay chỉ hiện sau 0,4 giây và tôn trọng giảm chuyển động; dấu › và đổi màu khi rê; ẩn thanh cuộn, chữ không xuống dòng; ô tìm 360 px | Nhìn lại trên trình duyệt | Đạt (ảnh chụp trước và sau trong phiên làm việc) |
| K12 | P3 | Vận hành | Không có quy trình kiểm tự động khi đẩy mã | Chưa làm | `.github/workflows/ci.yml` chạy đúng các lệnh kiểm như trên máy | Chạy xanh trên GitHub | **Chưa kiểm**: chưa đẩy lên GitHub (chưa được phép) |

Thử nhưng bỏ: `modulepreload` cho 10 module giao diện. Các module tải song song thật, nhưng thời gian từ file đầu tới `/auth/me` không đổi trên máy cục bộ (377 → 386 ms) nên không giữ thay đổi chưa đo được lợi ích. Nên đo lại trên mạng thật.

## 2. Đã kiểm, không phải lỗi

- Doanh nghiệp tải file của chính mình được (200); file của doanh nghiệp khác trả 404, không lộ là có tồn tại. Doanh nghiệp gọi `/smes`, `/admin/users`, `/advices`, `/assessments/{id}` đều 403.
- Phiên: cookie `HttpOnly; SameSite=Strict`, sống 8 giờ; đăng xuất làm phiên hết dùng được ngay; khóa tài khoản cắt phiên đang mở; đặt lại mật khẩu thu hồi phiên cũ.
- Đầu trả về có CSP chỉ `self`, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, COOP; API `no-store`.
- File tải lên: giới hạn 5 MB, giải nén tối đa 50 MB (chặn bom zip), 5.000 dòng mỗi trang tính, số tiền tối đa 10^15.
- Quét git: không có `.env`, CSDL, file mật khẩu hay chuỗi giống khóa API trong mã đã theo dõi.
- Cấu trúc CSDL: nâng cấp CSDL mới lên 0003 rồi `alembic check` báo không lệch so với model.
- Mã nguồn: không có `console.log`, `debugger`, TODO, dữ liệu giả hay hàm Python không dùng. Vài hàm JS có `export` mà chỉ dùng trong file, vô hại, không sửa.
- Trợ lý AI: không tự viết số (mọi con số phải là mã dẫn chứng do máy chủ thay), nhiệt độ 0, che tên và mã số thuế trước khi gửi, câu ngụ ý "đã duyệt vay" bị chặn; 16/16 kiểm thử với dịch vụ giả lập. Chưa gọi mô hình thật.
- Rò rỉ nhãn: bộ luyện tập (`practice_set`) chỉ được đọc trong kiểm thử và `check_practice.py`, không đi vào bộ tính.

## 3. Kiểm định dữ liệu và mô hình

**Nguồn dữ liệu.** Gói dữ liệu ban tổ chức 1.1.0, ngày cơ sở 03/12/2026, 15 bảng, 414.093 dòng; dữ liệu giả lập, phân tầng theo tình huống (không phải tần suất thị trường, theo `manifest.json`). `scripts/profile_dataset.py` (chỉ đọc) cho kết quả:

- Số dòng mỗi bảng khớp `manifest.json` và khớp bản SQLite.
- 0 khóa chính trùng (14 bảng), 0 khóa ngoại mồ côi (doanh nghiệp, khách hàng, nhà cung cấp, tài khoản).
- 0 dòng lệch cộng trừ: phải thu, phải trả (giá trị − đã thu/trả = còn lại), tài chính tháng (doanh thu − giá vốn − chi phí = EBITDA), dòng tiền tuần (đầu + thu − chi = cuối, cuối tuần trước = đầu tuần sau). Mỗi hồ sơ đúng 26 tuần.
- Doanh thu 12 tháng của hồ sơ khớp tổng 12 tháng gần nhất (0 hồ sơ lệch quá 1%). 0 hạn thanh toán trước ngày hóa đơn.
- Ô trống là đặc điểm dữ liệu, không phải lỗi: `ngay_thu_vu_du_kien` trống 1.270/1.350 (chỉ ngành có mùa vụ), `ngay_chi_trong_yeu` trống 145, cột ngoại tệ trống ở phần lớn hóa đơn nội địa. Bộ tính xử lý ô trống theo nghĩa "không có", đã kiểm ở vòng trước (N5).
- Ngoại lai (trên Q3 + 3·IQR): tiền khả dụng 49 hồ sơ (lớn nhất 10,75 tỷ đồng), chi phí vận hành tháng 1 hồ sơ. Giữ nguyên, không loại: đó là tình huống thật được phân tầng.

**Mô hình.** Hệ thống không có mô hình học máy được huấn luyện. Bộ tính là luật xác định (phiên bản `1.1.0` ghi trong mỗi kết quả), nên không có overfitting, drift của mô hình hay độ lệch học từ dữ liệu. Kiểm định:

- Khớp bộ luyện tập của ban tổ chức: số dư 50/50, đủ điều kiện 684/684, lý do đầu tiên 684/684.
- Kiểm toán 1.350 hồ sơ theo luật tham chiếu tự tính lại độc lập: vị thế tiền, mức an toàn, nhu cầu vốn, tuần âm đầu tiên khớp 1.350/1.350; 0 vi phạm bất biến. Phân bố kết luận: Nên vay kèm điều kiện 1.111, Không cần vốn 120, Không nên vay 117, Chỉ thiếu dự phòng 2.
- **Độ ổn định** (mới, K2):

| Dòng thu theo tuần so với dự báo | Số kết luận đổi | Tỷ lệ | Hướng đổi chủ yếu |
|---|---|---|---|
| −10% | 1.009 | 74,7% | Nên vay kèm điều kiện → Không nên vay (964) |
| −5% | 617 | 45,7% | Nên vay kèm điều kiện → Không nên vay (605) |
| −1% | 85 | 6,3% | Nên vay kèm điều kiện → Không nên vay (84) |
| +1% | 17 | 1,3% | Không nên vay → Nên vay kèm điều kiện |
| +5% | 25 | 1,9% | Không nên vay → Nên vay kèm điều kiện (23) |

Kết luận vay rất nhạy với sai số dự báo theo hướng giảm. Đây là giới hạn của mô hình, cần nói rõ với người dùng, không phải lỗi tính. Hệ thống nay hiện độ nhạy từng hồ sơ cho RM và người duyệt. Việc có đặt dự phòng sai số hay đổi kết luận khi độ nhạy thấp là quyết định chính sách tín dụng, chưa tự làm.

**Theo dõi về sau.** Mỗi kết quả lưu phiên bản bộ tính, tham số và mã bộ số liệu, nên truy được kết luận cũ được tính bằng gì. Chưa có bảng theo dõi phân bố kết luận theo thời gian vì chưa có dữ liệu thật chạy qua nhiều kỳ.

## 4. Kiểm định bảo mật và quyền riêng tư

Đối chiếu OWASP Top 10 (2021) ở mức kiểm được trên máy phát triển:

| Nhóm | Hiện trạng | Bằng chứng |
|---|---|---|
| A01 Kiểm soát truy cập | Kiểm quyền và phân công ở máy chủ cho mọi yêu cầu; doanh nghiệp chỉ thấy hồ sơ của mình | 39/39 kiểm tra phân quyền trên máy chủ chạy thật; kiểm thử API |
| A02 Mã hóa | Argon2 cho mật khẩu; mã đặt lại một lần, 30 phút; cookie Secure khi https (K3) | Kiểm thử; mã hóa đường truyền phụ thuộc reverse proxy, chưa kiểm |
| A03 Chèn mã | ORM có tham số; tìm kiếm thoát `%` `_`; giao diện không dùng `innerHTML`; tin nhắn có thẻ HTML hiện dạng chữ | 47/47 kiểm tra hành trình |
| A04 Thiết kế | Bốn mắt khi duyệt (tự duyệt tắt mặc định), số liệu cũ bị chặn gửi duyệt, đồng ý dữ liệu bắt buộc | Kiểm thử |
| A05 Cấu hình | Đầu trả về bảo mật đủ; không có trang tài liệu API công khai | `curl -I` |
| A06 Thư viện | Phiên bản ghim trong `requirements.txt` | **Chưa quét lỗ hổng**: máy không có `pip-audit` và không tải công cụ mới khi chưa được phép |
| A07 Xác thực | Khóa 15 phút sau 5 lần sai; không lộ tài khoản có tồn tại; Google chỉ vào tài khoản có sẵn khớp email đã xác minh | Kiểm thử; Google chưa kiểm với khóa thật |
| A08 Toàn vẹn | Khóa idempotency cho thao tác ghi; trạng thái bản tư vấn chỉ đi một chiều | 4 lệnh duyệt đồng thời: 1 thành công, 3 bị từ chối |
| A09 Nhật ký | Nhật ký thao tác không có chức năng xóa; mã truy vết ở mọi phản hồi | Đọc mã, kiểm thử |
| A10 SSRF | Máy chủ chỉ gọi ra địa chỉ AI và SMTP cấu hình sẵn | Đọc mã |

Quyền riêng tư: dữ liệu chỉ dùng cho một mục đích (`TU_VAN_VON_LUU_DONG`); rút đồng ý làm ngừng đánh giá và soạn tư vấn, doanh nghiệp không còn thấy bản cũ; mã đặt lại mật khẩu không hiện cho quản trị viên. Chưa có: thời hạn lưu và xóa dữ liệu sau khi rút đồng ý, danh sách bên xử lý, quy trình yêu cầu của chủ thể dữ liệu (OPEN_QUESTIONS mục 1 và phản biện nghiệp vụ). Không tuyên bố hệ thống tuân thủ pháp luật hay đạt chứng nhận nào: việc đó cần pháp chế và đánh giá độc lập.

## 5. Hiệu năng

Máy phát triển Windows, một tiến trình uvicorn, SQLite `var/e2e.db`, đo bằng `httpx` (20 lần tuần tự mỗi điểm, rồi tải đồng thời).

| Chỉ số | Trước | Sau |
|---|---|---|
| Danh sách hồ sơ, p50 | 67 ms (8 dòng) | 31 ms (10 dòng) |
| Đọc đồng thời 10 luồng | 38 yêu cầu/giây, p95 682 ms | 62 yêu cầu/giây, p95 338 ms |
| Đọc đồng thời 25 luồng | 37 yêu cầu/giây, p95 1.419 ms | 58 yêu cầu/giây, p95 708 ms |
| Chạy đánh giá (gồm 7 lần tính độ nhạy) | không đo trước khi thêm độ nhạy | p50 76–127 ms, 5 lần đồng thời đều 201 |
| Các điểm đọc khác (chi tiết hồ sơ, kết quả, hàng chờ, thông báo, trang doanh nghiệp, quản trị) | — | p50 15–30 ms |

Lỗi dưới tải: 0. Ghi đồng thời bị giới hạn bởi SQLite một người ghi; quy mô lớn hơn cần PostgreSQL (chưa kiểm). Chưa đặt ngưỡng nghiệm thu hiệu năng với VietHung; số trên là mốc để so.

## 6. Kết quả kiểm thử

- Kiểm thử tự động: **165/165 đạt** (AI 17, API 58, miền 46, cổng 36, khởi động 8), chạy lại sau khi sửa các phát hiện của kiểm định độc lập và hội đồng giám khảo.
- Đối chiếu luyện tập 50/50, 684/684; kiểm toán 1.350 hồ sơ 0 vi phạm; chất lượng dữ liệu 0 lỗi toàn vẹn; dataset 27/27 file trùng mã băm trước và sau.
- Hành trình trên máy chủ chạy thật: phân quyền và thao tác bất thường 39/39; đăng ký → duyệt → gửi file → đồng ý → đánh giá → số liệu cũ bị chặn → quên mật khẩu → khóa → rút đồng ý → nội dung độc hại 47/47. Lần chạy đầu 46/47: lỗi nằm ở kịch bản (dùng lại phiên đã bị thu hồi khi khóa), đã sửa kịch bản, hệ thống không đổi.
- Giao diện: công cụ quét (tràn ngang, tương phản, chữ dưới 12 px, ô nhập không nhãn, nút không tên, tiêu đề trùng, nút thấp hơn 32 px) trên 79 lượt trang: quản trị viên 9 (1280 px), RM 21 (1280 px) và 16 (375 px), doanh nghiệp 9 (375 px), công khai 9 (375 px), RM 15 (768 px). Sau sửa: 0 lỗi; ở 768 px còn bảng cuộn ngang trong khung riêng (chủ đích, có giữ cột nhận diện).
- Thao tác tay trên trình duyệt: chọn file và gửi file sai mẫu; tab, thanh chọn và bảng ở ba khổ; trang chủ, đăng nhập; độ nhạy trong khung kết luận.

## 7. Kiểm định độc lập

Một agent riêng, không viết mã vòng này, kiểm lại các thay đổi bằng cách đọc mã, gọi API trên máy chủ chạy thật với tài khoản doanh nghiệp và RM, và chạy toàn bộ kiểm thử (160/160 đạt, dataset 27/27 trước và sau). Không có lỗi P0 hay P1. Chín phát hiện đều đã sửa và có kiểm thử:

| Mã | Mức | Phát hiện | Xử lý |
|---|---|---|---|
| I1 | P2 | Độ nhạy chỉ báo bước thử đầu tiên làm đổi kết luận; 146/300 hồ sơ đổi ở một mức nằm giữa hai bước, nên "đổi ở 10%" dễ bị đọc là "an toàn tới 9%" | Ghi thêm `held_pct`; giao diện ghi "giữ nguyên khi thấp hơn X%, chuyển thành … ở mức thấp hơn Y%"; kết quả cũ tự suy ra mức giữ |
| I2 | P3 | Chú thích nói "khoản phải thu dùng trả nợ giữ nguyên", nhưng với dataset toàn bộ dòng thu tuần giảm đều (chỉ lịch Excel mới giữ khoản phải thu) | Sửa chú thích và docstring cho đúng |
| I3 | P3 | Số hóa đơn tự chứa "#" bị coi là dòng thu thường | So khớp cả số hóa đơn đầy đủ lẫn phần trước dấu "#" cuối |
| I4 | P2 | `restore` chỉ dò web ở cổng 8000–8010; web chạy cổng khác thì có thể ghi đè CSDL đang dùng | Khôi phục bằng API backup trong khóa ghi độc quyền; CSDL đang bận thì dừng |
| I5 | P3 | URL SQLite có tham số hoặc `sqlite+pysqlite` không đọc được | Đọc URL bằng `sqlalchemy.engine.make_url` |
| I6 | P3 | Sao lưu lỗi giữa chừng để lại file dở, lần sau bị từ chối "đã có" | Ghi file tạm, kiểm toàn vẹn rồi mới đổi tên |
| I7 | P3 | HSTS cố định `includeSubDomains` | Thêm `HSTS_SUBDOMAINS` (mặc định tắt) và kiểm thử cả hai trường hợp |
| I8 | P2 (có từ trước) | "Đến nội dung chính" bị bộ định tuyến coi là trang: khách bị đưa về đăng nhập | Chuyển focus, không đổi địa chỉ |
| I9 | P3 | Một số màu `rgba()` còn viết thẳng ngoài `:root` | Token hóa; kiểm thử chặn `rgba(` ngoài `:root` |

Đã kiểm, không phải lỗi: doanh nghiệp không lấy được `sensitivity` hay `override_reason` qua bất kỳ API nào của mình (tin nhắn, thông báo, lịch sử bản tư vấn, file tải lên); danh sách hồ sơ khớp trang chi tiết (29 lần so); tìm kiếm thoát ký tự đặc biệt; phân trang bị chặn trong giới hạn; `inflow_sensitivity` không sửa số liệu gốc (so sâu trước và sau trên 300 hồ sơ), thêm khoảng 58 ms mỗi lần đánh giá.

## 8. Còn tồn tại và cần người xác nhận

1. Quyết định chính sách: nguồn trả nợ chỉ có trong dự báo (OPEN_QUESTIONS mục 4), ngưỡng nợ/EBITDA (mục 5), phương án phủ 45–70% (mục 0), xử lý kết luận khi độ nhạy thấp (mục 8).
2. Pháp chế: nơi đặt dịch vụ AI (mục 7); thời hạn lưu, xóa dữ liệu sau khi rút đồng ý, bên xử lý, quyền của chủ thể dữ liệu.
3. Chưa kiểm được trên máy này: SMTP và Google với tài khoản thật; mô hình AI thật; PostgreSQL; HTTPS qua reverse proxy; quy trình CI trên GitHub; quét lỗ hổng thư viện; trình duyệt Firefox và Safari (đã kiểm Chromium; luật giữ cột khi cuộn dùng `:has`, cần Firefox 121 trở lên).
4. Chưa có kiểm thử giao diện tự động chạy trong trình duyệt (dự án không dùng Node); giao diện được kiểm bằng công cụ quét chạy tay và kiểm thử đọc mã nguồn CSS/JS.
5. Dữ liệu thử `var/e2e.db` có thêm doanh nghiệp tự đăng ký KH00002–KH00006 và các lần đánh giá lại sinh ra trong lúc kiểm.

## 9. Đề xuất Go/No-Go

Đề xuất: **Go cho UAT nội bộ trên dữ liệu giả lập; No-Go cho Pilot với dữ liệu khách hàng thật.**

Điều kiện để chuyển sang Pilot:

1. Quyết định chính sách ở mục 8.1.
2. Pháp chế duyệt mục 8.2.
3. Chạy được trên hạ tầng thật: HTTPS qua reverse proxy, PostgreSQL nếu nhiều người dùng, SMTP thật.
4. Quét lỗ hổng thư viện sạch.
5. CI chạy xanh trên GitHub.
6. Chạy thử trợ lý AI với mô hình thật và đo tỷ lệ bị từ chối.

Đánh giá theo tiêu chí chấm của đề bài: `docs/06-testing/DANH_GIA_GIAM_KHAO.md`.
