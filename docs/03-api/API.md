# API

Gốc: `/api/v1`. Đăng nhập trả `csrf`; mọi yêu cầu ghi gửi lại trong tiêu đề `X-CSRF-Token`. Lỗi có mã, thông báo tiếng Việt và mã truy vết. Trường dữ liệu của từng yêu cầu khai báo trong `backend/app/api/routes.py`.

RM và người duyệt chỉ truy cập hồ sơ được phân công.

| Phương thức | Đường dẫn | Quyền |
|---|---|---|
| POST | `/auth/login` | Tất cả |
| GET | `/auth/me` | Đã đăng nhập |
| POST | `/auth/logout`, `/auth/change-password` | Đã đăng nhập |
| GET, POST | `/admin/users` | Quản trị |
| PATCH | `/admin/users/{user_id}` | Quản trị |
| POST | `/admin/assignments`, `/admin/dataset-import` | Quản trị |
| GET | `/admin/overview`, `/admin/audit` | Quản trị |
| GET | `/smes`, `/smes/{sme_id}` | RM, người duyệt |
| POST | `/smes` | RM |
| POST | `/smes/{sme_id}/consents`, `/smes/{sme_id}/consents/withdraw` | RM |
| GET | `/import-template` | RM |
| POST | `/smes/{sme_id}/imports` | RM |
| POST | `/smes/{sme_id}/assessments` | RM |
| GET | `/assessments/{id}` | RM, người duyệt |
| POST | `/assessments/{id}/delay-test` | RM, người duyệt |
| GET | `/ai/status` | RM, người duyệt |
| POST | `/assessments/{id}/ask` | RM |
| POST | `/assessments/{id}/advice` | RM |
| GET | `/advices`, `/advices/{id}` | RM, người duyệt |
| PATCH | `/advices/{id}` | RM |
| POST | `/advices/{id}/submit`, `/publish`, `/withdraw` | RM |
| POST | `/advices/{id}/review` | Người duyệt, không phải tác giả |
| GET | `/my/advice` | SME |

Các lệnh tạo và chuyển trạng thái nhận khóa chống gửi trùng trong tiêu đề `Idempotency-Key`. Lệnh trên bản tư vấn cần `revision` đang thấy; sai thì trả 409.
