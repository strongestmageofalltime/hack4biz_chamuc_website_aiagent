# CapitalFlow AI

Công cụ giúp chuyên viên quan hệ khách hàng (RM) tư vấn vốn lưu động cho doanh nghiệp vừa và nhỏ. Hack4Biz Vòng 2, Chủ đề 1.

RM nhập dòng tiền của khách, hệ thống dự báo 26 tuần, tính số tiền thiếu, so sánh các cách bù thiếu (có cả cách không cần vay), thử tình huống tiền về trễ rồi soạn bản tư vấn. Một RM khác cùng phụ trách hồ sơ duyệt trước khi khách hàng đọc được (RM kiêm người duyệt). Đây là công cụ tư vấn, không phê duyệt khoản vay.

## Mở web

### Lần đầu, trên máy mới (Windows)

1. Cài Python 3.12 trở lên từ https://www.python.org/downloads/windows/ và đánh dấu ô "Add python.exe to PATH". Kiểm thử chạy trên 3.12.
2. Tải mã về: trên GitHub bấm **Code**, chọn **Download ZIP**, rồi giải nén. Không chạy thẳng trong file ZIP.
3. Bấm đúp `MO_WEB.bat`. Nếu Windows hỏi có chạy không, chọn chạy. File này tự cài thư viện (cần mạng, mất vài phút), tạo cơ sở dữ liệu và nạp dataset.
4. Cửa sổ hỏi tên đăng nhập, họ tên và mật khẩu quản trị: bạn tự đặt. Gõ mật khẩu sẽ không hiện chữ.
5. Trình duyệt tự mở trang đăng nhập.

Tài khoản và dữ liệu nằm riêng trên từng máy, trong thư mục `var/`. Mỗi thành viên tạo tài khoản của mình; dữ liệu không đồng bộ giữa các máy.

### Các lần sau

Bấm đúp `MO_WEB.bat`. Web chạy ngầm nên đóng cửa sổ đen cũng không sao. Muốn tắt web thì bấm đúp `TAT_WEB.bat`; khởi động lại máy thì bấm `MO_WEB.bat` lần nữa. Nếu cổng 8000 bận, web tự dùng cổng kế tiếp và hiện địa chỉ trong cửa sổ. Nếu web tự tắt, xem `var/log/web.log`.

### Dataset của ban tổ chức

Nằm ở `H4B S1_Round 2_Topic 1_dataset/ai-working-capital-financing/`, gồm `data/`, `docs/`, `samples/`, `practice_set/`. Ứng dụng chỉ đọc, không sửa. Danh sách 27 file kèm mã băm ở [docs/06-testing/dataset-sha256.txt](docs/06-testing/dataset-sha256.txt); kiểm tra bằng `python scripts\verify_dataset.py`.

Hai file `data/working_capital.sqlite` và `data/bank_transactions.csv` quá lớn để tải lên bằng trang web GitHub nên có thể vắng mặt. Ứng dụng và kiểm thử không dùng hai file này. Nếu thiếu cả dataset, chép thư mục trên từ gói của ban tổ chức vào thư mục gốc dự án.

### Dùng lệnh thay cho file .bat

```powershell
python -m venv .venv
```
```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
```
```powershell
.venv\Scripts\python manage.py start
```

Các lệnh lẻ (`migrate`, `create-admin`, `import-dataset`, `run`, `stop`) xem bằng `python manage.py --help`. Không cần Node, Docker hay máy chủ cơ sở dữ liệu.

## Luồng sử dụng

1. Quản trị: cấp hai tài khoản RM và một SME, rồi phân công hồ sơ (ví dụ SME1091) cho cả ba.
2. RM: ghi nhận văn bản đồng ý, bấm "Đánh giá nhu cầu vốn", xem Dự báo, Phương án, Tiền về trễ, soạn và trình bản tư vấn.
3. RM thứ hai (mục Chờ duyệt): duyệt, yêu cầu sửa hoặc từ chối kèm lý do. Muốn cho RM tự duyệt bản của mình, đặt `ALLOW_SELF_REVIEW=true` trong `.env`; nhật ký và bản tư vấn sẽ ghi là tự duyệt.
4. RM: công bố. SME đăng nhập và đọc.

Khách hàng không có trong dataset: RM tạo hồ sơ, tải file Excel mẫu, điền lịch thu chi rồi nhập lại.

Doanh nghiệp tự phục vụ:

1. Doanh nghiệp vào trang chủ, bấm "Đăng ký doanh nghiệp", nhập mã số thuế, người liên hệ, tài khoản và tick đồng ý chính sách dữ liệu. Tài khoản ở trạng thái chờ duyệt.
2. Quản trị viên (Đăng ký doanh nghiệp): tạo hồ sơ mới hoặc gắn hồ sơ cũ cùng mã số thuế, chọn RM phụ trách, duyệt hoặc từ chối kèm lý do. Doanh nghiệp nhận thông báo và email.
3. Doanh nghiệp (Dữ liệu và xử lý): tải file mẫu, tick đồng ý, gửi file. Sai mẫu thì thấy ngay lỗi theo ô.
4. RM (Dữ liệu doanh nghiệp gửi): xem file, chấp nhận (cần văn bản đồng ý còn hiệu lực) hoặc từ chối kèm lý do.
5. Doanh nghiệp hỏi ở mục Trao đổi. Trợ lý AI trả lời ngay câu thường gặp, nhưng chỉ dựa trên bản tư vấn đã công bố, trạng thái dữ liệu và hướng dẫn. Câu về vay, lãi suất, chính sách, khiếu nại hoặc câu không có căn cứ được chuyển cho RM kèm tóm tắt.
6. RM làm việc ở Hộp thư tư vấn: tiếp nhận, trả lời, ghi chú nội bộ, chuyển cho RM khác, đánh dấu đã giải quyết. Nút "Tóm tắt và gợi ý trả lời" cho bản nháp; RM sửa rồi tự gửi.
7. Doanh nghiệp đánh giá hoặc mở lại yêu cầu. Quản trị viên xem số liệu vận hành ở Tư vấn trực tuyến.

Thông báo trong hệ thống và email (email không chứa nội dung tin) báo cho bên kia mỗi khi có tin hoặc yêu cầu mới.

## Bật đăng nhập Google và gửi email

Điền trong `.env` rồi khởi động lại (xem `.env.example`):

- `PUBLIC_BASE_URL`: địa chỉ người dùng mở web, ví dụ `http://127.0.0.1:8000`.
- Google: tạo OAuth client loại "Web application", thêm redirect URI `<PUBLIC_BASE_URL>/api/v1/auth/google/callback`, điền `GOOGLE_CLIENT_ID` và `GOOGLE_CLIENT_SECRET`. Google chỉ đăng nhập vào tài khoản đã có email trùng với email Google đã xác minh.
- SMTP: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`. Khi chưa điền, thư nằm trong Quản trị, mục Hộp thư đi; bấm "Gửi lại thư chưa gửi" sau khi đã cấu hình.

## Bật trợ lý AI

Chép `.env.example` thành `.env`, điền `AI_API_KEY`, kiểm tra `AI_BASE_URL` đúng khu vực của khóa và `AI_MODEL`, rồi khởi động lại. Dịch vụ có thể tính phí theo tài khoản của bạn. Mặc định trỏ tới Qwen (`qwen-plus`) qua giao diện tương thích OpenAI.

Khi chưa có khóa, trang Trợ lý AI ghi rõ "chưa kết nối"; mọi phần khác vẫn chạy vì phép tính không dùng AI.

## Testing

Máy cài bằng `MO_WEB.bat` cần thêm thư viện kiểm thử: `.venv\Scripts\python -m pip install -r requirements-dev.txt`.

```powershell
.venv\Scripts\python scripts\run_tests.py
```
```powershell
.venv\Scripts\python -B scripts\check_practice.py
```
```powershell
.venv\Scripts\python -B scripts\verify_dataset.py
```
```powershell
.venv\Scripts\python -B scripts\profile_dataset.py
```

Lần lượt là: toàn bộ kiểm thử, đối chiếu bộ luyện tập của ban tổ chức, so mã băm để chắc dataset không bị đổi, và kiểm chất lượng dữ liệu (khóa trùng, khóa ngoại, số dư cộng trừ khớp). Sao lưu cơ sở dữ liệu: `.venv\Scripts\python manage.py backup`. Kết quả mới nhất ở [docs/06-testing/BAO_CAO_KIEM_THU.md](docs/06-testing/BAO_CAO_KIEM_THU.md) (báo cáo kiểm thử chính thức, kèm bằng chứng ở `docs/06-testing/evidence/`).





## Tài liệu

[Sản phẩm](docs/01-product/PRODUCT.md) · [Đề xuất tính năng](docs/01-product/DE_XUAT_TINH_NANG.md) · [Phản biện nghiệp vụ](docs/01-product/PHAN_BIEN_NGHIEP_VU.md) · [Kiến trúc](docs/02-architecture/ARCHITECTURE.md) · [API](docs/03-api/API.md) · [Báo cáo kiểm thử](docs/06-testing/BAO_CAO_KIEM_THU.md) · [Kiểm thử](docs/06-testing/TESTING.md) · [Kiểm định tổng thể](docs/06-testing/KIEM_DINH_TONG_THE.md) · [Đánh giá theo tiêu chí chấm](docs/06-testing/DANH_GIA_GIAM_KHAO.md) · [Prompt Engineering](docs/04-ai/PROMPT_ENGINEERING.md) · [Vận hành](docs/09-operations/RUNBOOK.md) · [Tiến độ](docs/08-management/PROGRESS.md) · [Bàn giao](docs/08-management/HANDOFF.md) · [Quyết định](docs/08-management/DECISION_LOG.md)
