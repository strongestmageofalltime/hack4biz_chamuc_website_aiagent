"""Chính sách sử dụng dữ liệu. Một nguồn duy nhất: trang công khai, màn hình đăng ký và màn hình gửi dữ liệu đều lấy từ đây.

Đổi nội dung thì tăng POLICY_VERSION trong models.py để các lần đồng ý sau ghi đúng phiên bản.
"""
from ..models import POLICY_VERSION, PURPOSE

EFFECTIVE = "2026-12-23"
SECTIONS = [
    ("Mục đích", [
        f"Dữ liệu chỉ dùng cho một mục đích: tư vấn vốn lưu động cho chính doanh nghiệp (mã mục đích {PURPOSE}).",
        "Hệ thống dự báo dòng tiền 26 tuần, xác định tuần thiếu tiền, so sánh sản phẩm tài trợ và các cách không cần vay.",
        "Kết quả là nội dung tư vấn. Đây không phải quyết định cấp tín dụng. Ngân hàng thẩm định và quyết định theo quy trình riêng.",
    ]),
    ("Dữ liệu được thu thập", [
        "Thông tin doanh nghiệp: tên, mã số thuế, loại hình, địa chỉ, ngành nghề.",
        "Thông tin người liên hệ: họ tên, email, số điện thoại.",
        "Số liệu tài chính do doanh nghiệp gửi theo file mẫu: lịch thu chi, khoản phải thu, phải trả, kết quả kinh doanh theo tháng, tình trạng giấy tờ.",
        "Nội dung trao đổi giữa doanh nghiệp và chuyên viên quan hệ khách hàng (RM) trên hệ thống.",
    ]),
    ("Ai được xem", [
        "Chỉ RM được phân công phụ trách hồ sơ và tài khoản của chính doanh nghiệp.",
        "Quản trị viên quản lý tài khoản và phân công, không xem số liệu tài chính của hồ sơ.",
        "Khi dùng trợ lý AI, tên doanh nghiệp, tên đối tác, mã số thuế và số tài khoản được che trước khi gửi tới dịch vụ AI. Mọi con số trong câu trả lời do hệ thống điền từ số liệu đã kiểm chứng.",
    ]),
    ("Cách xử lý", [
        "File gửi lên được kiểm tra theo mẫu. File sai mẫu không được dùng và hệ thống chỉ rõ vị trí lỗi.",
        "File đúng mẫu chỉ được dùng để phân tích sau khi RM phụ trách kiểm tra và chấp nhận, và khi ngân hàng đã ghi nhận văn bản đồng ý của doanh nghiệp.",
        "Mỗi lần nhập tạo một phiên bản số liệu mới, không sửa đè phiên bản cũ, để truy vết được.",
        "Mọi thao tác đăng nhập, gửi dữ liệu, chấp nhận, đánh giá, duyệt và công bố đều được ghi nhật ký.",
    ]),
    ("Quyền của doanh nghiệp", [
        "Xem lại các file đã gửi và trạng thái xử lý của từng file.",
        "Cập nhật thông tin liên hệ và thông tin tài khoản bất kỳ lúc nào.",
        "Rút lại đồng ý bằng cách gửi yêu cầu cho RM phụ trách qua mục Trao đổi. Khi đã rút, hệ thống ngừng đánh giá và ẩn các bản tư vấn đã công bố.",
    ]),
    ("Bảo mật", [
        "Mật khẩu chỉ lưu dạng băm. Phiên đăng nhập tự hết hạn và có thể bị thu hồi.",
        "Không chia sẻ dữ liệu cho bên thứ ba ngoài mục đích nêu trên.",
    ]),
]


def document() -> dict:
    return {"version": POLICY_VERSION, "effective": EFFECTIVE, "title": "Chính sách sử dụng dữ liệu",
            "sections": [{"heading": h, "items": items} for h, items in SECTIONS]}
