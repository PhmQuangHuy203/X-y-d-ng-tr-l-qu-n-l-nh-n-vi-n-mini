"""Các hàm kiểm tra và chuẩn hóa dữ liệu nhân viên.

Mỗi hàm nhận giá trị thô (thường là chuỗi người dùng nhập),
trả về giá trị đã chuẩn hóa, hoặc ném ValueError kèm thông báo tiếng Việt.
Mọi pattern đều dùng re.ASCII để chữ số Unicode (vd: "١٢٣", "１２３") không lọt qua.
"""

import re
import unicodedata

MAX_SALARY = 10_000_000_000  # 10 tỷ VNĐ — mức trần để chặn số vô lý

EMPLOYEE_ID_PATTERN = re.compile(r"NV[0-9]{3}", re.ASCII)
# Số liền ("15000000") hoặc phân cách nhóm 3 chữ số bằng MỘT loại dấu
# ("15.000.000", "15,000,000", "15 000 000"); không cho số 0 ở đầu.
SALARY_PATTERN = re.compile(
    r"[1-9][0-9]{0,10}|[1-9][0-9]{0,2}(?:([., ])[0-9]{3})(?:\1[0-9]{3}){0,2}",
    re.ASCII,
)
EMAIL_PATTERN = re.compile(
    r"[A-Za-z0-9_%+-]+(?:\.[A-Za-z0-9_%+-]+)*"  # phần trước @, không có ".." hay "." đầu/cuối
    r"@(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+"  # nhãn domain không đầu/cuối bằng "-"
    r"[A-Za-z]{2,}",
    re.ASCII,
)


def _require_str(value, field_name):
    """Báo lỗi nếu giá trị không phải chuỗi (vd: None, số, list đọc từ JSON)."""
    if not isinstance(value, str):
        raise ValueError(f"{field_name} phải là chuỗi ký tự.")
    return value


def normalize_id(value):
    """Chuẩn hóa mã NV để tra cứu: bỏ khoảng trắng hai đầu, viết hoa."""
    return str(value).strip().upper()


def validate_employee_id(value):
    """Chuẩn hóa mã NV và kiểm tra dạng NV + 3 chữ số."""
    emp_id = normalize_id(_require_str(value, "Mã nhân viên"))
    if not EMPLOYEE_ID_PATTERN.fullmatch(emp_id):
        raise ValueError("Mã nhân viên phải có dạng NV + 3 chữ số (vd: NV001).")
    return emp_id


def validate_text(value, field_name):
    """Chuẩn Unicode NFC, bỏ khoảng trắng thừa; báo lỗi nếu không phải chuỗi hoặc rỗng.

    NFC: chữ có dấu gõ bằng bộ gõ khác nhau ("ỹ" một ký tự hay "y" + dấu)
    đều được lưu thống nhất thành một ký tự.
    """
    text = unicodedata.normalize("NFC", _require_str(value, field_name))
    text = " ".join(text.split())
    if not text:
        raise ValueError(f"{field_name} không được để trống.")
    return text


def validate_salary(value):
    """Chuyển lương về số nguyên trong khoảng 1 .. MAX_SALARY.

    Chấp nhận int, hoặc chuỗi theo SALARY_PATTERN (vd: "15.000.000").
    """
    if isinstance(value, bool):
        raise ValueError("Lương phải là số nguyên.")
    if isinstance(value, int):
        salary = value
    elif isinstance(value, str):
        text = value.strip()
        if not SALARY_PATTERN.fullmatch(text):
            raise ValueError("Lương phải là số nguyên dương (vd: 15000000 hoặc 15.000.000).")
        salary = int(re.sub(r"[., ]", "", text))
    else:
        raise ValueError("Lương phải là số nguyên.")
    if salary <= 0:
        raise ValueError("Lương phải lớn hơn 0.")
    if salary > MAX_SALARY:
        raise ValueError(f"Lương không được vượt quá {MAX_SALARY:,} VNĐ.")
    return salary


def validate_email(value):
    """Chuẩn hóa email (bỏ khoảng trắng, viết thường) và kiểm tra định dạng."""
    email = _require_str(value, "Email").strip()
    if not email.isascii() or not EMAIL_PATTERN.fullmatch(email):
        raise ValueError("Email không hợp lệ (vd: ten@congty.vn).")
    return email.lower()
