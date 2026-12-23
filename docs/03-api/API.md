# API

Gốc: `/api/v1`. Đăng nhập trả `csrf`; mọi yêu cầu ghi gửi lại trong tiêu đề `X-CSRF-Token`. Lỗi có mã, thông báo tiếng Việt và mã truy vết. Trường dữ liệu của từng yêu cầu khai báo trong `backend/app/api/routes.py`.

RM (kiêm người duyệt) chỉ truy cập hồ sơ được phân công. Vai trò REVIEWER cũ có cùng quyền đọc và duyệt; `POST /admin/users` không còn nhận vai trò này.

| Phương thức | Đường dẫn | Quyền |
|---|---|---|
| POST | `/auth/login` (tên đăng nhập hoặc email) | Tất cả |
| GET | `/auth/options`, `/policy` | Tất cả. Cho biết có bật Google không và nội dung chính sách dữ liệu |
| POST | `/auth/register` | Tất cả. Doanh nghiệp đăng ký, cần `accept_policy: true`, ở trạng thái chờ duyệt |
| POST | `/auth/forgot-password`, `/auth/reset-password` | Tất cả. Luôn trả lời giống nhau dù tài khoản có hay không |
| GET | `/auth/google/start`, `/auth/google/callback` | Tất cả. 404 khi chưa cấu hình Google |
| PATCH | `/me` | Đã đăng nhập. Sửa họ tên, email, điện thoại; RM và quản trị viên sửa thêm chức danh, đơn vị, giới thiệu |
| POST | `/me/google/unlink` | Đã đăng nhập |
| GET | `/me/counts`, `/notifications` | Đã đăng nhập. Chỉ thông báo của chính mình |
| POST | `/notifications/read` | Đã đăng nhập |
| GET | `/auth/me` | Đã đăng nhập |
| POST | `/auth/logout`, `/auth/change-password` | Đã đăng nhập |
| GET, POST | `/admin/users` | Quản trị |
| PATCH | `/admin/users/{user_id}` | Quản trị. `active`, `reset_password`, hoặc `profile` (họ tên, email, điện thoại, chức danh, đơn vị, giới thiệu) |
| POST | `/admin/assignments`, `/admin/dataset-import` | Quản trị |
| GET | `/admin/overview`, `/admin/audit` | Quản trị. `/admin/audit` lọc bằng `action`, `user` (tên đăng nhập chứa chuỗi), `object_type`, trang bằng `before` và `limit` (mặc định 50, tối đa 200) |
| GET | `/smes`, `/smes/{sme_id}` | RM, người duyệt |
| POST | `/smes` | RM |
| POST | `/smes/{sme_id}/consents`, `/smes/{sme_id}/consents/withdraw` | RM |
| GET | `/import-template` | RM, SME |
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
| POST | `/advices/{id}/review` | RM được phân công, không phải tác giả (trừ khi `ALLOW_SELF_REVIEW=true`) |
| GET | `/my/advice` | SME |
| GET, PATCH | `/my/company` | SME. Chỉ sửa địa chỉ, ngành, thông tin liên hệ |
| PATCH | `/smes/{sme_id}/company` | RM được phân công. Địa chỉ, ngành, người liên hệ |
| GET, POST | `/my/uploads` | SME. POST là multipart: `file`, `accept_policy`, `note`. Hồ sơ giả lập trả 409 `DATASET_CASE` |
| GET | `/uploads` | RM, chỉ hồ sơ được phân công |
| GET | `/uploads/{id}/file` | RM được phân công, SME chủ hồ sơ |
| POST | `/uploads/{id}/decision` | RM được phân công. Chấp nhận cần văn bản đồng ý còn hiệu lực; từ chối cần lý do từ 10 ký tự |
| GET | `/conversations` | RM, người duyệt |
| GET, POST | `/smes/{sme_id}/messages` | RM, người duyệt được phân công; SME chủ hồ sơ |
| GET | `/admin/registrations` | Quản trị |
| POST | `/admin/registrations/{id}/approve`, `/reject` | Quản trị. Duyệt: tạo hồ sơ mới hoặc gắn hồ sơ có sẵn cùng mã số thuế, phân công RM |
| GET | `/admin/outbox`, POST `/admin/outbox/retry` | Quản trị. Thư đặt lại mật khẩu bị ẩn nội dung |

Các lệnh tạo và chuyển trạng thái nhận khóa chống gửi trùng trong tiêu đề `Idempotency-Key`. Lệnh trên bản tư vấn cần `revision` đang thấy; sai thì trả 409.
