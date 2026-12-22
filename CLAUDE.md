# CapitalFlow AI: quy tắc làm việc

## Quy tắc cứng của VietHung (Product Owner)
- "lưu ý là đừng có sửa đổi hay code trong dataset folder, code trong folder mình dẫn thôi". Thư mục `H4B S1_Round 2_Topic 1_dataset/` chỉ đọc: không tạo, sửa, đổi tên, chuyển, xóa bất cứ thứ gì trong đó, kể cả cache, `__pycache__`, file `-wal`/`-shm`/`-journal` của SQLite. Mở SQLite bằng `mode=ro&immutable=1`. Mọi thứ khác nằm trong `AI_AGENT_WEB`.
- Trước và sau khi làm việc với dataset, chạy `python scripts/verify_dataset.py` để so mã băm.
- Không xóa mã nguồn, ghi đè thay đổi chưa commit, reset git, force push, xóa nhánh, sửa lịch sử git, xóa cơ sở dữ liệu, push ra ngoài khi chưa được phép. Không triển khai, không dùng dịch vụ trả phí, không dùng dữ liệu khách hàng thật.
- Không để khóa API, token, mật khẩu trong mã nguồn, log hay git. Không lưu mật khẩu dạng thường. Không chỉ kiểm quyền ở giao diện. Không tin dữ liệu client gửi lên.
- Sản phẩm thật: không mock, không kết quả cứng, không đăng nhập giả. Không nói PASS khi chưa chạy. Không làm yếu hoặc xóa kiểm thử để đạt.

## Nguồn luật nghiệp vụ, theo thứ tự ưu tiên
Nhật ký giải đáp (chưa có file) > đề bài Vòng 2 Chủ đề 1 gồm Phụ lục A > gói dữ liệu > lựa chọn của dự án (ghi ở `docs/08-management/DECISION_LOG.md`).

## Cấu trúc
- `backend/app/domain/`: tính toán thuần, tiền là số nguyên đồng, tỷ lệ dùng Decimal. Không đọc cơ sở dữ liệu ở đây.
- `backend/app/services/`: nghiệp vụ, giao dịch, đọc dataset, nhập Excel, AI.
- `backend/app/api/routes.py`: API `/api/v1`, kiểm quyền.
- `frontend/`: JavaScript chuẩn, không cần Node. Không dùng `innerHTML` với dữ liệu.
- Đổi model thì thêm migration trong `backend/alembic/versions/`, không sửa migration cũ.

## Lệnh (Windows PowerShell, tại thư mục gốc)
- Kiểm thử: `.venv\Scripts\python scripts\run_tests.py`
- Đối chiếu luyện tập: `.venv\Scripts\python -B scripts\check_practice.py`
- Chạy: `.venv\Scripts\python manage.py run`

Giao tiếp, giao diện và tài liệu bằng tiếng Việt; tên trong mã nguồn bằng tiếng Anh. Quyết định nhỏ có thể đổi lại thì tự chọn và ghi vào DECISION_LOG.
