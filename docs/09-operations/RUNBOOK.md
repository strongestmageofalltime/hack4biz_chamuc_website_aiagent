# Vận hành: triển khai, sao lưu, xử lý sự cố

Tài liệu cho người vận hành. Chưa triển khai lên máy chủ thật nào; các bước dưới đây đã chạy trên máy phát triển Windows (23/12/2026), trừ những dòng ghi "chưa kiểm".

## 1. Danh sách kiểm trước khi đưa vào UAT hoặc Pilot

| # | Việc | Cách kiểm | Tình trạng 23/12/2026 |
|---|---|---|---|
| 1 | Dataset nguyên vẹn | `python -B scripts\verify_dataset.py` báo 27/27 | Đạt |
| 2 | Kiểm thử tự động | `python scripts\run_tests.py` | 165/165 đạt |
| 3 | Đối chiếu bộ luyện tập | `python -B scripts\check_practice.py` | 50/50, 684/684 |
| 4 | Kiểm toán 1.350 hồ sơ | `python -B scripts\audit_dataset.py` | 0 vi phạm bất biến |
| 5 | Chất lượng dữ liệu | `python -B scripts\profile_dataset.py` | 0 lỗi toàn vẹn |
| 6 | Cấu trúc CSDL khớp mã | `alembic check` trên CSDL mới nâng cấp | Khớp (0003) |
| 7 | HTTPS | `PUBLIC_BASE_URL=https://…`; cookie tự có `Secure`, có HSTS | Mã và kiểm thử có; chưa kiểm trên máy chủ thật |
| 8 | Khóa bí mật | Chỉ trong `.env` của máy chủ; `.env` không vào git | Đạt (quét git không thấy khóa) |
| 9 | SMTP | Điền `SMTP_*`; thử "Quên mật khẩu" với một hộp thư thật | Chưa kiểm (chưa có máy chủ thư) |
| 10 | Đăng nhập Google | Điền `GOOGLE_*`, URI quay về `<PUBLIC_BASE_URL>/api/v1/auth/google/callback` | Chưa kiểm (chưa có khóa) |
| 11 | Trợ lý AI | Chỉ bật khi pháp chế đồng ý nơi đặt dịch vụ (OPEN_QUESTIONS mục 7) | Tắt |
| 12 | Sao lưu chạy theo lịch | Lịch tác vụ gọi `manage.py backup` mỗi ngày, giữ 30 bản, chép ra máy khác | Lệnh có; lịch chưa đặt |
| 13 | Thử khôi phục | Khôi phục bản sao gần nhất vào máy thử mỗi tháng | Đã thử trên máy phát triển |
| 14 | Theo dõi | Gọi `/api/v1/health` mỗi phút; cảnh báo khi khác 200 | Điểm kiểm có; công cụ theo dõi chưa có |
| 15 | PostgreSQL | Nếu không dùng SQLite: chạy toàn bộ kiểm thử trên PostgreSQL | Chưa kiểm |
| 16 | Quét lỗ hổng thư viện | `pip-audit -r requirements.txt` trên máy có mạng | Chưa chạy (máy này không cài pip-audit) |
| 17 | Chính sách dữ liệu | Pháp chế duyệt thời hạn lưu, bên xử lý, quyền của chủ thể dữ liệu | Chờ xác nhận |

## 2. Triển khai lần đầu (một máy chủ, SQLite)

1. Cài Python 3.12, chép mã nguồn (không chép `var/`, `.env`).
2. `python -m venv .venv` rồi `.venv\Scripts\python -m pip install -r requirements.txt`.
3. Chép `.env.example` thành `.env`, điền `PUBLIC_BASE_URL` (https), `SMTP_*`, `GOOGLE_*` nếu dùng. Để trống `AI_API_KEY` cho tới khi được duyệt.
4. `.venv\Scripts\python manage.py migrate`, rồi `manage.py create-admin`, rồi `manage.py import-dataset` (chỉ khi dùng dữ liệu giả lập của ban tổ chức).
5. Chạy `.venv\Scripts\python manage.py run --port 8000` sau một reverse proxy có TLS (IIS, nginx hoặc Caddy). Ứng dụng chỉ nghe `127.0.0.1`.
6. Mở `https://<máy chủ>/api/v1/health` phải thấy `{"status":"ok"}`. Đăng nhập quản trị viên, xem mục "Kết nối hệ thống" ở Bảng điều khiển.

Một tiến trình uvicorn, SQLite. Đo trên máy phát triển: đọc khoảng 60 yêu cầu/giây, p95 dưới 0,8 giây với 25 người dùng đồng thời; chạy đánh giá khoảng 80–150 ms. Cần nhiều hơn thì chuyển PostgreSQL và nhiều tiến trình (chưa kiểm).

## 3. Cập nhật phiên bản

1. `manage.py backup` (bắt buộc trước mỗi lần cập nhật).
2. Tắt web (`manage.py stop` hoặc dừng dịch vụ), chép mã mới, `pip install -r requirements.txt`.
3. `manage.py migrate` (lệnh `run` cũng tự chạy), bật lại web, kiểm `/api/v1/health`.
4. Quay lui: tắt web, chép mã cũ, `manage.py restore <bản sao bước 1>`, bật lại. Không chạy migration ngược trên dữ liệu thật.

## 4. Sao lưu và khôi phục

- `manage.py backup [--out file.db]`: sao lưu nóng bằng API backup của SQLite, chạy được khi web đang mở. Bản sao là một file duy nhất trong `var\backups\`, kiểm `integrity_check`, in phiên bản cấu trúc và mã băm.
- `manage.py restore file.db`: từ chối khi web còn chạy (cổng 8000–8010) hoặc khi file không phải CSDL hợp lệ; sao lưu bản hiện tại thành `*-truoc-khoi-phuc-*.db` trước khi ghi đè; sau đó chạy migration.
- Với PostgreSQL dùng `pg_dump` / `pg_restore`; hai lệnh trên chỉ dành cho SQLite.
- Bản sao chứa dữ liệu doanh nghiệp và mã băm mật khẩu: lưu nơi chỉ quản trị viên hệ thống đọc được.

## 5. Nhật ký và truy vết

- Nhật ký tiến trình: `var\log\web.log` (xoay vòng 1 MB × 3). Không ghi nội dung yêu cầu, mật khẩu hay token.
- Mọi phản hồi có `X-Trace-Id`; lỗi 500 hiện mã này cho người dùng. Tìm mã trong `web.log`.
- Nhật ký thao tác nghiệp vụ (đăng nhập, đồng ý, nhập file, đánh giá, duyệt, công bố, khóa tài khoản…) xem ở mục "Nhật ký thao tác" của quản trị viên. Không có chức năng xóa nhật ký.

## 6. Xử lý sự cố

| Hiện tượng | Kiểm | Xử lý |
|---|---|---|
| Người dùng báo "Mất kết nối tới hệ thống" | `/api/v1/health` | Khác 200: xem `web.log`, khởi động lại. Không phản hồi: kiểm tiến trình và reverse proxy |
| Lỗi 500 kèm mã truy vết | Tìm mã trong `web.log` | Gửi đoạn nhật ký cho nhóm phát triển; không gửi dữ liệu khách hàng |
| Thư không tới | Quản trị viên → Hộp thư đi | "Chưa cấu hình": điền SMTP. "Lỗi": xem thông báo lỗi, sửa rồi bấm gửi lại |
| Người dùng bị khóa | Quản trị viên → Tài khoản | Khóa tạm do sai mật khẩu 5 lần tự mở sau 15 phút; muốn mở ngay thì cấp mật khẩu tạm mới (lệnh này xóa luôn khóa tạm). Tài khoản bị quản trị viên khóa thì bấm "Mở khóa" |
| Bản tư vấn bị chặn "Dữ liệu đã thay đổi" | Có file mới được chấp nhận sau lần đánh giá | Đúng thiết kế: RM đánh giá lại rồi soạn bản mới |
| CSDL hỏng hoặc mất | `manage.py backup` báo `integrity_check` khác ok | Tắt web, `manage.py restore <bản sao gần nhất>` |
| Nghi lộ phiên hoặc mật khẩu | Nhật ký thao tác, `login_sessions` | Khóa tài khoản (thu hồi mọi phiên ngay), đặt lại mật khẩu, báo cán bộ an toàn thông tin |
