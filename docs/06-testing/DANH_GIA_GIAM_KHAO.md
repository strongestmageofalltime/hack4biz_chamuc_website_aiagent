# Đánh giá theo góc nhìn hội đồng giám khảo (23/12/2026)

Đối chiếu sản phẩm với đề bài gốc "Tổng hợp đề Vòng 2 – Chủ đề 1" (23 trang, ngoài repo). Thang điểm dùng đúng **tiêu chí chính thức của đề bài, Part C**: Business Analysis 30%, Solution Design Quality 25%, MVP/Feature Quality 25%, Technical Documentation & Presentation 20%. Điểm là ước lượng của nhóm kiểm định, không phải điểm của ban tổ chức.

Vòng 2 **không demo trực tiếp**: giám khảo chấm video, repo, slide và tài liệu; ban tổ chức không chạy sản phẩm. Vì vậy ưu tiên sửa những gì giám khảo đọc được trong repo, rồi mới tới tính năng.

Ba giai đoạn:

1. Chấm hiện trạng: nhóm kiểm định tự chấm.
2. Sửa và kiểm thử.
3. Chấm lại: một agent độc lập, không tham gia sửa, chấm lại từ đầu mà không xem điểm giai đoạn 1.

## 1. Ma trận yêu cầu đề bài ↔ hệ thống

| Mục đề bài | Yêu cầu | Trước | Sau | Bằng chứng |
|---|---|---|---|---|
| 2.1 Analyze | Dòng tiền vào/ra, phải thu/phải trả, chi phí, tài trợ hiện có, hạn mức chưa dùng, nguyên nhân rủi ro thanh khoản | Đạt | Đạt | Tab "Số liệu", "Dòng tiền" (mục "Dấu hiệu gây thiếu tiền", `recommend._causes`) |
| 2.1 Forecast | Có thiếu không, khi nào, bao nhiêu, bao lâu, giả định; thiếu thật tách khỏi buffer | Đạt | Đạt | "Thiếu tiền thật" tách khỏi "Nhu cầu gồm tiền dự phòng"; định nghĩa B(k) khớp 50/50 tập luyện tập |
| 2.1 Evaluate | So sánh điều kiện đủ, số tiền, chi phí, thời gian giải ngân, kỳ hạn, tài sản bảo đảm, hồ sơ, rủi ro, có phi tín dụng | Đạt | Đạt | "So sánh phương án", "Điều kiện sản phẩm", bảng biện pháp không vay |
| 2.1 Recommend | Nên vay không, số tiền, thời điểm, sản phẩm hoặc hành động khác, nguồn trả nợ có tên và ngày, rủi ro, lý do, hồ sơ, lợi ích | Một phần | Một phần | Kết luận "Không nên vay" trước đây không nêu hành động khác (G2, đã sửa). Còn mở: 522/1.111 kết luận vay có nguồn trả nợ chỉ nằm trong dự báo, chưa là hóa đơn có tên. Hệ thống ghi thành điều kiện RM phải xác minh; đổi kết luận chờ VietHung (OPEN_QUESTIONS mục 4) |
| 2.2 | Phương án VPBank gần nhất, so sánh, điều gì làm nó tốt hơn; nếu không có thì điều kiện chặn | Đạt, lỗi hiển thị | Đạt | Thẻ "Phương án VPBank gần nhất" có chênh lệch chi phí và lãi hòa vốn. Lỗi in chữ "0" trong thẻ của SME0009 (G1, đã sửa) |
| 2.3 | Người duyệt hiển thị rõ trước khi đến khách hàng | Đạt | Đạt | Luồng soạn → trình → duyệt → công bố; tự duyệt tắt mặc định |
| 2.3 | Không ngụ ý khoản vay đã duyệt; không giải ngân, không giao dịch, không ký | Đạt | Đạt | Không có chức năng giải ngân; AI bị chặn câu "đã được duyệt"; dòng miễn trừ trong bản tư vấn |
| 2.3 | Ghi nhận đồng ý cho CIC và dữ liệu | Đạt | Đạt | Đồng ý có hạn, rút được; thiếu đồng ý thì chặn đánh giá |
| 2.3 | Che dữ liệu cá nhân trong prompt, log, video | Đạt (prompt, log) | Đạt (prompt, log) | `ai.mask`, `test_prompts_carry_no_identity`. Video: nhóm tự kiểm khi quay |
| 2.3 | Mọi con số truy vết được | Đạt | Đạt | Mã dẫn chứng `E…` cho mọi số; AI chỉ dùng mã |
| 2.4 | SME0009, SME1091, SME0007, hồ sơ tự chọn | Một phần | Đạt | SME0007 thiếu "đề xuất gì thay thế" (G2, đã sửa). Hồ sơ tự chọn: SME1332 hộ kinh doanh |
| 2.5 #7 | API Specification | Đạt | Đạt | `docs/03-api/API.md` |
| 2.5 #8 | Prompt Engineering Document khớp code | **Thiếu** | Đạt | `docs/04-ai/PROMPT_ENGINEERING.md` (G3), có kiểm thử báo lỗi khi tài liệu lệch mã |
| 2.5 #9 | Source code kèm commit hash | Một phần | Một phần | Kho chỉ có commit đầu; thay đổi chưa commit. VietHung commit và ghi hash khi nộp |
| 2.5 #10 | README: cài đặt, giả định, hạn chế, Testing 4 tình huống, edge case | Một phần | Đạt | Trước đây thiếu mục giả định, dữ liệu mô phỏng và tình huống biên (G4, đã thêm); yêu cầu Python 3.14 chưa từng được kiểm thử (G5, đã sửa) |
| 2.5 #1–6, #11, 2.6, 2.7 | Slide, BRD, sơ đồ, use case, wireframe, sequence, video, business case | Ngoài repo | Ngoài repo | Có file trong thư mục tải về của nhóm; vòng này không chấm nội dung các file đó |

## 2. Giai đoạn 1: chấm hiện trạng (trước khi sửa)

| Mảng | Trọng số | Điểm /10 | Căn cứ | Bị trừ vì |
|---|---|---|---|---|
| Business Analysis | 30% | 7,0 | Luật Phụ lục A khớp 684/684; phương pháp ghi trong DECISION_LOG; phản biện nghiệp vụ 21 mục | Tham số rải ở nhiều tài liệu; repo không có nghiên cứu thị trường có ngày tháng (nằm trong BRD ngoài repo); nguồn trả nợ "chỉ trong dự báo" chưa xử lý |
| Solution Design Quality | 25% | 7,5 | AI chỉ dùng mã dẫn chứng, có bước kiểm chứng, không tự tính; người duyệt; đồng ý dữ liệu | AI chưa chạy với mô hình thật; kết luận nhạy với sai số dự báo mà không cho người dùng biết (đã thêm độ nhạy ở vòng trước) |
| MVP / Feature Quality | 25% | 7,0 | 4 tình huống chạy trọn luồng; 160 kiểm thử | SME0007 không có hành động thay thế; chữ "0" lạ trên SME0009, một trong ba hồ sơ bắt buộc; nút "Đến nội dung chính" đẩy người dùng về đăng nhập |
| Documentation & Presentation | 20% | 6,0 | README có 4 tình huống với số thật; runbook | Thiếu Prompt Engineering Document (sản phẩm bắt buộc số 8); thiếu mục giả định và tình huống biên; hướng dẫn cài Python 3.14 không khớp môi trường kiểm thử |
| **Tổng có trọng số** | | **6,9 /10** | | |

## 3. Giai đoạn 2: vấn đề bị trừ điểm và cách sửa

| Mã | Mức | Vấn đề | Nguyên nhân gốc | Sửa | Kiểm chứng |
|---|---|---|---|---|---|
| G1 | P1 | Thẻ "Phương án VPBank gần nhất" của SME0009 in chữ "0" | `alt.blocking.length && h(...)` trả 0 khi danh sách rỗng, và 0 được vẽ thành chữ | `> 0`; kiểm thử quét mọi file JS tìm mẫu này | Trình duyệt: hết chữ "0". `test_no_bare_length_guard_renders_zero` hỏng khi đưa lỗi trở lại |
| G2 | P1 | "Không nên vay" không nói nên làm gì (SME0007, SME0193, SME0403) | Bộ tính chỉ tính biện pháp dời ngày hóa đơn; hồ sơ không có hóa đơn dời được thì danh sách rỗng | Bộ tính 1.2.0 thêm "Việc nên làm thay cho khoản vay": xử lý nợ quá hạn, vốn chủ đủ bù thiếu thật, mức cải thiện EBITDA mỗi tháng để hòa vốn, thu hồi phải thu quá hạn, đàm phán đối tác. Mọi số có mã dẫn chứng; hiện ở trang RM và bản tư vấn. Không đổi kết luận, không thêm ngưỡng | SME0007: 3.076.525.000 đồng vốn chủ; 231.012.667 đồng/tháng; 192.864.000 đồng phải thu quá hạn. `test_do_not_borrow_says_what_to_do_instead`; kiểm toán 1.350 hồ sơ: phân bố kết luận không đổi (1.111 / 120 / 117 / 2), 0 vi phạm |
| G3 | P1 | Thiếu Prompt Engineering Document | Chưa viết | `docs/04-ai/PROMPT_ENGINEERING.md` sinh từ chính `ai.py`, `config.py`: mô hình, tham số, lời nhắc nguyên văn, công cụ, guardrail, ví dụ, tình huống biên | `test_prompt_document_matches_code` hỏng khi sửa thử `max_tokens` trong tài liệu |
| G4 | P2 | README thiếu giả định, dữ liệu mô phỏng, tình huống biên | Viết README theo luồng sử dụng | Thêm mục "Tình huống biên" (SME0131, SME0193, SME0403, SME1245 với số thật) và "Giả định và dữ liệu mô phỏng" (nguồn dữ liệu, tích hợp chưa có và chỗ thay, lãi suất, hộ kinh doanh không có báo cáo tài chính, gốc vay hiện hữu) | Số liệu lấy từ bộ tính chạy trên dataset |
| G5 | P2 | `MO_WEB.bat` đòi Python 3.14, mọi kiểm thử chạy 3.12 | Đặt phiên bản theo máy một thành viên | Nhận 3.12 trở lên | Chạy thử đoạn dò phiên bản trên máy chỉ có 3.12: chọn đúng `py -3.12` |
| G6 | P2 | Độ nhạy báo "đổi ở 10%" trong khi thực tế đổi ở 6% | Chỉ thử 7 mức | Báo cả mức cuối còn giữ và mức đã đổi | Kiểm thử miền |
| G7 | P2 | Khôi phục CSDL có thể ghi đè khi web chạy ở cổng lạ | Chỉ dò cổng 8000–8010 | Khôi phục bằng API backup trong khóa ghi; dừng nếu CSDL đang được dùng | `test_restore_refuses_database_in_use_and_parses_sqlite_urls` |
| G8 | P2 | "Đến nội dung chính" bị bộ định tuyến coi là trang | Liên kết `#main` trùng cơ chế định tuyến bằng `#` | Chuyển focus, không đổi địa chỉ | `test_skip_link_moves_focus_without_routing` |
| G9 | P3 | HSTS cố định `includeSubDomains`; sao lưu hỏng để lại file dở; URL SQLite có tham số không đọc được; một số `rgba` chưa thành token | Kiểm định độc lập | Thêm `HSTS_SUBDOMAINS` (mặc định tắt); ghi file tạm rồi đổi tên; đọc URL bằng SQLAlchemy; token hóa | Kiểm thử tương ứng |

Không sửa, cần người quyết:

- Nguồn trả nợ chỉ có trong dự báo (522/1.111 hồ sơ được khuyên vay): giữ "Nên vay, kèm điều kiện" hay đổi thành "Cần xác minh nguồn trả nợ" (OPEN_QUESTIONS mục 4). Đây là thay đổi chính sách đề xuất, có thể ảnh hưởng điểm "nguồn trả nợ có tên và ngày" của đề bài mục 2.1.
- Phương án phủ 45–70% nhu cầu: giữ "Không nên vay" hay thêm kết luận vay một phần kèm vốn chủ như luật tham chiếu (OPEN_QUESTIONS mục 0).
- Đặt dự phòng sai số dự báo khi độ nhạy thấp (OPEN_QUESTIONS mục 8).

## 4. Giai đoạn 3: hội đồng độc lập chấm lại

Agent độc lập (không tham gia sửa) đọc toàn bộ đề bài, repo, tài liệu ngoài repo trong thư mục tải về, và gọi API trên máy chủ chạy thật (chỉ GET). Chấm sau khi các sửa G1–G9 đã vào mã.

| Mảng | Trọng số | Giai đoạn 1 (tự chấm, trước sửa) | Giai đoạn 3 (độc lập, sau sửa) | Ghi chú |
|---|---|---|---|---|
| Business Analysis | 30% | 7,0 | 6,5 | Số liệu BRD và slide lệch MVP; chưa phỏng vấn người dùng; đầu vào business case là ước tính |
| Solution Design Quality | 25% | 7,5 | 6,0 | AI chưa chạy mô hình thật; khi chọn phương án vay, khách hàng không thấy biện pháp không vay rẻ hơn (SME1091) |
| MVP / Feature Quality | 25% | 7,0 | 7,0 | Đủ 4 tình huống, chặn vay ở máy chủ, không lộ dữ liệu; trừ vì nguồn trả nợ chỉ trong dự báo, hộ kinh doanh vẫn bị yêu cầu báo cáo tài chính, hồ sơ demo đánh giá bằng hai phiên bản bộ tính |
| Documentation & Presentation | 20% | 6,0 | 4,5 | Repo tốt; tài liệu ngoài repo mô tả bản khác (tên CapWise, TypeScript, SME1321, số cũ); còn chỗ trống "[điền hash]"; chưa thấy video |
| **Tổng** | | **69/100** | **61/100** | |

Điểm giảm không có nghĩa sản phẩm kém đi. Giai đoạn 1 chưa mở các tài liệu ngoài repo; giai đoạn 3 mở và thấy chúng lệch MVP. Theo nguyên tắc "không tự nâng điểm khi chưa chứng minh", bảng giữ điểm độc lập làm điểm chính thức.

Không lộ dữ liệu giữa khách hàng: RM nhận 404 với hồ sơ không được phân công; doanh nghiệp nhận 403 với mọi API của RM; quản trị viên nhận 403 với nội dung hồ sơ. Không có chức năng giải ngân, ký hay chuyển tiền.

Việc cần làm trước khi nộp (ngoài phần mềm, do nhóm làm):

1. Sinh lại mọi con số trong BRD, slide và kịch bản video từ bộ tính hiện tại:
   - SME0009: chi phí 287,8 triệu đồng, lãi hòa vốn 12,92%;
   - SME1091: chi phí 112,1 triệu đồng, một hóa đơn, ngày 11/02/2027.
2. Dùng một tên sản phẩm duy nhất, CapitalFlow AI.
3. Thống nhất hồ sơ tự chọn: README dùng SME1332; tài liệu ngoài repo dùng SME1321.
4. Sửa BRD mục 6.3 về gốc vay hiện hữu: dự báo chưa gồm trả gốc.
5. Điền commit hash và link video vào slide 1 và README.
6. Đánh giá lại 4 hồ sơ demo bằng bộ tính 1.2.0 trước khi quay video.

Việc phần mềm, chờ quyết định của Product Owner:

- Nguồn trả nợ chỉ có trong dự báo: chuyển thành "Cần xác minh nguồn trả nợ".
- Cho khách hàng thấy biện pháp không vay rẻ hơn phương án vay đã chọn.
- Bảng so sánh thêm cột tài sản bảo đảm, hồ sơ và số ngày giải ngân.
- Mở rộng bộ chặn câu ngụ ý đã duyệt sang "chắc chắn vay được", "sẽ được giải ngân".

## 5. Câu hỏi giám khảo có thể đặt và cách trả lời bằng bằng chứng

| Câu hỏi | Trả lời bằng | Ở đâu |
|---|---|---|
| AI ở đây làm gì ngoài đọc lại bảng số? | AI chọn công cụ để tìm nguyên nhân, nêu dữ liệu còn thiếu, chạy kịch bản tiền về trễ RM đã xác nhận. Mọi số do máy chủ điền từ mã dẫn chứng, nên AI không thể bịa số | `docs/04-ai/PROMPT_ENGINEERING.md`, `test_ai.py` |
| Nếu AI trả lời sai hoặc có hại thì sao? | Bị chặn trước khi hiển thị (số tự viết, mã lạ, ngụ ý đã duyệt), sửa 1 lần, sai tiếp thì không hiện. AI không đến tay khách hàng | Prompt doc mục 5 |
| Vì sao tin được con số nhu cầu vốn? | Khớp định nghĩa vị thế tiền tham chiếu 50/50 và kiểm toán độc lập 1.350/1.350 hồ sơ; mỗi số bấm được để xem công thức và nguồn | `check_practice.py`, `audit_dataset.py` |
| Dự báo sai 5% thì kết luận còn đúng không? | Không chắc. Thu giảm 5% đổi 45,7% kết luận của dataset; mỗi hồ sơ hiện mức kết luận còn giữ được, để RM thận trọng | `KIEM_DINH_TONG_THE.md` mục 3 |
| Vay cho SME0007 có tài trợ cho khoản lỗ không? | Có, nên hệ thống chặn đề xuất vay (kể cả qua API) và đưa 4 việc thay thế có số cụ thể | README, SME0007 |
| Sản phẩm VPBank có được ưu tiên không công bằng không? | Không. VPBank xếp sau MB ở SME0009; hệ thống cho biết VPBank đắt hơn bao nhiêu và lãi bao nhiêu thì bằng giá | Thẻ "Phương án VPBank gần nhất" |
| Hộ kinh doanh không có báo cáo tài chính thì đánh giá thế nào? | Bộ tính chỉ cần dòng tiền, công nợ, doanh thu 12 tháng; SME1332 là ví dụ | README, mục Giả định |
| Dữ liệu khách hàng có lộ sang nhau không? | Quyền kiểm ở máy chủ theo phân công; doanh nghiệp gọi API của doanh nghiệp khác nhận 403/404; đã kiểm 39 + 47 kịch bản trên máy chủ chạy thật | `NGHIEM_THU.md`, `KIEM_DINH_TONG_THE.md` |
| Khoản vay hiện hữu trả gốc thì sao? | Dự báo của dataset chỉ có lãi; mọi khuyến nghị vay ghi rủi ro này và yêu cầu xác nhận lịch trả gốc | Rủi ro trong khuyến nghị |
| Lãi suất lấy ở đâu? | Chỉ thấu chi hóa đơn điện tử VPBank có lãi công khai; còn lại là mức trần danh mục minh họa, kèm "Xin báo giá thật"; RM nhập báo giá thì tính lại | README, mục Giả định |
| Triển khai thật cần gì? | Mục 6 dưới đây | |

Câu khó trả lời: "522 hồ sơ được khuyên vay mà nguồn trả nợ chỉ là một con số trong dự báo, có đúng tinh thần 'nguồn trả nợ có tên và ngày' không?" Trả lời trung thực: hệ thống không giấu điều này, nó thành điều kiện bắt buộc RM xác minh trước khi trình duyệt; việc đổi kết luận đang chờ quyết định của Product Owner.

## 6. Mức độ sẵn sàng

| Mức | Đánh giá | Còn thiếu |
|---|---|---|
| Demo-ready | **Đạt** | Quay video từ CSDL sạch `var/capitalflow.db`, không dùng `var/e2e.db` (có các doanh nghiệp thử "Cơ khí Minh Phát …" sinh ra khi kiểm thử căng thẳng). Commit và ghi hash trước khi quay |
| Pilot-ready (người dùng thật, dữ liệu thật, có kiểm soát) | **Chưa đạt** | Phần mềm sửa được: kiểm PostgreSQL, chạy sau HTTPS, quét lỗ hổng thư viện, CI chạy trên GitHub, giới hạn tần suất đăng ký và quên mật khẩu. Cần ngân hàng hoặc pháp chế: tích hợp CIC, core banking, hóa đơn điện tử; pháp chế duyệt nơi đặt dịch vụ AI và thời hạn lưu dữ liệu; quản lý rủi ro duyệt ngưỡng phủ 70%, xử lý nguồn trả nợ chỉ trong dự báo và độ nhạy; danh mục sản phẩm và lãi suất thật |
| Production-ready | **Chưa đạt** | Toàn bộ điều kiện Pilot, cộng: đánh giá an toàn thông tin độc lập, kiểm thử tải trên hạ tầng thật, giám sát và cảnh báo, quy trình sự cố, phê duyệt mô hình theo quy định nội bộ của ngân hàng |

Hệ thống không tuyên bố tuân thủ pháp luật hay đạt chứng nhận nào.
