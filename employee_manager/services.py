"""Nghiệp vụ quản lý nhân viên.

Lớp EmployeeService đứng giữa giao diện (cli) và kho dữ liệu (repository):
- Kiểm tra nghiệp vụ (trùng mã, không tìm thấy, dữ liệu sai...).
- Tìm kiếm (có hỗ trợ không dấu), lọc, sắp xếp, thống kê.
- Luôn lưu xuống file sau mỗi thay đổi; nếu lưu lỗi (hoặc bị Ctrl+C) thì hoàn tác.
Không gọi input/print.
"""

import unicodedata

from employee_manager.models import FIELD_LABELS, Employee
from employee_manager.validators import normalize_id

SAMPLE_EMPLOYEES = [
    ("NV001", "Nguyễn Văn An", "Kỹ thuật", "Trưởng nhóm", 25000000, "an.nguyen@congty.vn"),
    ("NV002", "Trần Thị Bình", "Kế toán", "Kế toán viên", 14000000, "binh.tran@congty.vn"),
    ("NV003", "Lê Minh Châu", "Kỹ thuật", "Lập trình viên", 18000000, "chau.le@congty.vn"),
    ("NV004", "Phạm Thu Dung", "Nhân sự", "Chuyên viên", 12000000, "dung.pham@congty.vn"),
]
MAX_ID_NUMBER = 999
EDITABLE_FIELDS = tuple(field for field in FIELD_LABELS if field != "emp_id")


class ServiceError(Exception):
    """Lỗi nghiệp vụ, có thông báo tiếng Việt để hiển thị cho người dùng."""


class EmployeeNotFoundError(ServiceError):
    """Không có nhân viên mang mã được yêu cầu."""


class DuplicateEmployeeError(ServiceError):
    """Mã nhân viên đã tồn tại."""


class InvalidDataError(ServiceError, ValueError):
    """Dữ liệu nhân viên không hợp lệ (vừa là ServiceError vừa là ValueError)."""


# ---------- Xử lý chuỗi tiếng Việt ----------

def _text_key(text):
    """Khóa so sánh: chuẩn NFC, bỏ khoảng trắng thừa, không phân biệt hoa thường."""
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def _strip_accents(text):
    """Bỏ dấu tiếng Việt: "Nguyễn Đức" -> "Nguyen Duc".

    Tách dấu bằng NFD rồi bỏ các ký tự dấu (loại Mn). Riêng "đ/Đ" không tách
    được nên phải đổi thủ công.
    """
    decomposed = unicodedata.normalize("NFD", text)
    no_marks = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return no_marks.replace("đ", "d").replace("Đ", "D")


def vietnamese_sort_key(text):
    """Khóa sắp xếp theo bảng chữ cái tiếng Việt (gần đúng).

    So theo chữ không dấu trước ("Ánh" cạnh "Anh", không bị đẩy xuống cuối),
    "đ" xếp sau mọi chữ "d" ("Dương" < "Đào" < "Em"); trùng nhau thì so có dấu.
    """
    key = _text_key(text)
    base = _strip_accents(key.replace("đ", "d\U0010ffff"))
    return (base, key)


class EmployeeService:
    """Các thao tác nghiệp vụ trên một EmployeeRepository."""

    def __init__(self, repository):
        self.repo = repository

    # ---------- Khởi tạo ----------

    def initialize(self):
        """Đọc dữ liệu từ file. Nếu chưa có file thì tạo dữ liệu mẫu và lưu lại.

        Trả về True nếu vừa tạo dữ liệu mẫu, False nếu đã đọc file có sẵn.
        File hỏng → CorruptDataError (không ghi đè file).
        """
        if self.repo.load():
            return False
        for row in SAMPLE_EMPLOYEES:
            self.repo.add(Employee(*row))
        self._save_or_rollback(lambda: self._restore([]))
        return True

    # ---------- Thêm / sửa / xóa ----------

    def add_employee(self, emp_id, name, department, position, salary, email):
        """Thêm nhân viên mới. Dữ liệu sai → InvalidDataError; trùng mã → DuplicateEmployeeError."""
        try:
            employee = Employee(emp_id, name, department, position, salary, email)
        except ValueError as e:
            raise InvalidDataError(str(e)) from e
        if self.repo.exists(employee.emp_id):
            raise DuplicateEmployeeError(f"Mã nhân viên {employee.emp_id} đã tồn tại.")
        self.repo.add(employee)
        self._save_or_rollback(lambda: self.repo.remove(employee.emp_id))
        return employee

    def update_employee(self, emp_id, /, **changes):
        """Sửa thông tin; trường có giá trị None được bỏ qua (giữ nguyên).

        emp_id là tham số chỉ-vị-trí (dấu /) để changes vẫn nhận được khóa
        "emp_id" và báo lỗi "không được đổi mã" thay vì lỗi trùng tham số.
        Trả về nhân viên sau khi sửa (chính đối tượng cũ nếu không có gì thay đổi).
        """
        old = self.get_employee(emp_id)
        if "emp_id" in changes:
            raise InvalidDataError("Không được đổi mã nhân viên.")
        unknown = [field for field in changes if field not in EDITABLE_FIELDS]
        if unknown:
            raise InvalidDataError(f"Trường không hợp lệ: {', '.join(unknown)}")
        changes = {field: value for field, value in changes.items() if value is not None}
        if not changes:
            return old
        try:
            updated = old.with_changes(**changes)
        except ValueError as e:
            raise InvalidDataError(str(e)) from e
        if updated == old:
            return old
        self.repo.replace(updated)
        self._save_or_rollback(lambda: self.repo.replace(old))
        return updated

    def delete_employee(self, emp_id):
        """Xóa nhân viên; trả về nhân viên đã xóa."""
        employee = self.get_employee(emp_id)
        before = self.repo.get_all()  # ghi nhớ thứ tự để hoàn tác đúng vị trí
        self.repo.remove(employee.emp_id)
        self._save_or_rollback(lambda: self._restore(before))
        return employee

    # ---------- Truy vấn ----------

    def exists(self, emp_id):
        """True nếu đã có nhân viên mang mã này."""
        return self.repo.exists(emp_id)

    def get_employee(self, emp_id):
        """Lấy nhân viên theo mã; không có → EmployeeNotFoundError."""
        employee = self.repo.get(emp_id)
        if employee is None:
            raise EmployeeNotFoundError(f"Không tìm thấy nhân viên có mã {normalize_id(emp_id)}.")
        return employee

    def list_employees(self):
        """Danh sách nhân viên theo thứ tự thêm vào."""
        return self.repo.get_all()

    def search_by_name(self, keyword):
        """Tìm nhân viên có tên chứa từ khóa, không phân biệt hoa thường.

        - Từ khóa KHÔNG dấu ("nguyen") → so không dấu, khớp cả "Nguyễn".
        - Từ khóa CÓ dấu ("Nguyễn") → so đúng dấu.
        Từ khóa rỗng hoặc không phải chuỗi → [].
        """
        if not isinstance(keyword, str):
            return []
        key = _text_key(keyword)
        if not key:
            return []
        if key == _strip_accents(key):
            return [e for e in self.repo.get_all() if key in _strip_accents(_text_key(e.name))]
        return [e for e in self.repo.get_all() if key in _text_key(e.name)]

    def find_department(self, name):
        """Tên chuẩn (như đang lưu) của phòng ban khớp với name; không có → None."""
        if not isinstance(name, str):
            return None
        key = _text_key(name)
        for department in self.departments():
            if _text_key(department) == key:
                return department
        return None

    def filter_by_department(self, department):
        """Nhân viên thuộc đúng phòng ban (không phân biệt hoa thường)."""
        if not isinstance(department, str):
            return []
        key = _text_key(department)
        return [e for e in self.repo.get_all() if _text_key(e.department) == key]

    def departments(self):
        """Danh sách tên phòng ban (không trùng), xếp theo bảng chữ cái tiếng Việt."""
        return list(self._group_by_department())

    def sort_by_salary(self, descending=True):
        """Danh sách mới sắp theo lương; lương bằng nhau thì theo mã NV tăng dần."""
        sign = -1 if descending else 1
        return sorted(self.repo.get_all(), key=lambda e: (sign * e.salary, e.emp_id))

    def next_employee_id(self):
        """Gợi ý mã NV tiếp theo.

        Bình thường lấy số lớn nhất + 1 (không dùng lại mã của người đã nghỉ
        ở giữa danh sách). Khi đã tới NV999 thì lấy mã trống nhỏ nhất.
        Hết sạch mã → None.
        """
        used = {int(e.emp_id[2:]) for e in self.repo.get_all()}
        next_number = max(used, default=0) + 1
        if next_number > MAX_ID_NUMBER:
            free = (n for n in range(1, MAX_ID_NUMBER + 1) if n not in used)
            next_number = next(free, None)
            if next_number is None:
                return None
        return f"NV{next_number:03d}"

    def statistics(self):
        """Thống kê tổng hợp.

        Trả về dict:
            count, total_salary, average_salary (float), min_salary, max_salary,
            by_department: {tên phòng: {"count", "total_salary", "average_salary"}}
        Khi chưa có nhân viên, các giá trị lương là 0.
        """
        salaries = [e.salary for e in self.repo.get_all()]
        by_department = {}
        for name, members in self._group_by_department().items():
            total = sum(e.salary for e in members)
            by_department[name] = {
                "count": len(members),
                "total_salary": total,
                "average_salary": total / len(members),
            }
        return {
            "count": len(salaries),
            "total_salary": sum(salaries),
            "average_salary": sum(salaries) / len(salaries) if salaries else 0.0,
            "min_salary": min(salaries, default=0),
            "max_salary": max(salaries, default=0),
            "by_department": by_department,
        }

    # ---------- Nội bộ ----------

    def _group_by_department(self):
        """Gom nhân viên theo phòng ban trong một lượt duyệt.

        Trả về dict {tên phòng: [nhân viên]} xếp theo bảng chữ cái tiếng Việt;
        tên hiển thị lấy theo người đầu tiên của phòng đó.
        """
        groups = {}
        for e in self.repo.get_all():
            groups.setdefault(_text_key(e.department), []).append(e)
        named = {members[0].department: members for members in groups.values()}
        return {name: named[name] for name in sorted(named, key=vietnamese_sort_key)}

    def _save_or_rollback(self, undo):
        """Lưu xuống file; lỗi (kể cả Ctrl+C) thì gọi undo() rồi ném lại lỗi.

        Bắt BaseException để hoàn tác cả khi KeyboardInterrupt, nhưng luôn
        `raise` lại nên không nuốt mất Ctrl+C. (Trường hợp cực hiếm: Ctrl+C
        đúng sau khi file đã được thay xong thì bộ nhớ bị hoàn tác dù file đã mới;
        lần chạy sau đọc lại file là khớp.)
        """
        try:
            self.repo.save()
        except BaseException:
            undo()
            raise

    def _restore(self, employees):
        """Đưa kho về đúng danh sách (và thứ tự) đã ghi nhớ."""
        for e in self.repo.get_all():
            self.repo.remove(e.emp_id)
        for e in employees:
            self.repo.add(e)
