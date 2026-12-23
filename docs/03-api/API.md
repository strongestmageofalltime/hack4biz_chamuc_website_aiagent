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
| GET, POST | `/smes/{sme_id}/messages` | RM, người duyệt được phân công; SME chủ hồ sơ. GET nhận `?after=<mã tin>` để lấy tin mới (trình duyệt hỏi mỗi 4 giây), trả kèm `conversation` (trạng thái, yêu cầu đang mở) và `seen_until` (mốc đã xem). POST nhận `attachment_id`. SME gửi khi trạng thái là AI hoặc đã giải quyết thì trợ lý tự động trả lời hoặc chuyển chuyên viên ngay trong lệnh này. SME không bao giờ nhận ghi chú nội bộ, nhãn ý định hay tóm tắt chuyển giao |
| POST | `/smes/{sme_id}/attachments` | Như trên. PDF, PNG, JPG, XLSX, DOCX tối đa 5 MB, kiểm cả phần mở rộng lẫn chữ ký đầu file |
| GET | `/attachments/{id}` | Như trên. Tải về dạng đính kèm, `nosniff`, không lưu đệm. Tệp chưa gửi chỉ người tải lên xem được; tệp trong ghi chú nội bộ không tới SME |
| POST | `/smes/{sme_id}/handoff` | SME chủ hồ sơ: gặp chuyên viên. 409 nếu đang ở chỗ chuyên viên |
| POST | `/smes/{sme_id}/notes` | RM được phân công: ghi chú nội bộ |
| POST | `/smes/{sme_id}/copilot` | RM được phân công: tóm tắt, điều cần lưu ý, bản nháp. Không gửi gì cho doanh nghiệp |
| GET | `/support/inbox?state=&priority=&q=` | RM: hộp thư tư vấn của các hồ sơ được phân công, xếp chờ tiếp nhận trước, rồi theo ưu tiên |
| POST | `/support/{id}/accept`, `/transfer`, `/resolve` | RM được phân công. Chuyển chỉ cho RM khác đang được phân công hồ sơ |
| PATCH | `/support/{id}` | RM được phân công: `priority` (NORMAL, HIGH, URGENT), `category` |
| POST | `/support/{id}/reopen` | SME chủ hồ sơ hoặc RM được phân công; chỉ yêu cầu vừa giải quyết gần nhất, trong 30 ngày |
| POST | `/support/{id}/rate` | SME chủ hồ sơ: 1–5 sao, một lần, sau khi giải quyết |
| GET | `/admin/support/stats?days=30` | Quản trị: số câu trợ lý tiếp nhận, tỷ lệ tự trả lời, tỷ lệ chuyển, thời gian tiếp nhận và phản hồi, lý do chuyển, đánh giá. Không có nội dung tin |
| GET | `/admin/registrations` | Quản trị |
| POST | `/admin/registrations/{id}/approve`, `/reject` | Quản trị. Duyệt: tạo hồ sơ mới hoặc gắn hồ sơ có sẵn cùng mã số thuế, phân công RM |
| GET | `/admin/outbox`, POST `/admin/outbox/retry` | Quản trị. Thư đặt lại mật khẩu bị ẩn nội dung |

Các lệnh tạo và chuyển trạng thái nhận khóa chống gửi trùng trong tiêu đề `Idempotency-Key`. Lệnh trên bản tư vấn cần `revision` đang thấy; sai thì trả 409.
