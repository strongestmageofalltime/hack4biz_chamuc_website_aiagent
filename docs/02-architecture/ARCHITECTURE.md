# Kiến trúc

Một tiến trình FastAPI phục vụ cả API `/api/v1` và giao diện JavaScript tĩnh.

| Phần | Vai trò |
|---|---|
| `backend/app/domain/` | Tính toán thuần, không đọc cơ sở dữ liệu. Tiền là số nguyên đồng, tỷ lệ là Decimal |
| `backend/app/services/` | Nghiệp vụ, giao dịch, đọc dataset, đọc Excel, gọi AI |
| `backend/app/api/routes.py` | Kiểm dữ liệu vào và quyền |
| `backend/app/models.py`, `backend/alembic/` | Bảng dữ liệu và migration |
| `frontend/` | Giao diện, không cần bước dựng |

## Dữ liệu

`users`, `login_sessions`, `smes`, `assignments`, `consents`, `import_runs`, `snapshots`, `products`, `assessments`, `advices`, `reviews`, `idempotency_keys`, `audit_logs`, `ai_exchanges`.

Mỗi lần nhập tạo một `snapshot` mới. Mỗi lần đánh giá lưu kết quả riêng, gắn với snapshot đã dùng. Dữ liệu mới làm đánh giá cũ thành lỗi thời và chặn duyệt.

## Trạng thái bản tư vấn

`DRAFT` → `PENDING_REVIEW` → `APPROVED` → `PUBLISHED`. Công bố bản mới thì bản cũ thành `SUPERSEDED`; RM có thể thu hồi (`WITHDRAWN`). RM kiêm người duyệt (thiết kế mục 1.4): một RM được phân công hồ sơ có thể duyệt, yêu cầu sửa (`REVISION_REQUIRED`) hoặc từ chối (`REJECTED`). Mặc định tác giả không tự duyệt; đặt `ALLOW_SELF_REVIEW=true` thì được tự duyệt, và bản ghi duyệt, nhật ký đều đánh dấu `self_review`. Đổi trạng thái có kiểm `revision` để hai người thao tác cùng lúc không ghi đè nhau.

## Bảo mật

- Mật khẩu băm Argon2; mật khẩu tạm phải đổi ở lần đăng nhập đầu; khóa tạm sau 5 lần sai.
- Phiên lưu trong cookie HttpOnly; yêu cầu ghi cần mã CSRF.
- Quyền và phân công hồ sơ kiểm ở máy chủ cho mọi yêu cầu.
- Đồng ý hết hạn: không đánh giá mới, bản cũ vẫn đọc được. Đồng ý bị rút: SME không còn thấy bản cũ.
- CSP chặn script ngoài; giao diện không dùng `innerHTML` với dữ liệu.
- Khóa API chỉ nằm trong `.env`, không trả về trình duyệt.

Khi `PUBLIC_BASE_URL` bắt đầu bằng `https://`, cookie phiên tự có cờ `Secure` và mọi phản hồi có HSTS (`COOKIE_SECURE=true` vẫn dùng được để bật tay). Trên http không gửi HSTS.

## Độ nhạy của kết luận

Mỗi lần đánh giá chạy lại bộ tính với dòng thu theo tuần giảm 1, 2, 3, 5, 10, 15, 20% (khoản phải thu dùng làm nguồn trả nợ giữ nguyên) và ghi mức giảm nhỏ nhất làm đổi kết luận vào `result.sensitivity`. Chỉ RM và người duyệt thấy; bản doanh nghiệp đọc bỏ trường này. Không đổi kết luận, không đặt ngưỡng.

## Vận hành

Sao lưu, khôi phục, danh sách kiểm trước UAT và xử lý sự cố: `docs/09-operations/RUNBOOK.md`.

## Trợ lý AI

AI không tính số. Nó nhận kết quả đã che tên và trả lời bằng mã dẫn chứng như `{{E1}}`; máy chủ thay mã bằng số thật. Câu trả lời tự viết số, dùng mã không tồn tại hoặc sai định dạng bị trả lại một lần, sai tiếp thì không hiển thị. AI không duyệt, không công bố và không ghi dữ liệu nghiệp vụ.

## Tư vấn trực tuyến AI–RM

Mỗi hồ sơ có một hội thoại (`conversations`) với bốn trạng thái:

- **AI**: trợ lý tự động trả lời doanh nghiệp.
- **WAITING_RM**: đã chuyển chuyên viên, chờ tiếp nhận.
- **RM**: chuyên viên đang tư vấn.
- **RESOLVED**: đã giải quyết.

Mỗi lần chuyển chuyên viên là một `support_requests`: lý do, phân loại, ưu tiên, tóm tắt, mốc tiếp nhận, phản hồi đầu, giải quyết, số lần mở lại, đánh giá. Tin nhắn có thêm:

- `kind`: USER, AI, SYSTEM, NOTE;
- `internal`: ghi chú nội bộ, không bao giờ tới doanh nghiệp;
- `needs_staff`: tin AI đã xử lý thì không báo RM;
- tệp đính kèm.

Trợ lý tự động là một tài khoản `BOT` bị khóa, không đăng nhập được.

Luồng:

1. Doanh nghiệp hỏi. Trợ lý trả lời bằng mẫu cố định chỉ từ nội dung đã công bố, hoặc chuyển chuyên viên kèm tóm tắt.
2. Khi đã chuyển, trợ lý im lặng. RM tiếp nhận (hoặc nhắn là tự tiếp nhận), có thể chuyển cho RM khác cùng được phân công, ghi chú nội bộ, đổi ưu tiên, giải quyết.
3. Doanh nghiệp đánh giá, mở lại, hoặc hỏi tiếp thì trợ lý tiếp nhận lại.

Lịch sử là một dòng liên tục nên không ai phải trình bày lại. Mọi thao tác ghi nhật ký (`HANDOFF_*`, `NOTE_ADDED`, `COPILOT_USED`, `ATTACHMENT_*`). Quyền kiểm ở máy chủ qua phân công hồ sơ (`sme_for`).

Email báo tin không chứa nội dung trao đổi (`CHAT_MAIL`), vì tin có thể có số liệu tài chính. Tin mới đến bằng hỏi định kỳ 4 giây khi đang mở hội thoại. Cách này chạy được trên một tiến trình và SQLite, đủ cho thí điểm. Nhiều tiến trình hoặc nhiều người dùng thì chuyển sang SSE hoặc WebSocket qua message broker, không cần đổi API đọc.
