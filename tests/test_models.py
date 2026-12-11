"""Kiểm thử cho employee_manager.models."""

import unittest
from dataclasses import FrozenInstanceError

from employee_manager.models import Employee

VALID = {
    "emp_id": "nv001",
    "name": " Nguyễn  Văn An ",
    "department": "Kỹ thuật",
    "position": "Lập trình viên",
    "salary": "15.000.000",
    "email": "An@CongTy.vn",
}


class TestEmployee(unittest.TestCase):
    def test_tao_va_chuan_hoa(self):
        emp = Employee(**VALID)
        self.assertEqual(emp.emp_id, "NV001")
        self.assertEqual(emp.name, "Nguyễn Văn An")
        self.assertEqual(emp.salary, 15000000)
        self.assertEqual(emp.email, "an@congty.vn")

    def test_du_lieu_sai_bao_loi(self):
        for field, bad in [("emp_id", "X1"), ("name", ""), ("department", " "),
                           ("position", ""), ("salary", "-1"), ("email", "sai")]:
            data = {**VALID, field: bad}
            with self.subTest(field=field), self.assertRaises(ValueError):
                Employee(**data)

    def test_to_dict_va_from_dict_khu_hoi(self):
        emp = Employee(**VALID)
        data = emp.to_dict()
        self.assertEqual(data["salary"], 15000000)
        self.assertEqual(Employee.from_dict(data), emp)

    def test_from_dict_thieu_truong(self):
        data = dict(VALID)
        del data["email"]
        with self.assertRaisesRegex(ValueError, "email"):
            Employee.from_dict(data)

    def test_bat_bien_khong_gan_lai_duoc(self):
        emp = Employee(**VALID)
        for field, value in [("salary", -5), ("emp_id", "NV002")]:
            with self.subTest(field=field), self.assertRaises(FrozenInstanceError):
                setattr(emp, field, value)
        self.assertEqual(emp.salary, 15000000)

    def test_with_changes_tao_ban_moi_va_kiem_tra_lai(self):
        emp = Employee(**VALID)
        updated = emp.with_changes(salary="20.000.000", position="  Trưởng   nhóm ")
        self.assertEqual(updated.salary, 20000000)
        self.assertEqual(updated.position, "Trưởng nhóm")
        self.assertEqual(emp.salary, 15000000)  # bản cũ không đổi
        with self.assertRaises(ValueError):
            emp.with_changes(salary=-5)
        with self.assertRaisesRegex(ValueError, "mã"):
            emp.with_changes(emp_id="NV002")

    def test_from_dict_gia_tri_null(self):
        with self.assertRaises(ValueError):
            Employee.from_dict({**VALID, "name": None})

    def test_from_dict_bo_qua_truong_la(self):
        emp = Employee.from_dict({**VALID, "ghi_chu": "bỏ qua"})
        self.assertEqual(emp.emp_id, "NV001")


if __name__ == "__main__":
    unittest.main()
