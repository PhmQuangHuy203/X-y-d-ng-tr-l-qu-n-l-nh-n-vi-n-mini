"""Kiểm thử cho employee_manager.services.

Dùng repository thật trỏ vào thư mục tạm để kiểm tra cả việc tự lưu.
"""

import tempfile
import unicodedata
import unittest
from pathlib import Path
from unittest import mock

from employee_manager.repository import EmployeeRepository, RepositoryError
from employee_manager.services import (
    SAMPLE_EMPLOYEES,
    DuplicateEmployeeError,
    EmployeeNotFoundError,
    EmployeeService,
    ServiceError,
)

NEW = ("NV010", "Hoàng Văn Em", "Kinh doanh", "Nhân viên", "9.000.000", "em.hoang@congty.vn")


class ServiceTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "employees.json"
        self.repo = EmployeeRepository(self.path)
        self.service = EmployeeService(self.repo)
        self.service.initialize()

    def reload(self):
        """Đọc lại file bằng một repository mới để chắc dữ liệu đã được lưu."""
        other = EmployeeRepository(self.path)
        other.load()
        return other

    def ids(self, employees):
        return [e.emp_id for e in employees]


class TestInitialize(ServiceTestCase):
    def test_lan_dau_tao_du_lieu_mau_va_luu(self):
        self.assertEqual(len(self.repo), len(SAMPLE_EMPLOYEES))
        self.assertEqual(len(self.reload()), len(SAMPLE_EMPLOYEES))

    def test_lan_sau_doc_file_co_san(self):
        self.service.delete_employee("NV004")
        service2 = EmployeeService(EmployeeRepository(self.path))
        self.assertFalse(service2.initialize())
        self.assertEqual(len(service2.list_employees()), len(SAMPLE_EMPLOYEES) - 1)

    def test_file_hong_khong_tao_mau_va_khong_ghi_de(self):
        self.path.write_text("hỏng", encoding="utf-8")
        service2 = EmployeeService(EmployeeRepository(self.path))
        with self.assertRaises(RepositoryError):
            service2.initialize()
        self.assertEqual(self.path.read_text(encoding="utf-8"), "hỏng")


class TestAdd(ServiceTestCase):
    def test_them_thanh_cong_va_tu_luu(self):
        emp = self.service.add_employee(*NEW)
        self.assertEqual(emp.salary, 9000000)
        self.assertIsNotNone(self.reload().get("NV010"))

    def test_trung_ma(self):
        with self.assertRaises(DuplicateEmployeeError):
            self.service.add_employee("nv001", *NEW[1:])

    def test_du_lieu_sai(self):
        with self.assertRaises(ValueError):
            self.service.add_employee("NV010", "", *NEW[2:])
        self.assertIsNone(self.repo.get("NV010"))


class TestUpdate(ServiceTestCase):
    def test_sua_mot_phan_giu_nguyen_phan_con_lai(self):
        old = self.service.get_employee("NV002")
        new = self.service.update_employee("nv002", salary="16.000.000", position=None)
        self.assertEqual(new.salary, 16000000)
        self.assertEqual(new.position, old.position)
        self.assertEqual(self.reload().get("NV002").salary, 16000000)

    def test_khong_co_thay_doi(self):
        old = self.service.get_employee("NV002")
        self.assertIs(self.service.update_employee("NV002"), old)
        self.assertIs(self.service.update_employee("NV002", name=old.name), old)

    def test_du_lieu_sai_khong_doi_gi(self):
        with self.assertRaises(ValueError):
            self.service.update_employee("NV002", salary="-1")
        self.assertEqual(self.service.get_employee("NV002").salary, 14000000)

    def test_khong_cho_doi_ma(self):
        with self.assertRaises(ValueError):
            self.service.update_employee("NV002", emp_id="NV099")

    def test_khong_ton_tai(self):
        with self.assertRaises(EmployeeNotFoundError):
            self.service.update_employee("NV999", salary=1)


class TestDelete(ServiceTestCase):
    def test_xoa_thanh_cong_va_tu_luu(self):
        removed = self.service.delete_employee("nv003")
        self.assertEqual(removed.emp_id, "NV003")
        self.assertIsNone(self.reload().get("NV003"))

    def test_khong_ton_tai(self):
        with self.assertRaisesRegex(EmployeeNotFoundError, "NV999"):
            self.service.delete_employee(" nv999 ")


class TestRollback(ServiceTestCase):
    """Lưu file lỗi thì dữ liệu trong bộ nhớ phải quay về như cũ."""

    def save_fails(self):
        return mock.patch.object(self.repo, "save", side_effect=RepositoryError("đĩa đầy"))

    def test_them(self):
        with self.save_fails(), self.assertRaises(RepositoryError):
            self.service.add_employee(*NEW)
        self.assertIsNone(self.repo.get("NV010"))

    def test_sua(self):
        with self.save_fails(), self.assertRaises(RepositoryError):
            self.service.update_employee("NV002", salary=99000000)
        self.assertEqual(self.repo.get("NV002").salary, 14000000)

    def test_xoa_giu_dung_thu_tu(self):
        before = self.ids(self.service.list_employees())
        with self.save_fails(), self.assertRaises(RepositoryError):
            self.service.delete_employee("NV002")
        self.assertEqual(self.ids(self.service.list_employees()), before)


class TestQueries(ServiceTestCase):
    def test_tim_theo_ten(self):
        self.assertEqual(self.ids(self.service.search_by_name("  NGUYỄN ")), ["NV001"])
        self.assertEqual(self.ids(self.service.search_by_name("minh")), ["NV003"])
        self.assertEqual(self.service.search_by_name("không có"), [])
        self.assertEqual(self.service.search_by_name("   "), [])

    def test_tim_khong_phu_thuoc_kieu_go_unicode(self):
        decomposed = unicodedata.normalize("NFD", "Nguyễn")
        self.assertEqual(self.ids(self.service.search_by_name(decomposed)), ["NV001"])

    def test_loc_phong_ban(self):
        self.assertEqual(self.ids(self.service.filter_by_department("kỹ  THUẬT")), ["NV001", "NV003"])
        self.assertEqual(self.service.filter_by_department("Kỹ"), [])  # phải khớp nguyên tên

    def test_danh_sach_phong_ban(self):
        self.assertEqual(self.service.departments(), ["Kế toán", "Kỹ thuật", "Nhân sự"])

    def test_sap_xep_luong(self):
        self.service.add_employee("NV005", "Võ Văn Phúc", "Kế toán", "Kế toán viên", 14000000,
                                  "phuc.vo@congty.vn")
        desc = self.ids(self.service.sort_by_salary())
        self.assertEqual(desc, ["NV001", "NV003", "NV002", "NV005", "NV004"])
        asc = self.ids(self.service.sort_by_salary(descending=False))
        self.assertEqual(asc, ["NV004", "NV002", "NV005", "NV003", "NV001"])
        # Không làm đổi thứ tự gốc
        self.assertEqual(self.ids(self.service.list_employees())[-1], "NV005")



class TestStatistics(ServiceTestCase):
    def test_thong_ke(self):
        stats = self.service.statistics()
        self.assertEqual(stats["count"], 4)
        self.assertEqual(stats["total_salary"], 69000000)
        self.assertEqual(stats["average_salary"], 17250000)
        self.assertEqual(stats["min_salary"], 12000000)
        self.assertEqual(stats["max_salary"], 25000000)
        self.assertEqual(stats["by_department"]["Kỹ thuật"],
                         {"count": 2, "total_salary": 43000000, "average_salary": 21500000})
        self.assertEqual(list(stats["by_department"]), ["Kế toán", "Kỹ thuật", "Nhân sự"])

    def test_danh_sach_rong(self):
        for emp in self.service.list_employees():
            self.service.delete_employee(emp.emp_id)
        stats = self.service.statistics()
        self.assertEqual(stats, {"count": 0, "total_salary": 0, "average_salary": 0.0,
                                 "min_salary": 0, "max_salary": 0, "by_department": {}})
        self.assertEqual(self.service.next_employee_id(), "NV001")



class TestReviewFixes(ServiceTestCase):
    """Các lỗi được python-reviewer phát hiện ở GĐ3."""

    def add_dept(self, emp_id, department):
        self.service.add_employee(emp_id, "Tên Thử", department, "Nhân viên", 10000000,
                                  f"{emp_id.lower()}@congty.vn")

    def test_phong_ban_xep_theo_tieng_viet(self):
        for emp_id, dept in [("NV005", "Đào tạo"), ("NV006", "Ánh sáng"),
                             ("NV007", "Bảo vệ"), ("NV008", "Dịch vụ")]:
            self.add_dept(emp_id, dept)
        self.assertEqual(self.service.departments(),
                         ["Ánh sáng", "Bảo vệ", "Dịch vụ", "Đào tạo",
                          "Kế toán", "Kỹ thuật", "Nhân sự"])
        self.assertEqual(list(self.service.statistics()["by_department"]),
                         self.service.departments())

    def test_phong_ban_khac_hoa_thuong_va_nfd_duoc_gop(self):
        self.add_dept("NV005", "kế TOÁN")
        self.add_dept("NV006", unicodedata.normalize("NFD", "Kế toán"))
        stats = self.service.statistics()["by_department"]
        self.assertEqual(stats["Kế toán"]["count"], 3)
        self.assertEqual(len(stats), 3)

    def test_goi_y_ma_lay_max_cong_1(self):
        self.assertEqual(self.service.next_employee_id(), "NV005")
        self.service.delete_employee("NV002")  # không dùng lại mã ở giữa
        self.assertEqual(self.service.next_employee_id(), "NV005")

    def test_goi_y_ma_khi_da_co_nv999(self):
        self.service.add_employee("NV999", *NEW[1:])
        self.assertEqual(self.service.next_employee_id(), "NV005")  # mã trống nhỏ nhất

    def test_goi_y_ma_khi_het_sach(self):
        from employee_manager.models import Employee
        for n in range(5, 1000):
            self.repo.add(Employee(f"NV{n:03d}", "A", "B", "C", 1, "a@b.co"))
        self.assertIsNone(self.service.next_employee_id())

    def test_sua_sai_ten_truong(self):
        with self.assertRaisesRegex(ServiceError, "luong"):
            self.service.update_employee("NV002", luong=1)

    def test_loi_du_lieu_vua_la_service_error_vua_la_value_error(self):
        with self.assertRaises(ServiceError):
            self.service.add_employee("NV010", "", *NEW[2:])
        with self.assertRaises(ValueError):
            self.service.update_employee("NV002", salary="-1")

    def test_ctrl_c_khi_luu_van_hoan_tac(self):
        with mock.patch.object(self.repo, "save", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.service.add_employee(*NEW)
        self.assertIsNone(self.repo.get("NV010"))

    def test_tu_khoa_khong_phai_chuoi(self):
        self.add_dept("NV005", "Kỹ thuật")
        self.service.update_employee("NV005", name="Nonea Ba")
        self.assertEqual(self.service.search_by_name(None), [])
        self.assertEqual(self.service.filter_by_department(None), [])
        self.assertIsNone(self.service.find_department(None))

    def test_tim_khong_dau_va_co_dau(self):
        self.add_dept("NV005", "Kỹ thuật")
        self.service.update_employee("NV005", name="Đỗ Văn Nguyên")
        self.assertEqual(self.ids(self.service.search_by_name("nguyen")), ["NV001", "NV005"])
        self.assertEqual(self.ids(self.service.search_by_name("Nguyễn")), ["NV001"])
        self.assertEqual(self.ids(self.service.search_by_name("do van")), ["NV005"])
        self.assertEqual(self.ids(self.service.search_by_name("VAN")), ["NV001", "NV005"])

    def test_find_department(self):
        self.assertEqual(self.service.find_department("  KẾ   toán "), "Kế toán")
        self.assertIsNone(self.service.find_department("Kế"))

    def test_initialize_luu_loi_thi_hoan_tac(self):
        path = self.path.with_name("moi.json")
        repo = EmployeeRepository(path)
        service = EmployeeService(repo)
        with mock.patch.object(repo, "save", side_effect=RepositoryError("đĩa đầy")):
            with self.assertRaises(RepositoryError):
                service.initialize()
        self.assertEqual(len(repo), 0)

    def test_luong_trung_binh_la_so_thuc(self):
        self.service.update_employee("NV004", salary=12000001)
        stats = self.service.statistics()
        self.assertIsInstance(stats["average_salary"], float)
        self.assertAlmostEqual(stats["average_salary"], 69000001 / 4)

    def test_sap_xep_danh_sach_rong(self):
        for emp in self.service.list_employees():
            self.service.delete_employee(emp.emp_id)
        self.assertEqual(self.service.sort_by_salary(), [])

    def test_exists(self):
        self.assertTrue(self.service.exists(" nv001 "))
        self.assertFalse(self.service.exists("NV999"))

if __name__ == "__main__":
    unittest.main()
