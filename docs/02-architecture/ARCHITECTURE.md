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

`DRAFT` → `PENDING_REVIEW` → `APPROVED` → `PUBLISHED`. Công bố bản mới thì bản cũ thành `SUPERSEDED`; RM có thể thu hồi (`WITHDRAWN`). Người duyệt có thể yêu cầu sửa (`REVISION_REQUIRED`) hoặc từ chối (`REJECTED`). Tác giả không được tự duyệt. Đổi trạng thái có kiểm `revision` để hai người thao tác cùng lúc không ghi đè nhau.

## Bảo mật

- Mật khẩu băm Argon2; mật khẩu tạm phải đổi ở lần đăng nhập đầu; khóa tạm sau 5 lần sai.
- Phiên lưu trong cookie HttpOnly; yêu cầu ghi cần mã CSRF.
- Quyền và phân công hồ sơ kiểm ở máy chủ cho mọi yêu cầu.
- Đồng ý hết hạn: không đánh giá mới, bản cũ vẫn đọc được. Đồng ý bị rút: SME không còn thấy bản cũ.
- CSP chặn script ngoài; giao diện không dùng `innerHTML` với dữ liệu.
- Khóa API chỉ nằm trong `.env`, không trả về trình duyệt.

Khi chạy qua HTTPS phải đặt `COOKIE_SECURE=true`.

## Trợ lý AI

AI không tính số. Nó nhận kết quả đã che tên và trả lời bằng mã dẫn chứng như `{{E1}}`; máy chủ thay mã bằng số thật. Câu trả lời tự viết số, dùng mã không tồn tại hoặc sai định dạng bị trả lại một lần, sai tiếp thì không hiển thị. AI không duyệt, không công bố và không ghi dữ liệu nghiệp vụ.
