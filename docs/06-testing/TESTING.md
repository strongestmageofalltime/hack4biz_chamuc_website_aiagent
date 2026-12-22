# Kiểm thử

Chạy ngày 22/12/2026 trên Windows 11, Python 3.14.0, SQLite.

| Lệnh | Kết quả |
|---|---|
| `python scripts\run_tests.py` | 107 đạt: tính toán 38, API 47, AI 16, khởi động 6 |
| `python -B scripts\check_practice.py` | Số dư khớp 50/50; đủ điều kiện khớp 684/684; lý do đầu tiên khớp 671/684 |
| `python -B scripts\verify_dataset.py` | 27/27 file dataset không đổi |

13 dòng lệch lý do gồm 10 dòng P-VPB-REV và 3 dòng P-TCB-OD. Kết quả đạt hay không đạt vẫn đúng, chỉ khác lý do được ghi trước. Xem `docs/08-management/OPEN_QUESTIONS.md`.

## Kiểm thử tự động bao gồm

- Bốn hồ sơ kiểm soát SME0007, SME0009, SME1091, SME1332, và chạy đủ 1.350 hồ sơ để kiểm tính nhất quán.
- Mốc tuần, làm tròn, phí trừ trước, tiền về trễ, khoản rơi ra ngoài 26 tuần.
- Phân quyền từng vai trò, khóa đăng nhập, phiên hết hạn, đổi mật khẩu lần đầu.
- Đồng ý hết hạn và bị rút, dữ liệu đổi trước khi duyệt, hai người duyệt cùng lúc, gửi trùng, công bố lỗi giữa chừng.
- Excel đúng, sai ô, quá nhiều dòng, file hỏng.
- AI: phản hồi giả để kiểm che tên, thay số, từ chối câu trả lời sai. Không phải mô hình thật.

## Đã thử tay trên trình duyệt

- SME1091: đánh giá, trình, từ chối thiếu lý do bị chặn, duyệt, công bố, SME đọc ở bề ngang 375 px.
- SME0007: kết luận không nên vay, form soạn chỉ có lựa chọn không vay.
- Khách hàng mới: file Excel lỗi bị từ chối đúng ô, file đúng được nhận, nhập báo giá rồi tính lại, rút đồng ý thì không đánh giá tiếp được.
- `MO_WEB.bat`: mở như bấm đúp, chạy từ thư mục khác, bấm lần hai khi web đang chạy, chưa có tài khoản, thiếu `.venv`, web vẫn sống sau khi cửa sổ mở nó bị tắt cưỡng bức.
- Trang Nhật ký khi trống và khi có hơn 5.000 dòng; thông báo khi web tắt, mở lại rồi bấm Thử lại.
- Quản trị cấp tài khoản; người dùng buộc phải đổi mật khẩu tạm.

Lỗi tìm thấy khi thử tay và đã sửa: sau khi đăng nhập hoặc đổi mật khẩu, trang không chuyển nếu địa chỉ đang mở trùng trang đích.

Chưa thử tay: trang SME0009 và SME1332. Phần tính của hai hồ sơ này đã có kiểm thử tự động.

## Chưa kiểm thử

Mô hình AI thật, PostgreSQL, nhiều người dùng tải nặng, trình duyệt ngoài nhân Chromium.
