# Báo cáo kiểm thử chính thức: CapitalFlow AI

Ngày 23/12/2026. Phiên bản kiểm: bộ tính `1.2.0`, mã nguồn ở commit ghi tại mục 12.

Tài liệu này là báo cáo cuối và là mục lục của hồ sơ kiểm thử. Các vòng trước giữ nguyên ở file riêng, không chép lại:

| Tài liệu | Nội dung |
|---|---|
| Kế hoạch, bộ test case, ma trận truy xuất, nhật ký, sổ lỗi, kết quả | File này, mục 1–11 |
| [TESTING.md](TESTING.md) | Cách chạy, danh sách kiểm thử tự động theo phân hệ |
| [QA_REPORT.md](QA_REPORT.md) | Vòng kiểm thử trải nghiệm theo vai trò (16 lỗi, đã sửa) |
| [NGHIEM_THU.md](NGHIEM_THU.md) | Nghiệm thu độc lập, kiểm thử căng thẳng (7 lỗi, đã sửa) |
| [KIEM_DINH_TONG_THE.md](KIEM_DINH_TONG_THE.md) | Kiểm định trước UAT: dữ liệu, mô hình, bảo mật, hiệu năng (12 lỗi, 11 đã sửa) |
| [DANH_GIA_GIAM_KHAO.md](DANH_GIA_GIAM_KHAO.md) | Tự chấm và chấm độc lập theo tiêu chí giám khảo |
| [evidence/](evidence/) | Bằng chứng: kết quả chạy, nhật ký hồi quy, số đo hiệu năng, ảnh chụp |

## 1. Kế hoạch kiểm thử

**Mục tiêu.** Chứng minh bằng chạy thật rằng phiên bản bàn giao làm đúng yêu cầu đề bài Vòng 2 Chủ đề 1 (mục 2.1–2.4, Phụ lục A, C) và các chức năng dự án tự đặt. Tìm và sửa lỗi trước khi nộp.

**Phạm vi.**

- Bộ tính dòng tiền, điều kiện sản phẩm, xếp hạng.
- Quy trình RM soạn, duyệt, công bố tư vấn.
- Cổng doanh nghiệp, đồng ý dữ liệu, nhập file.
- Tư vấn trực tuyến AI–RM, thông báo, email.
- Quản trị, phân quyền, bảo mật, hiệu năng, giao diện.

**Ngoài phạm vi, có lý do.** Không có thì không kiểm được:

- tích hợp ngân hàng thật;
- CIC thật;
- dịch vụ email thật;
- tài khoản Google OAuth thật;
- khóa mô hình AI thật.

Các mục này ghi rõ ở mục 9.

**Môi trường.**

| Thành phần | Giá trị |
|---|---|
| Máy | Windows 10 Pro 19045, một máy phát triển |
| Máy chủ | Python 3.12 (32-bit), FastAPI, uvicorn một tiến trình, cổng 8010 |
| Cơ sở dữ liệu | SQLite `var/e2e.db` (bản thử, đã chạy migration 0001–0004); kiểm thử tự động dùng cơ sở dữ liệu tạm riêng từng bài |
| Dữ liệu | Gói dữ liệu ban tổ chức 1.1.0, 27 file, mã băm khớp `dataset-sha256.txt` trước và sau kiểm thử; dữ liệu mô phỏng, không phải khách hàng thật |
| Trình duyệt | Trình duyệt Chromium tích hợp trong ứng dụng Claude; khổ 1280×800, 768 và 375×812 |
| AI | Chưa có khóa mô hình: trợ lý chạy bằng luật cố định; đường gọi mô hình kiểm bằng dịch vụ giả lập trong kiểm thử tự động |
| Email | Chưa cấu hình SMTP: thư vào hộp thư đi, kiểm nội dung tại đó |

**Phương pháp.** Theo từng cấp độ:

| Cấp độ | Cách làm | Công cụ |
|---|---|---|
| Đơn vị | Hàm tính thuần, luật điều kiện, phân loại ý định, kiểm lời văn | pytest, `test_domain.py`, một phần `test_ai.py`, `test_support.py` |
| Tích hợp | API qua TestClient với cơ sở dữ liệu thật, giao dịch, migration, AI giả lập | pytest, `test_api.py`, `test_portal.py`, `test_support.py`, `test_start.py` |
| Hệ thống | Gọi máy chủ đang chạy qua HTTP thật, đủ vai trò | `scripts/qa_e2e.py` (36 test case) |
| Đầu cuối | Hành trình doanh nghiệp → AI → RM → quản trị viên trên trình duyệt | Thao tác tay và script quét trang trên trình duyệt |
| Nghiệm thu | Đối chiếu bốn tình huống bắt buộc với README và đề bài; đối chiếu bộ luyện tập của ban tổ chức | `qa_e2e.py` TC-A01–A06, `check_practice.py` |
| Hồi quy | Chạy lại toàn bộ sau mỗi lần sửa | `run_tests.py`, `check_practice.py`, `audit_dataset.py`, `profile_dataset.py`, `verify_dataset.py` |

Kỹ thuật dùng:

- **Phân lớp tương đương và giá trị biên:** điểm đánh giá 0/1/5/6, tệp 5 MB, ngày đồng ý trong tương lai, hạn 30 ngày mở lại.
- **Bảng quyết định:** ý định nào thì trả lời, ý định nào thì chuyển chuyên viên; vai trò × phân công.
- **Chuyển trạng thái:**
  - bản tư vấn: nháp → chờ duyệt → đã duyệt → công bố → rút;
  - hội thoại: AI → chờ RM → RM → đã giải quyết → mở lại.
- **Kiểm thử thăm dò:** trên trình duyệt.

**Tiêu chí đạt.**

- Không còn lỗi P0/P1 mở.
- 100% kiểm thử tự động đạt.
- Bốn tình huống bắt buộc khớp số trong README.
- Dataset không đổi.
- Mọi lỗi đã sửa có kiểm thử chống tái diễn và đã thử lại.

**Thang mức lỗi.**

| Mức | Nghĩa |
|---|---|
| P0 | Sai kết luận tín dụng, lộ dữ liệu giữa khách hàng, mất dữ liệu |
| P1 | Chức năng chính không dùng được |
| P2 | Sai lệch nội dung hoặc thao tác gây hiểu sai |
| P3 | Trình bày, tiếp cận, tiện dụng |

## 2. Ma trận truy xuất yêu cầu

| Mã yêu cầu | Yêu cầu | Nguồn | Test case và kiểm thử tự động | Kết quả |
|---|---|---|---|---|
| BR-2.1 | Dự báo dòng tiền 26 tuần, phát hiện tuần thiếu, tách thiếu thật và dự phòng, truy vết từng con số | Đề bài 2.1 | TC-A01, TC-A05; `test_week_boundaries`, `test_rounding_and_buffer`, `test_episodes_and_recovery`, `test_intraweek_negative_*`, `test_every_evidence_reference_exists`, `test_practice_cash_all_rows` (50/50) | PASS |
| BR-2.2 | So khớp sản phẩm theo điều kiện, xếp hạng theo chi phí và thời điểm, phạm vi VPBank hoặc toàn thị trường | Đề bài 2.2, Phụ lục A | TC-A01, TC-A02; `test_practice_eligibility_all_rows` (684/684), `test_practice_first_reason_all_rows`, `test_factoring_boundaries`, `test_all_reasons_are_listed_in_order`, `test_sme0009_home_bank_alternative` | PASS |
| BR-2.3 | Đầu ra là tư vấn, không phải phê duyệt; RM kiểm trước khi khách thấy | Đề bài 2.3 | TC-A06, TC-S02, TC-C02, TC-C06; `test_full_flow_and_supersede`, `test_draft_cannot_be_published_*`, `test_author_cannot_review_*`, `test_approval_guard_catches_more_phrasings` | PASS |
| BR-2.4a | SME0009: so sánh toàn thị trường, phương án VPBank gần nhất | Đề bài 2.4 | TC-A01; `test_sme0009_home_bank_alternative` | PASS |
| BR-2.4b | SME1091: chỉ VPBank, nguồn trả nợ, tiền về trễ | Đề bài 2.4 | TC-A02; `test_sme1091_loan_and_delays`, `test_quote_and_delay_endpoint` | PASS |
| BR-2.4c | SME0007: không nên vay và việc nên làm thay | Đề bài 2.4 | TC-A03; `test_sme0007_is_do_not_borrow`, `test_do_not_borrow_says_what_to_do_instead`, `test_client_cannot_push_numbers_or_blocked_options` | PASS |
| BR-2.4d | Tình huống tự chọn: hộ kinh doanh | Đề bài 2.4, Phụ lục C | TC-A04; `test_sme1332_household_and_agreed_deferral` | PASS |
| BR-EDGE | Tình huống biên: không thiếu tiền, nợ quá hạn, thiếu dữ liệu, lỗ kéo dài | README, đề bài | `test_missing_core_data_gives_insufficient`, `test_every_case_runs_and_recommendations_are_consistent` (1.350 hồ sơ), `audit_dataset.py` | PASS |
| FR-AUTH | Đăng nhập, khóa sau nhiều lần sai, đổi mật khẩu, quên mật khẩu, phiên hết hạn | Thiết kế | TC-G04, TC-G06; `test_lockout_after_failures`, `test_forgot_and_reset_password`, `test_new_reset_request_cancels_old_link`, `test_expired_session_*` | PASS |
| FR-GOOGLE | Đăng nhập Google | Thiết kế | TC-G08 (chưa cấu hình); `test_google_hidden_without_config`, `test_google_state_and_account_matching` (giả lập nhà cung cấp) | PASS một phần; luồng Google thật BLOCKED |
| FR-REG | Doanh nghiệp tự đăng ký, quản trị viên duyệt | Thiết kế | TC-G05; `test_register_*`, `test_approve_links_existing_case_*` | PASS |
| FR-CONSENT | Đồng ý dữ liệu: ghi nhận, hết hạn, rút | Thiết kế, Nghị định 13/2023 (chưa kiểm định pháp lý) | `test_assessment_needs_valid_consent`, `test_expired_consent_keeps_old_advice_but_withdrawn_hides_it` | PASS |
| FR-UPLOAD | Nhập Excel, báo lỗi đúng ô, doanh nghiệp gửi file cho RM duyệt | Thiết kế | TC-S03; `test_excel_*`, `test_sme_upload_reviewed_by_rm`, `test_rm_rejects_upload_with_reason`, `test_dataset_case_does_not_accept_sme_upload` | PASS |
| FR-ADVICE | Soạn, duyệt bởi RM khác, công bố, rút; xung đột phiên bản; thao tác lặp | Thiết kế | `test_another_rm_reviews_and_author_publishes`, `test_stale_revision_conflict`, `test_concurrent_reviews_only_one_wins`, `test_duplicate_submit_with_same_key`, `test_failed_publish_rolls_back_everything`, `test_new_data_blocks_approval` | PASS |
| FR-SME | Cổng doanh nghiệp chỉ thấy hồ sơ của mình | Thiết kế | TC-S01, TC-S02, TB-SME | PASS |
| FR-CHAT-AI | Trợ lý trả lời câu thường gặp, chỉ từ nội dung đã công bố, không cam kết | Yêu cầu AI–RM mục 2 | TC-C01, TC-C02, TC-C10; `test_ai_answers_routine_*`, `test_ai_explains_only_published_advice`, `test_classifier_*` (9 câu) | PASS |
| FR-HANDOFF | Chuyển RM kèm tóm tắt, AI im khi RM tiếp nhận, giải quyết, mở lại, đánh giá | Yêu cầu AI–RM mục 3–5 | TC-C03, TC-C04, TC-C05, TC-C07, TC-C08, TC-P04; `test_handoff_carries_summary_*`, `test_rm_takes_over_*`, `test_rm_message_takes_over_*` | PASS |
| FR-RM-INBOX | Hộp thư RM: lọc, tìm, ưu tiên, ghi chú nội bộ, chuyển RM khác | Yêu cầu AI–RM mục 4 | TC-C05, TC-C07; `test_inbox_search_and_filters`, `test_internal_notes_and_transfer_stay_inside_bank` | PASS |
| FR-COPILOT | Trợ lý cho RM gợi ý, không tự gửi | Yêu cầu AI–RM mục 4 | TC-C06; `test_copilot_suggests_but_never_sends`, `test_model_only_picks_a_label_and_draft_is_guarded` | PASS |
| FR-NOTIFY | Thông báo trong hệ thống và email không chứa số liệu tài chính | Yêu cầu AI–RM mục 6 | `test_two_way_messages_and_notifications`, `test_notifications_are_private`, `test_publish_notifies_sme`, `test_outbox_retry_without_smtp`; kiểm hộp thư đi trên trình duyệt | PASS (thư thật BLOCKED) |
| FR-ADMIN | Quản trị tài khoản, phân công, hộp thư đi, thống kê tư vấn | Thiết kế, yêu cầu AI–RM mục 6 | TC-R03, TB-ADMIN; `test_only_admin_handles_*`, `test_admin_edits_user_profile`, `test_role_and_assignment_matrix` | PASS |
| NFR-AUDIT | Nhật ký thao tác | Thiết kế | TC-R04; `test_audit_log_*` | PASS |
| NFR-SEC | Phân quyền ở máy chủ, CSRF, cookie, tiêu đề bảo mật, tệp tải lên | Thiết kế, OWASP ASVS (tham chiếu) | TC-G02, TC-G03, TC-G07, TC-R01, TC-R02, TC-R05, TC-C09, TC-C10; `test_session_cookie_and_headers`, `test_anonymous_and_missing_csrf`, `test_https_deployment_*`, `test_attachments_checked_and_scoped`, `test_bot_account_cannot_sign_in`, `test_replayed_key_rechecks_assignment` | PASS |
| NFR-PRIV | Không lộ dữ liệu giữa khách hàng; ghi chú nội bộ không tới doanh nghiệp; AI không gửi danh tính ra ngoài | Thiết kế | TC-S01, TC-C07; `test_prompts_carry_no_identity`, `test_mask`, `test_notifications_are_private` | PASS |
| NFR-PERF | Thời gian phản hồi dưới tải đồng thời | Dự án tự đặt (chưa có ngưỡng của PO) | TC-P01–P03 | PASS |
| NFR-CONC | Ghi đồng thời không mất dữ liệu | Thiết kế | TC-P04; `test_concurrent_reviews_only_one_wins` | PASS |
| NFR-UI | Không tràn trang, tương phản AA, nhãn cho ô nhập, tiếng Việt | Thiết kế, WCAG 2.1 AA (tham chiếu) | TB-* (quét trang); `test_css_grids_shrink_*`, `test_text_tokens_meet_wcag_aa_*`, `test_every_chat_field_has_an_accessible_name`, `test_skip_link_*` | PASS ở Chromium; trình duyệt khác NOT RUN |
| NFR-OPS | Khởi động, sao lưu, khôi phục, nhật ký không chứa nội dung | Thiết kế | TC-G01; `test_start.py` (8 bài) | PASS |

Kết quả: 28/28 yêu cầu có test case. 26 đạt đầy đủ. 2 đạt một phần, vì phần còn lại cần dịch vụ thật: Google OAuth và email.

## 3. Bộ test case

### 3.1 Kiểm thử hệ thống trên máy chủ đang chạy (`scripts/qa_e2e.py`)

36 test case, mỗi case có mã, mã yêu cầu, phân hệ, vai trò, mục tiêu, kết quả mong đợi, kết quả thực tế, thời gian chạy. Bảng đầy đủ: [evidence/qa-e2e-results.md](evidence/qa-e2e-results.md); dữ liệu gốc kèm phản hồi API: [evidence/qa-e2e-results.json](evidence/qa-e2e-results.json).

| Nhóm | Mã | Số case | Vai trò |
|---|---|---|---|
| Khách, đăng nhập, bảo mật chung | TC-G01–G08 | 8 | Khách, doanh nghiệp |
| Bốn tình huống bắt buộc, truy vết, lời văn | TC-A01–A06 | 6 | RM |
| Cổng doanh nghiệp | TC-S01–S03 | 3 | Doanh nghiệp |
| Tư vấn trực tuyến AI–RM | TC-C01–C10 | 10 | Doanh nghiệp, RM |
| Phân quyền, quản trị, nhật ký | TC-R01–R05 | 5 | RM, quản trị viên, doanh nghiệp |
| Hiệu năng, đồng thời | TC-P01–P04 | 4 | RM, doanh nghiệp |

### 3.2 Kiểm thử trên trình duyệt (TB)

Script quét mở từng trang và đọc DOM. Mỗi trang kiểm:

- tiêu đề trang;
- chữ lỗi ("[object", "undefined", "NaN", "Infinity");
- tràn ngang;
- hộp báo lỗi;
- ô nhập không có nhãn;
- lỗi JavaScript.

Tab hồ sơ RM kiểm thêm số tiền chưa định dạng (7 chữ số liền) và ngày kiểu ISO. Phiên đăng nhập của trình duyệt lấy bằng tài khoản thử; script đăng xuất sau mỗi vai trò.

| Mã | Vai trò | Phạm vi | Số trang | Lần đầu | Sau sửa |
|---|---|---|---|---|---|
| TB-GUEST | Khách | Trang chủ, giải pháp, quy trình, chính sách, đăng nhập, đăng ký, quên mật khẩu; trang cần đăng nhập chuyển về đăng nhập | 9 | 9 PASS | — |
| TB-SME-D | Doanh nghiệp, 1280 px | 10 trang doanh nghiệp; trang của RM và quản trị trả "Không có trang này" | 13 | 12 PASS, 1 FAIL (QA-D01) | 13 PASS |
| TB-SME-M | Doanh nghiệp, 375 px | 8 trang chính, không tràn ngang | 8 | 7 PASS, 1 FAIL (QA-D01) | PASS |
| TB-RM | RM, 1280 px | Danh sách, 4 hồ sơ bắt buộc, chờ duyệt, dữ liệu gửi, hộp thư, hội thoại, thông báo, tài khoản; trang quản trị và doanh nghiệp bị chặn; hồ sơ không tồn tại báo lỗi | 15 | 14 PASS, 1 FAIL (QA-D02) | 15 PASS |
| TB-RM-TAB | RM | 7 tab × 4 hồ sơ bắt buộc | 28 | 28 PASS | — |
| TB-ADMIN | Quản trị viên | Bảng điều khiển, đăng ký, dữ liệu, phân công, tài khoản, hộp thư đi, thống kê tư vấn, nhật ký, thông báo; hồ sơ khách hàng và hộp thư RM bị chặn | 11 | 11 PASS | — |
| TB-FLOW | Doanh nghiệp, RM, quản trị viên | Hành trình tư vấn trực tuyến 9 bước, ghi ở [TESTING.md](TESTING.md) mục "Tư vấn trực tuyến AI–RM" | 9 bước | 7 PASS, 2 FAIL (CH-1, CH-2) | 9 PASS |
| TB-VIS | Mọi vai trò | Nhìn ảnh chụp: kết quả tư vấn và trao đổi trên điện thoại, phương án SME0009, hồ sơ SME0009, thống kê tư vấn | 5 ảnh | 5 PASS | — |

### 3.3 Kiểm thử tự động

| File | Cấp độ | Số bài | Kết quả cuối |
|---|---|---|---|
| `test_domain.py` | Đơn vị: dòng tiền, điều kiện, xếp hạng, bốn tình huống, bộ luyện tập | 46 | 46 PASS |
| `test_ai.py` | Đơn vị và tích hợp: trợ lý AI cho RM, kiểm câu trả lời, che danh tính | 17 | 17 PASS |
| `test_api.py` | Tích hợp: phân quyền, quy trình tư vấn, nhập Excel, đồng thời, bảo mật | 58 | 58 PASS |
| `test_portal.py` | Tích hợp: đăng ký, mật khẩu, Google, cổng doanh nghiệp, thông báo, giao diện tĩnh | 36 | 36 PASS |
| `test_support.py` | Đơn vị và tích hợp: tư vấn trực tuyến AI–RM | 23 | 23 PASS |
| `test_start.py` | Vận hành: khởi động, sao lưu, khôi phục | 8 | 8 PASS |
| **Cộng** | | **188** | **188 PASS** |

Đối chiếu dữ liệu và mô hình:

- **`check_practice.py`:** số dư khớp 50/50; điều kiện sản phẩm khớp 684/684; lý do đầu tiên khớp 684/684.
- **`audit_dataset.py`:** trên 1.350 hồ sơ, số dư thấp nhất, tuần đáy, mức an toàn, nhu cầu vốn và tuần âm đầu tiên khớp luật tham chiếu 1.350/1.350.
- **`profile_dataset.py`:** lỗi toàn vẹn 0 (gồm khóa trùng, khóa ngoại mồ côi, dòng lệch cộng trừ); 0 hồ sơ có doanh thu 12 tháng lệch quá 1%.
- **`audit_dataset.py`:** 0 vi phạm bất biến.
- **`verify_dataset.py`:** 27/27 file trùng mã băm, trước và sau.

## 4. Tổng hợp kết quả

### 4.1 Theo trạng thái, phiên bản cuối

| Nhóm | Tổng | PASS | FAIL | BLOCKED | NOT RUN | Tỷ lệ đạt trên số đã chạy |
|---|---|---|---|---|---|---|
| Kiểm thử tự động | 188 | 188 | 0 | 0 | 0 | 100% |
| Hệ thống trên máy chủ (TC) | 36 | 36 | 0 | 0 | 0 | 100% |
| Trình duyệt (TB, tính theo trang hoặc bước) | 98 | 98 | 0 | 0 | 0 | 100% |
| Đối chiếu dữ liệu (bộ luyện tập, kiểm toán) | 4 | 4 | 0 | 0 | 0 | 100% |
| Cần dịch vụ thật hoặc môi trường khác (mục 9) | 9 | 0 | 0 | 5 | 4 | — |

Các mục BLOCKED và NOT RUN không tính vào tỷ lệ đạt, và cũng không được coi là đạt.

### 4.2 Theo vai trò (TC và TB)

| Vai trò | TC trên máy chủ | TB trên trình duyệt | PASS |
|---|---|---|---|
| Khách | 7 | 9 | 16/16 |
| Doanh nghiệp | 15 | 21 | 36/36 |
| RM | 12 | 43 | 55/55 |
| Quản trị viên | 3 | 11 | 14/14 |
| Nhiều vai trò (TB-FLOW, TB-VIS) | — | 14 | 14/14 |

TC-C07 tính cho cả RM và doanh nghiệp, nên cột TC cộng lại được 37, nhiều hơn 36.

### 4.3 Trước và sau khi sửa (vòng này)

```mermaid
xychart-beta
    title "Số test case chưa đạt theo lần chạy"
    x-axis ["TC lần 1", "TC lần 2", "TC cuối", "TB lần đầu", "TB cuối"]
    y-axis "Số case FAIL" 0 --> 4
    bar [2, 0, 0, 3, 0]
```

| Lần chạy | Kết quả | Ghi chú |
|---|---|---|
| `qa_e2e.py` lần 1 | 34/36 PASS, 2 FAIL (TC-P01, TC-P02), script dừng trước khi ghi file | QA-D04 (lỗi công cụ). Số đo của hai case FAIL không được lưu vì script dừng; xem QA-O1 |
| `qa_e2e.py` lần 2 | 36/36 PASS | p95 811 ms và 639 ms |
| Quét trình duyệt lần đầu | 3 trang có ô nhập thiếu nhãn; 1 nội dung sai đối tượng đọc | QA-D01, D02, D03 |
| Sau sửa, `qa_e2e.py` lần cuối | 36/36 PASS | Chạy trên mã đã sửa, máy chủ khởi động lại |
| Sau sửa, quét lại trình duyệt | Các trang lỗi đạt | Kiểm lại trang trao đổi của doanh nghiệp, trang kết quả tư vấn, trang hội thoại và hộp thư của RM |
| Sau sửa, hồi quy đầy đủ | 188/188, 50/50, 684/684, 1.350/1.350, 27/27 | [evidence/regression-final.txt](evidence/regression-final.txt) |

## 5. Sổ lỗi

### 5.1 Lỗi vòng kiểm thử cuối

| Mã | Mức | Phân hệ | Mô tả | Bằng chứng | Nguyên nhân gốc | Cách sửa | Kiểm thử chống tái diễn | Kiểm lại | Trạng thái |
|---|---|---|---|---|---|---|---|---|---|
| QA-D01 | P3 | Tư vấn trực tuyến, doanh nghiệp | Ô "Góp ý thêm" ở khung đánh giá không có nhãn cho trình đọc màn hình | TB-SME-D, TB-SME-M: `noLabel=text` ở `#/sme/trao-doi` | Ô mới viết ở `chat.js` chỉ có placeholder | Thêm `aria-label` | `test_every_chat_field_has_an_accessible_name` quét mọi ô nhập trong `chat.js` | Quét lại trang: PASS | Đóng |
| QA-D02 | P3 | Tư vấn trực tuyến, RM | Ô ghi chú nội bộ, ô ghi chú bàn giao, ô kết quả xử lý không có nhãn; ba ô chọn không có tên riêng | TB-RM: `noLabel=textarea` ở `#/trao-doi/SME1091`; kiểm thử mới bắt thêm ba ô chọn | Như D01 | Thêm `aria-label` cho 6 ô | Như D01 | Quét lại trang: PASS | Đóng |
| QA-D03 | P2 | Bản tư vấn, trợ lý AI | Doanh nghiệp đọc điều kiện viết cho RM: "Trước khi vay, hỏi khách hàng trả sớm hóa đơn AR-SME1091-0061…"; trợ lý AI nhắc lại nguyên câu. Doanh nghiệp không rõ ai phải hỏi ai | Trang "Kết quả tư vấn" của `thinhnguyen`; câu trả lời của trợ lý | Bảng đổi lời cho khách (`CUSTOMER_TEXT`) chỉ có một câu cố định; điều kiện có mã hóa đơn thì không khớp được bằng tra cứu nguyên câu | Hàm `customer_text()` trong `recommend.py`: tra cứu nguyên câu, thêm hai mẫu có mã hóa đơn, thêm hai điều kiện khác. Chỉ đổi lời, không đổi điều kiện, mã hóa đơn, kết luận; bản RM và người duyệt giữ nguyên | `test_customer_reads_conditions_addressed_to_them` | API `/my/advice` và câu trả lời của trợ lý: "Trước khi vay, anh/chị có thể đề nghị bên mua trả sớm hóa đơn AR-SME1091-0061: nếu đối tác đồng ý thì không cần vay"; trình duyệt: PASS | Đóng |
| QA-D04 | P3 | Công cụ kiểm thử | `qa_e2e.py` dừng ở bước ghi số đo hiệu năng vì thư mục bằng chứng chưa có | Lần chạy 1: `FileNotFoundError …\evidence\qa-perf.json` | Tạo thư mục sau khi chạy xong, nhưng file số đo ghi trong lúc chạy | Tạo thư mục trước khi chạy | Chạy lại script | Lần 2 và lần cuối ghi đủ file | Đóng |
| QA-O1 | Quan sát | Hiệu năng | TC-P01 và TC-P02 FAIL ở lần chạy đầu, PASS ở hai lần sau (p95 811 / 639 ms rồi 477 / 515 ms; ngưỡng 1.000 ms) | Đầu ra lần 1; [evidence/qa-perf.json](evidence/qa-perf.json) | Chưa xác định: số đo lần đầu không lưu được (QA-D04). Một yêu cầu đơn lẻ mất 66–220 ms; 10 luồng p95 590 ms khi đo riêng. Máy chủ là một tiến trình trên máy phát triển, trình duyệt kiểm thử chạy cùng máy | Không sửa mã. Ghi lại để đo trên môi trường triển khai | — | 2/2 lần sau đạt | Mở, theo dõi |

Ngưỡng 1.000 ms do nhóm kiểm thử đặt, chưa phải ngưỡng nghiệm thu của Product Owner.

So với số đo ở `KIEM_DINH_TONG_THE.md` mục 5 thì chậm hơn: 10 luồng p95 338 ms khi đó, 477–811 ms lần này. Chưa tìm nguyên nhân. Hai lần đo không cùng điều kiện, vì cơ sở dữ liệu thử nay có thêm tin nhắn và trình duyệt kiểm thử mở cùng lúc.

### 5.2 Lỗi tìm ra khi làm phân hệ tư vấn trực tuyến (cùng ngày, trước vòng này)

| Mã | Mức | Mô tả | Nguyên nhân | Sửa | Kiểm lại |
|---|---|---|---|---|---|
| CH-1 | P2 | Thẻ yêu cầu ở trang RM in "[object HTMLHeadingElement]" | `append` không trải mảng phần tử | Dùng `add()` | Trình duyệt PASS |
| CH-2 | P2 | Bấm "Tiếp nhận" làm mất bản nháp của trợ lý | Cả cột bên phải bị vẽ lại | Chỉ vẽ lại thẻ yêu cầu | Trình duyệt PASS |
| CH-3 | P3 | Số tin chưa đọc của doanh nghiệp tính cả câu trả lời của trợ lý cho chính câu doanh nghiệp vừa hỏi | Đánh dấu đã đọc trước khi trợ lý trả lời | Đánh dấu đã đọc tới tin của trợ lý | `test_ai_answers_routine_questions_without_bothering_rm` |
| CH-4 | P3 | Câu trích trong bản nháp có hai dấu câu liền «…». | Không bỏ dấu câu cuối | Bỏ dấu câu cuối khi trích | `test_copilot_suggests_but_never_sends` |
| CH-5 | P3 | Ô chọn tệp trong khung soạn tin dùng ô file mặc định tiếng Anh | Viết ô file trực tiếp | Dùng `filePick()` | `test_file_inputs_use_vietnamese_picker` |

### 5.3 Lịch sử lỗi các vòng trước

| Vòng | Tài liệu | Số lỗi | P0 | P1 | P2 | P3 | Còn mở |
|---|---|---|---|---|---|---|---|
| Kiểm thử trải nghiệm | QA_REPORT.md | 16 | 0 | 3 | 7 | 6 | 0 |
| Nghiệm thu độc lập | NGHIEM_THU.md | 7 | 0 | 0 | 6 | 1 | 0 |
| Kiểm định trước UAT | KIEM_DINH_TONG_THE.md | 12 | 0 | 3 | 6 | 3 | 1 (K12: CI chưa chạy vì chưa đẩy lên GitHub) |
| Tư vấn trực tuyến | Mục 5.2 | 5 | 0 | 0 | 2 | 3 | 0 |
| Kiểm thử cuối | Mục 5.1 | 4 + 1 quan sát | 0 | 0 | 1 | 3 | 1 quan sát |
| **Cộng** | | **44** | **0** | **6** | **22** | **16** | **1 lỗi, 1 quan sát** |

Mức lỗi ở NGHIEM_THU.md ghi theo thang Cao/Trung bình/Thấp. Ở đây quy đổi: Cao → P2, vì ảnh hưởng nội dung, không làm hỏng chức năng (N2, N3, N5); Trung bình → P2 (N1, N6, N7); Thấp → P3 (N4).

```mermaid
pie title Phân bố 44 lỗi theo mức
    "P1" : 6
    "P2" : 22
    "P3" : 16
```

## 6. Kết quả hồi quy

Chạy sau khi sửa QA-D01–D03, trên đúng mã nguồn bàn giao. Nhật ký đầy đủ: [evidence/regression-final.txt](evidence/regression-final.txt).

| Lệnh | Kết quả |
|---|---|
| `verify_dataset.py` (trước) | 27/27 file trùng mã băm |
| `run_tests.py` | 188/188 PASS, 6 file |
| `check_practice.py` | Số dư 50/50; điều kiện 684/684; lý do đầu tiên 684/684 |
| `profile_dataset.py` | Lỗi toàn vẹn 0; doanh thu 12 tháng lệch quá 1%: 0 hồ sơ |
| `audit_dataset.py` | Số dư thấp nhất, tuần đáy, mức an toàn, nhu cầu vốn, tuần âm đầu tiên khớp 1.350/1.350; vi phạm bất biến 0; kết luận: Nên vay kèm điều kiện 1.111, Không cần vốn 120, Không nên vay 117, Chỉ thiếu dự phòng 2 |
| `verify_dataset.py` (sau) | 27/27 file trùng mã băm |
| `qa_e2e.py` trên máy chủ đã khởi động lại với mã đã sửa | 36/36 PASS |

Không có lỗi mới sau khi sửa.

## 7. Hiệu năng

Môi trường ở mục 1: một tiến trình, SQLite, máy phát triển. Số đo: [evidence/qa-perf.json](evidence/qa-perf.json).

| Case | Tải | p50 | p95 | Thông lượng | Lỗi |
|---|---|---|---|---|---|
| TC-P01 danh sách hồ sơ | 200 yêu cầu, 10 luồng | 288 ms | 477 ms | 32,6 yêu cầu/giây | 0 |
| TC-P02 hỏi tin mới (cơ chế cập nhật 4 giây) | 300 yêu cầu, 15 luồng | 380 ms | 515 ms | 38,6 yêu cầu/giây | 0 |
| TC-P03 chạy đánh giá SME0009 (gồm 7 lần tính độ nhạy) | 10 lần, 2 luồng | 160 ms | 169 ms | — | 0 |
| TC-P04 10 tin gửi cùng lúc khi chờ RM | 10 luồng | — | — | — | 0; lưu 10/10, một yêu cầu mở |

Cách đọc:

- Với cơ chế cập nhật 4 giây, 38 yêu cầu/giây tương ứng khoảng 150 người mở trang trao đổi cùng lúc trên một tiến trình. Đây là ước tính, chưa đo.
- Đo đến điểm gãy: chưa làm vòng này. Vòng trước đo 25 luồng, p95 708 ms.

## 8. Bảo mật, quyền riêng tư, AI

**Bảo mật.** Kiểm trên máy chủ thật:

- Tiêu đề bảo mật: CSP `default-src 'self'`, nosniff, chặn nhúng khung, Referrer-Policy (TC-G02).
- 401 cho mọi API khi chưa đăng nhập (TC-G03).
- Lệnh ghi thiếu mã CSRF bị chặn (TC-G07).
- Đăng nhập sai và quên mật khẩu không cho biết tài khoản có tồn tại (TC-G04, TC-G06).
- RM không thấy hồ sơ ngoài phân công (TC-R01).
- Quản trị viên không đọc được số liệu tài chính hay hội thoại (TC-R02).
- Doanh nghiệp không gọi được API của RM và quản trị (TC-R05).
- Tệp giả dạng PDF bị từ chối (TC-C09).
- Nội dung có thẻ HTML lưu dạng chữ, giao diện không dùng `innerHTML` (TC-C10).
- Tài khoản trợ lý không đăng nhập được (`test_bot_account_cannot_sign_in`).

Chưa làm: quét lỗ hổng tự động (DAST), kiểm thử xâm nhập độc lập, quét mã độc cho tệp đính kèm (OPEN_QUESTIONS).

**Quyền riêng tư.**

- Doanh nghiệp chỉ thấy hồ sơ của mình (TC-S01).
- Ghi chú nội bộ không xuất hiện ở hội thoại, bản xem trước hay số chưa đọc của doanh nghiệp (TC-C07, `test_internal_notes_and_transfer_stay_inside_bank`).
- Email chỉ báo có tin mới, không chứa nội dung tin hay số tiền (`test_handoff_carries_summary_and_ai_goes_quiet`; hộp thư đi trên trình duyệt chỉ có tiêu đề chung).
- Thống kê của quản trị viên không chứa nội dung tin (TC-R03).
- Bản tư vấn của doanh nghiệp không có lý do nội bộ và độ nhạy (TC-S02).

**AI và mô hình.**

- Bộ tính là luật xác định, không phải mô hình học máy. Kiểm định bằng bộ luyện tập của ban tổ chức (684/684) và luật tham chiếu (1.350/1.350). Độ nhạy của kết luận theo dự báo thu ghi ở KIEM_DINH_TONG_THE.md mục 3.
- **Bịa số:** câu trả lời của trợ lý cho RM chỉ được dùng số do máy chủ điền; câu có số lạ bị loại (`test_server_fills_numbers`, `test_bad_answers_are_rejected_after_one_retry`).
- **Trợ lý cho doanh nghiệp:** chỉ đọc bản tư vấn đã công bố (TC-C02, `test_ai_explains_only_published_advice`). Câu ngoài phạm vi chuyển RM chứ không trả lời (TC-C03).
- **Có khóa mô hình:**
  - mô hình chỉ được chọn nhãn, nhãn lạ thì chuyển RM;
  - bản nháp có số hoặc ngụ ý đã duyệt bị bỏ (`test_model_only_picks_a_label_and_draft_is_guarded`);
  - không gửi tên hay mã số thuế ra ngoài (`test_prompts_carry_no_identity`).
- **Giới hạn:** chưa chạy với mô hình thật. Kiểm thử dùng dịch vụ giả lập trả lời theo kịch bản, nên chưa đo được tỷ lệ nhãn đúng hay tỷ lệ bản nháp bị loại của một mô hình cụ thể.

## 9. Chưa kiểm được và lý do

| Mục | Trạng thái | Lý do | Đã làm thay |
|---|---|---|---|
| Đăng nhập Google thật | BLOCKED | Chưa có mã ứng dụng Google | Kiểm trạng thái chưa cấu hình; kiểm thử tự động giả lập nhà cung cấp, kiểm `state`, `nonce`, khớp tài khoản |
| Gửi email thật | BLOCKED | Chưa cấu hình SMTP | Kiểm nội dung thư trong hộp thư đi và gửi lại |
| Mô hình AI thật | BLOCKED | Chưa có khóa | Chạy bằng luật cố định; kiểm đường gọi mô hình bằng giả lập |
| Tích hợp ngân hàng, CIC | BLOCKED | Không thuộc phạm vi cuộc thi, không có hệ thống thật | Dùng danh mục sản phẩm và dữ liệu trong gói ban tổ chức |
| Chạy CI trên GitHub | BLOCKED | Chưa được phép đẩy mã | Chạy đúng các lệnh đó trên máy |
| Firefox, Safari, Edge | NOT RUN | Chỉ có trình duyệt Chromium trong môi trường kiểm thử | Mã giao diện chỉ dùng API web chuẩn, không dùng tính năng riêng của Chromium (chưa chứng minh bằng chạy thật) |
| Trình đọc màn hình (NVDA, VoiceOver) | NOT RUN | Không có trong môi trường | Kiểm nhãn ô nhập, tương phản, liên kết bỏ qua, điều hướng bàn phím bằng kiểm thử tự động |
| Nhiều tiến trình máy chủ, PostgreSQL | NOT RUN | Môi trường thử dùng SQLite một tiến trình | Ghi trong ARCHITECTURE.md là việc cần làm trước khi chạy thật |
| Tải đến điểm gãy | NOT RUN | Không có môi trường giống thật để kết quả có nghĩa | Đo 10–25 luồng |

## 10. Dữ liệu mô phỏng

- Mọi hồ sơ là dữ liệu giả lập của ban tổ chức, phân tầng theo tình huống, không phải khách hàng thật. Kết quả đúng trên dữ liệu này chưa chứng minh được độ chính xác trên dữ liệu thật.
- Lãi suất là mức trần của danh mục minh họa, trừ khi RM nhập báo giá.
- Tài khoản thử trong `var/e2e.db` do nhóm tạo. Mật khẩu nằm ở `var/e2e-accounts.json`, ngoài git, không in trong báo cáo.
- "Email đã gửi" trong báo cáo nghĩa là thư nằm trong hộp thư đi, chưa gửi ra ngoài.

## 11. Đánh giá chất lượng và kiến nghị

**Kết luận về phiên bản bàn giao.** Đạt tiêu chí kết thúc ở mục 1 cho mục đích dự thi và trình diễn:

- 0 lỗi P0/P1 mở;
- 188/188 kiểm thử tự động, 36/36 test case hệ thống, 98/98 trang và bước trên trình duyệt đạt;
- bốn tình huống bắt buộc khớp README;
- dataset không đổi.

**Chưa sẵn sàng triển khai cho khách hàng thật.** Các điều kiện còn thiếu:

1. Kiểm định pháp lý về dữ liệu cá nhân và tư vấn tài chính (OPEN_QUESTIONS).
2. Quyết định của quản lý rủi ro về:
   - nguồn trả nợ chỉ có trong dự báo;
   - mức phủ 45–70%;
   - độ nhạy kết luận.
3. Chạy với dịch vụ thật: Google, SMTP, mô hình AI.
4. PostgreSQL và nhiều tiến trình.
5. Quét bảo mật độc lập và quét mã độc tệp đính kèm.
6. Kiểm trên trình duyệt khác và với trình đọc màn hình.

**Kiến nghị theo thứ tự.**

1. Trước khi nộp, sửa tài liệu ngoài kho mã theo DANH_GIA_GIAM_KHAO.md mục 4. Ngoài các số cũ:
   - BRD và slide dùng số cũ;
   - tên sản phẩm "CapWise";
   - tình huống tự chọn ghi SME1321;
   - chỗ trống "[điền hash]".
2. Đo hiệu năng trên môi trường triển khai để đóng QA-O1.
3. Product Owner xác nhận ngưỡng hiệu năng nghiệm thu.

## 12. Phiên bản

| Mục | Giá trị |
|---|---|
| Mã nguồn được kiểm | Commit ghi trong dòng cuối `git log` có tiêu đề "Kiểm thử cuối: …" (cùng commit với báo cáo này) |
| Bộ tính | 1.2.0 (ghi trong mỗi kết quả đánh giá, kiểm ở TC-A01) |
| Migration | 0004 |
| Dataset | 1.1.0, mã băm ở `dataset-sha256.txt` |
| Kiểm thử | 188 tự động, 36 hệ thống, 98 trình duyệt |
