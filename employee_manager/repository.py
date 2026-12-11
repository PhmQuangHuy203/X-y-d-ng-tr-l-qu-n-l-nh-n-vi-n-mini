"""Lưu trữ danh sách nhân viên: giữ trong bộ nhớ, đọc/ghi file JSON.

Repository chỉ lo việc lưu trữ, không chứa nghiệp vụ (tìm kiếm, thống kê...)
và không gọi input/print.
"""

import json
import os
from pathlib import Path

from employee_manager.models import Employee
from employee_manager.validators import normalize_id


class RepositoryError(Exception):
    """Lỗi đọc/ghi dữ liệu (không mở/ghi được file, trùng mã...)."""


class CorruptDataError(RepositoryError):
    """File dữ liệu đọc được nhưng nội dung hỏng hoặc sai cấu trúc."""


def _require_employee(obj):
    if not isinstance(obj, Employee):
        raise TypeError("Chỉ lưu được đối tượng Employee.")


class EmployeeRepository:
    """Kho nhân viên gắn với một file JSON.

    Dữ liệu trong bộ nhớ là dict {mã NV: Employee}, giữ nguyên thứ tự thêm vào.
    Các thay đổi chỉ được ghi xuống file khi gọi save().
    """

    def __init__(self, file_path):
        self.file_path = Path(file_path)
        self._employees = {}

    # ---------- Đọc / ghi file ----------

    def load(self):
        """Đọc dữ liệu từ file vào bộ nhớ.

        Trả về False nếu file chưa tồn tại (bộ nhớ để trống), True nếu đọc được.
        Ném CorruptDataError nếu file hỏng/sai cấu trúc, RepositoryError nếu
        không mở được file; khi đó dữ liệu
        trong bộ nhớ giữ nguyên và file KHÔNG bị ghi đè.
        """
        try:
            # utf-8-sig: đọc được cả file có BOM (Notepad trên Windows hay tạo).
            with open(self.file_path, encoding="utf-8-sig") as f:
                raw = json.load(f)
        except FileNotFoundError:
            self._employees = {}
            return False
        except (ValueError, RecursionError) as e:
            # ValueError bao gồm JSONDecodeError, UnicodeDecodeError và số quá dài;
            # RecursionError khi JSON lồng quá sâu.
            raise CorruptDataError(f"File dữ liệu bị hỏng ({self.file_path}): {e}") from e
        except OSError as e:
            raise RepositoryError(f"Không đọc được file {self.file_path}: {e}") from e

        if not isinstance(raw, list):
            raise CorruptDataError("File dữ liệu phải chứa một danh sách nhân viên.")

        employees = {}
        for index, item in enumerate(raw, start=1):
            if not isinstance(item, dict):
                raise CorruptDataError(f"Bản ghi thứ {index} không hợp lệ.")
            try:
                emp = Employee.from_dict(item)
            except (ValueError, TypeError) as e:
                raise CorruptDataError(f"Bản ghi thứ {index} không hợp lệ: {e}") from e
            if emp.emp_id in employees:
                raise CorruptDataError(f"Mã nhân viên {emp.emp_id} bị trùng trong file.")
            employees[emp.emp_id] = emp

        self._employees = employees
        return True

    def save(self):
        """Ghi toàn bộ dữ liệu xuống file JSON.

        Ghi ra file tạm rồi mới thay thế file thật, để nếu có sự cố giữa chừng
        thì file cũ vẫn còn nguyên. Nếu lỗi, file tạm được dọn đi.
        """
        data = [emp.to_dict() for emp in self._employees.values()]
        tmp_path = self.file_path.with_name(self.file_path.name + ".tmp")
        try:
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())  # đảm bảo dữ liệu đã xuống đĩa trước khi thay file
            os.replace(tmp_path, self.file_path)
        except BaseException as e:
            # Dọn file tạm cả khi bị Ctrl+C (KeyboardInterrupt) giữa chừng.
            tmp_path.unlink(missing_ok=True)
            if isinstance(e, OSError):
                raise RepositoryError(f"Không ghi được file {self.file_path}: {e}") from e
            raise

    # ---------- Thao tác trong bộ nhớ ----------

    def get_all(self):
        """Trả về list nhân viên (bản sao danh sách, theo thứ tự thêm vào)."""
        return list(self._employees.values())

    def get(self, emp_id):
        """Tìm theo mã (không phân biệt hoa thường). Không có thì trả về None."""
        return self._employees.get(normalize_id(emp_id))

    def exists(self, emp_id):
        """True nếu đã có nhân viên mang mã này."""
        return self.get(emp_id) is not None

    def add(self, employee):
        """Thêm nhân viên; ném RepositoryError nếu trùng mã."""
        _require_employee(employee)
        if employee.emp_id in self._employees:
            raise RepositoryError(f"Mã nhân viên {employee.emp_id} đã tồn tại.")
        self._employees[employee.emp_id] = employee

    def replace(self, employee):
        """Thay bản ghi có cùng mã; ném RepositoryError nếu chưa có mã đó."""
        _require_employee(employee)
        if employee.emp_id not in self._employees:
            raise RepositoryError(f"Không tìm thấy nhân viên {employee.emp_id}.")
        self._employees[employee.emp_id] = employee

    def remove(self, emp_id):
        """Xóa theo mã; trả về nhân viên đã xóa, hoặc None nếu không có."""
        return self._employees.pop(normalize_id(emp_id), None)

    def __len__(self):
        return len(self._employees)
