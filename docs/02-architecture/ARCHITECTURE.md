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
