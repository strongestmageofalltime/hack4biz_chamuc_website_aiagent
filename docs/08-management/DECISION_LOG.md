# Nhật ký quyết định

## VietHung đã quyết

| Quyết định |
|---|
| Chín chức năng chính, cộng đăng nhập, quản trị và nhập dữ liệu |
| RM nhập Excel; hệ thống dựng 26 tuần từ lịch thu chi |
| Người duyệt khác người soạn |
| Bỏ sản phẩm không kịp ngày, rồi chọn chi phí thấp nhất; RM được nhập lãi và phí thật |
| Đồng ý hết hạn thì bản cũ vẫn đọc được; rút đồng ý thì ẩn |
| Quản trị viên cấp tài khoản |
| AI dùng mô hình như Qwen; VietHung thêm khóa sau |
| Không sửa hay viết gì vào thư mục dataset |
| Kho GitHub là private cho nhóm và chứa cả dataset |

## Tạm chọn, VietHung đổi được (22/12/2026)

| Lựa chọn | Lý do |
|---|---|
| JavaScript thuần, không React | Máy chưa có Node |
| SQLite mặc định, PostgreSQL chưa kiểm thử | Máy chưa có PostgreSQL |
| Git cục bộ qua dulwich, không push | Máy chưa có git |
| Lãi suất trần trong danh mục khi chưa có báo giá | Không ước tính thấp hơn chi phí thật |
| Khách trả sớm: chiết khấu 2%; nhà cung cấp: lùi 30 ngày | Giả định để có số ban đầu, RM sửa được |
| Phương án thiếu tiền chỉ được khuyến nghị nếu phủ từ 70% nhu cầu | Dưới mức này khoản vay không giải quyết được vấn đề |
| Chỉ ghép hai sản phẩm khi không sản phẩm nào đủ và hai nguồn khác nhau | Tránh dùng một nguồn cho hai khoản vay |
| Vay tuần hoàn không tài sản bảo đảm: tối đa 2 tỷ đồng | Theo `recommendation-logic.md` của dataset |
| Khoản thu lớn chưa có hóa đơn vẫn được xét, kèm điều kiện xác minh | Dataset có nhiều khoản chỉ hiện ở dự báo tuần |
| Phép thử trễ tính theo số dư cuối tuần | Dataset chỉ có tổng theo tuần |
| Ngày giải ngân tính theo ngày lịch | Đề bài không nói ngày làm việc |
| Nạp dataset không cần văn bản đồng ý, đánh giá vẫn cần | Dữ liệu là giả lập |
| Quản trị viên không xem nội dung hồ sơ | Hạn chế người thấy dữ liệu khách hàng |
| RM vẫn xem được dữ liệu cũ sau khi khách rút đồng ý, nhưng không đánh giá tiếp | Quyết định đã có chỉ nói về bản tư vấn, xem OPEN_QUESTIONS |
| Web chạy ngầm, tắt bằng `TAT_WEB.bat` | Lần trước web tắt theo cửa sổ đã mở nó |
| Nhật ký máy chủ chỉ ghi loại lỗi và vị trí mã | Nội dung lỗi có thể chứa dữ liệu khách hàng |
