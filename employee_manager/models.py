"""Mô hình dữ liệu nhân viên."""

import dataclasses
from dataclasses import asdict, dataclass

from employee_manager import validators

FIELD_LABELS = {
    "emp_id": "Mã NV",
    "name": "Họ tên",
    "department": "Phòng ban",
    "position": "Chức vụ",
    "salary": "Lương",
    "email": "Email",
}


@dataclass(frozen=True)
class Employee:
    """Một nhân viên. Dữ liệu được kiểm tra và chuẩn hóa ngay khi tạo.

    Đối tượng là bất biến (frozen): không gán lại thuộc tính được.
    Muốn sửa thì dùng with_changes() để tạo đối tượng mới đã kiểm tra lại.
    """

    emp_id: str
    name: str
    department: str
    position: str
    salary: int
    email: str

    def __post_init__(self):
        # Dataclass frozen cấm gán thông thường, nên dùng object.__setattr__.
        cleaned = {
            "emp_id": validators.validate_employee_id(self.emp_id),
            "name": validators.validate_text(self.name, FIELD_LABELS["name"]),
            "department": validators.validate_text(
                self.department, FIELD_LABELS["department"]),
            "position": validators.validate_text(
                self.position, FIELD_LABELS["position"]),
            "salary": validators.validate_salary(self.salary),
            "email": validators.validate_email(self.email),
        }
        for field, value in cleaned.items():
            object.__setattr__(self, field, value)

    def with_changes(self, **changes):
        """Trả về nhân viên mới với các trường đã đổi (được kiểm tra lại).

        Không cho đổi mã NV, vì mã là khóa định danh.
        """
        if "emp_id" in changes:
            raise ValueError("Không được đổi mã nhân viên.")
        return dataclasses.replace(self, **changes)

    def to_dict(self):
        """Chuyển sang dict (dùng khi ghi JSON)."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        """Tạo Employee từ dict; báo ValueError nếu thiếu trường."""
        missing = [field for field in FIELD_LABELS if field not in data]
        if missing:
            raise ValueError(f"Thiếu trường dữ liệu: {', '.join(missing)}")
        return cls(**{field: data[field] for field in FIELD_LABELS})
