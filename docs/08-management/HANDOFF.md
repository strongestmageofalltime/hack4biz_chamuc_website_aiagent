# Bàn giao

## Bắt đầu từ đâu

1. Đọc `CLAUDE.md`, nhất là quy tắc chỉ đọc với thư mục dataset.
2. Chạy ba lệnh ở mục Testing của `README.md`.
3. Đọc `OPEN_QUESTIONS.md` trước khi đổi cách tính.

## Tình trạng trên máy này

- `var/capitalflow.db` đã có bảng, 1.350 hồ sơ và 25 sản phẩm của dataset và tài khoản quản trị do VietHung đặt. Mở web bằng `MO_WEB.bat`.
- `var/e2e.db` và `var/e2e-accounts.json` chỉ để thử giao diện. `scripts/seed_e2e.py` dựng lại được.
- `var/` và `.env` không vào git. Dataset có trong git vì kho của nhóm là private.
- `DUA_LEN_GITHUB/` là bản sao sạch để kéo thả lên GitHub, không vào git.
- Lưu mốc: `.venv\Scripts\python scripts\commit.py "nội dung"`.

## Việc tiếp theo

1. Điền khóa AI vào `.env`, hỏi thử cả ba câu mẫu trên SME1091 và SME0007, xem câu trả lời có qua bước kiểm chứng không.
2. Có nhật ký giải đáp thì so lại các mục trong `OPEN_QUESTIONS.md`.
3. Nếu triển khai: kiểm thử PostgreSQL, bật HTTPS và `COOKIE_SECURE=true`.
