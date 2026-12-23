# Kết quả chạy `scripts/qa_e2e.py` (2026-12-23T21:06:11)

Máy chủ `http://127.0.0.1:8010`, cơ sở dữ liệu thử `var/e2e.db`. 36/36 PASS, 0 FAIL.

| ID | Yêu cầu | Phân hệ | Vai trò | Mục tiêu | Kết quả mong đợi | Kết quả thực tế | Trạng thái | ms |
|---|---|---|---|---|---|---|---|---|
| TC-G01 | NFR-OPS | Vận hành | Khách | Kiểm tra sức khỏe máy chủ | 200, status ok | 200 ok | PASS | 28 |
| TC-G02 | NFR-SEC | Bảo mật | Khách | Tiêu đề bảo mật trên trang chủ | CSP, nosniff, frame-ancestors/X-Frame-Options, Referrer-Policy | đủ tiêu đề | PASS | 2416 |
| TC-G03 | NFR-SEC | Phân quyền | Khách | API cần đăng nhập trả 401 | 401 cho /smes, /my/company, /admin/overview, /support/inbox | {"/smes": 401, "/my/company": 401, "/admin/overview": 401, "/support/inbox": 401, "/smes/SME0009/messages": 401} | PASS | 52 |
| TC-G04 | FR-AUTH | Đăng nhập | Khách | Sai mật khẩu và tên lạ báo cùng một thông điệp | 401 LOGIN_FAILED, cùng nội dung, không lộ tài khoản tồn tại | 401/401, cùng thông điệp=True | PASS | 812 |
| TC-G05 | FR-REG | Đăng ký | Khách | Đăng ký thiếu đồng ý chính sách hoặc mã số thuế sai bị từ chối | 422 cho cả hai | 422 INVALID_INPUT; 422 POLICY_REQUIRED | PASS | 33 |
| TC-G06 | FR-AUTH | Quên mật khẩu | Khách | Quên mật khẩu không cho biết tài khoản có tồn tại | Cùng mã trả và nội dung cho tên có thật và tên lạ | 202/202, nội dung giống=True | PASS | 102 |
| TC-G07 | NFR-SEC | CSRF | SME | Lệnh ghi thiếu X-CSRF-Token bị chặn | 403 | 403 CSRF | PASS | 31 |
| TC-G08 | FR-AUTH | Google | Khách | Đăng nhập Google khi chưa cấu hình báo rõ | options.google=false; /auth/google/start không chuyển sang Google | google=False, start=404 | PASS | 11 |
| TC-A01 | BR-2.4-SME0009 / 2.1 / 2.2 | Bộ tính | RM | SME0009: thiếu thật tách khỏi dự phòng, phương án đứng đầu, phương án VPBank gần nhất | thiếu 4.959.512.000; dự phòng 345.848.000; cần 5.306.000.000; P-MB-WC chi phí 287.759.644; P-VPB-REV +37.868.849, hòa vốn 12,92% | thiếu 4959512000, dự phòng 345848000, cần 5306000000, ['P-MB-WC'] 287759644, VPBank +37868849 hòa vốn 0.1292, bộ tính 1.2.0 | PASS | 106 |
| TC-A02 | BR-2.4-SME1091 / 2.1 | Bộ tính | RM | SME1091: chỉ VPBank, nguồn trả nợ có tên và ngày, biện pháp không vay | mọi sản phẩm xét là VPBank; P-VPB-FACT; nguồn trả AR-SME1091-0061 ngày 2027-02-11; chi phí 112.095.616; có biện pháp không vay | nhà cung cấp {'VPBank'}; ['P-VPB-FACT']; nguồn AR-SME1091-0061 2027-02-11; chi phí 112095616; 5 biện pháp không vay | PASS | 77 |
| TC-A03 | BR-2.4-SME0007 | Bộ tính | RM | SME0007: không nên vay, có việc nên làm thay, chặn đề xuất vay ở máy chủ | do_not_borrow; 4 việc nên làm thay; tạo bản tư vấn với phương án vay trả 422 | do_not_borrow; việc thay: ['owner_funds', 'fix_margin', 'collect_overdue', 'partner_terms']; tạo tư vấn vay: 422 BLOCKED_OPTION | PASS | 227 |
| TC-A04 | BR-2.4-tự chọn / Phụ lục C | Bộ tính | RM | SME1332 hộ kinh doanh: không loại vì thiếu báo cáo tài chính, có biện pháp lùi hạn trả | borrow_with_conditions; thiếu 403.672.000; cần 434.000.000; có defer_payable AP-SME1332-0035 | borrow_with_conditions; thiếu 403672000; cần 434000000; lùi hạn AP-SME1332-0035: True | PASS | 66 |
| TC-A05 | BR-2.1 truy vết | Bộ tính | RM | Mọi con số trong kết quả có mã dẫn chứng với nguồn và công thức | evidence không rỗng; mỗi mục có label, value, unit, source | 332 mã dẫn chứng trên 4 hồ sơ, thiếu trường: 0 | PASS | 0 |
| TC-A06 | BR-2.3 | Bộ tính | RM | Kết luận và lời văn không ngụ ý khoản vay đã được duyệt | không có cụm 'đã được duyệt', 'chắc chắn được cấp', 'sẽ được giải ngân' trong kết quả | 0 cụm vi phạm | PASS | 3 |
| TC-S01 | FR-SME / BR-2.3 | Cổng doanh nghiệp | SME | Doanh nghiệp chỉ thấy hồ sơ của mình | /my/company = SME1091; /smes/SME0009 403; /smes/SME0009/messages 404; /assessments 403 | hồ sơ SME1091; {'smes/SME0009': 403, 'messages SME0009': 404, 'assessment': 403, 'advices': 403, 'uploads(staff)': 403} | PASS | 93 |
| TC-S02 | BR-2.3 | Bản tư vấn | SME | Bản tư vấn doanh nghiệp đọc không có lý do nội bộ và độ nhạy | không có override_reason, sensitivity; có disclaimer | phiên bản 7; khóa nội bộ: [] | PASS | 26 |
| TC-S03 | FR-UPLOAD | Dữ liệu doanh nghiệp gửi | SME | Hồ sơ dữ liệu ban tổ chức không nhận file; file không phải xlsx bị từ chối | 409 DATASET_CASE | 409 DATASET_CASE | PASS | 31 |
| TC-C01 | FR-CHAT-AI | Tư vấn trực tuyến | SME | Câu chào được trợ lý trả lời ngay, không chuyển RM | 1 tin AI outcome trả lời; trạng thái AI | ['SME', 'AI']; trạng thái AI | PASS | 165 |
| TC-C02 | FR-CHAT-AI / BR-2.3 | Tư vấn trực tuyến | SME | Trợ lý giải thích bản tư vấn đã công bố kèm câu miễn trừ | Có 'bản tư vấn số', 'không phải quyết định cấp tín dụng' | Theo bản tư vấn số 7 công bố ngày 23/12/2026: kết luận «Nên vay, kèm điều kiện». Phương án đề xuất: Bao thanh toán nội địa VPBank (VPBank), số tiền 4.035.000.00 | PASS | 103 |
| TC-C03 | FR-CHAT-AI | Tư vấn trực tuyến | SME | Câu ngoài phạm vi không bị trả lời bừa mà chuyển RM | Chuyển chuyên viên lý do NO_BASIS; AI không bịa | trạng thái WAITING_RM, lý do NO_BASIS | PASS | 156 |
| TC-C04 | FR-CHAT-STATE | Tư vấn trực tuyến | SME | Đang chờ RM thì trợ lý không trả lời chen | Chỉ có tin của SME | ['SME']; WAITING_RM | PASS | 96 |
| TC-C05 | FR-HANDOFF | Hộp thư RM | RM | RM thấy yêu cầu đứng đầu hộp thư kèm tóm tắt câu đã hỏi | WAITING_RM đứng đầu; summary.questions chứa câu ngoài phạm vi | đầu hộp thư SME1091 WAITING_RM; câu hỏi trong tóm tắt: 4 | PASS | 142 |
| TC-C06 | FR-COPILOT | Trợ lý cho RM | RM | Trợ lý cho RM trả bản nháp nhưng không gửi gì cho doanh nghiệp | Số tin doanh nghiệp thấy không đổi; nháp không ngụ ý đã duyệt | tin trước 76, sau 76; nguồn nháp rules; 2 lưu ý | PASS | 121 |
| TC-C07 | FR-HANDOFF / NFR-PRIV | Hộp thư RM | RM, SME | Tiếp nhận, ghi chú nội bộ, giải quyết; ghi chú không tới doanh nghiệp | accept→RM; note không có trong luồng SME; resolve→RESOLVED | RM → RESOLVED; ghi chú lộ sang SME: False | PASS | 487 |
| TC-C08 | FR-HANDOFF | Tư vấn trực tuyến | SME | Đánh giá ngoài 1–5 bị từ chối; đánh giá hợp lệ một lần | 422 rồi 200 rồi 409 | 422, 200, 409 | PASS | 118 |
| TC-C09 | NFR-SEC | Tư vấn trực tuyến | SME | Tệp đính kèm giả dạng PDF bị từ chối | 422 BAD_FILE | 422 BAD_FILE | PASS | 22 |
| TC-C10 | NFR-SEC | Tư vấn trực tuyến | SME | Nội dung có thẻ HTML được lưu và trả về dạng chữ, không thực thi | body trả về nguyên văn; frontend dùng text node | lưu nguyên văn, chat.js không dùng innerHTML | PASS | 154 |
| TC-R01 | NFR-SEC | Phân quyền | RM | RM không xem được hồ sơ không được phân công | 404 cho hồ sơ ngoài phân công | {"KH00002": 404, "KH00003": 404, "KH00004": 404} | PASS | 113 |
| TC-R02 | NFR-SEC | Phân quyền | Quản trị | Quản trị viên không đọc được số liệu tài chính và hội thoại | 403 cho /smes/SME0009, tin nhắn, đánh giá | {"sme": 403, "messages": 403, "assessment": 403, "inbox": 403} | PASS | 89 |
| TC-R03 | FR-ADMIN | Quản trị | Quản trị | Thống kê tư vấn trực tuyến không chứa nội dung tin | Có các chỉ số; không có chuỗi nội dung tin | 200; câu AI 17, tự trả lời 0.5294 | PASS | 45 |
| TC-R04 | NFR-AUDIT | Nhật ký | Quản trị | Thao tác tư vấn trực tuyến có trong nhật ký | HANDOFF_CREATED, HANDOFF_ACCEPTED, HANDOFF_RESOLVED, NOTE_ADDED, COPILOT_USED | 200; thiếu ['ASSESSMENT'] | PASS | 42 |
| TC-R05 | NFR-SEC | Phân quyền | SME | Doanh nghiệp không gọi được API của RM và quản trị | 403 | {"copilot": 403, "notes": 403, "inbox": 403, "stats": 403, "users": 403} | PASS | 59 |
| TC-P01 | NFR-PERF | Hiệu năng | RM | Danh sách hồ sơ: 200 yêu cầu, 10 luồng đồng thời | 0 lỗi; p95 < 1.000 ms | p50 288 ms, p95 477 ms, 32.6 yêu cầu/giây, 0 lỗi | PASS | 8864 |
| TC-P02 | NFR-PERF | Hiệu năng | SME | Hỏi tin mới định kỳ: 300 yêu cầu, 15 luồng | 0 lỗi; p95 < 1.000 ms | p50 380 ms, p95 515 ms, 38.6 yêu cầu/giây, 0 lỗi | PASS | 10379 |
| TC-P03 | NFR-PERF | Hiệu năng | RM | Chạy đánh giá: 10 lần, 2 luồng | 0 lỗi; p95 < 5.000 ms | p50 160 ms, p95 169 ms, 0 lỗi | PASS | 3197 |
| TC-P04 | NFR-CONC | Đồng thời | SME | 10 tin gửi đồng thời khi đang chờ RM: không mất tin, chỉ một yêu cầu mở | 10 tin lưu đủ; đúng 1 yêu cầu WAITING | mã trả {201}; lưu 10/10; trạng thái WAITING_RM | PASS | 3356 |
