"""Kiểm thử cho employee_manager.repository.

Mọi file đều được tạo trong thư mục tạm và tự xóa sau mỗi test,
không đụng tới data/employees.json thật.
"""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from employee_manager.models import Employee
from employee_manager.repository import CorruptDataError, EmployeeRepository, RepositoryError


def make_employee(emp_id="NV001", name="Nguyễn Văn An", salary=15000000):
    email = f"{emp_id.lower()}@congty.vn"
    return Employee(emp_id, name, "Kỹ thuật", "Lập trình viên", salary, email)


class RepositoryTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "data" / "employees.json"
        self.repo = EmployeeRepository(self.path)

    def write_file(self, text):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(text, encoding="utf-8")


class TestInMemory(RepositoryTestCase):
    def test_them_va_lay(self):
        self.repo.add(make_employee())
        self.assertEqual(len(self.repo), 1)
        self.assertEqual(self.repo.get(" nv001 ").name, "Nguyễn Văn An")
        self.assertTrue(self.repo.exists("NV001"))
        self.assertIsNone(self.repo.get("NV999"))

    def test_them_trung_ma(self):
        self.repo.add(make_employee())
        with self.assertRaises(RepositoryError):
            self.repo.add(make_employee(name="Người khác"))
        self.assertEqual(self.repo.get("NV001").name, "Nguyễn Văn An")

    def test_giu_thu_tu_them_vao(self):
        for emp_id in ["NV003", "NV001", "NV002"]:
            self.repo.add(make_employee(emp_id))
        self.assertEqual([e.emp_id for e in self.repo.get_all()], ["NV003", "NV001", "NV002"])

    def test_get_all_tra_ve_ban_sao_danh_sach(self):
        self.repo.add(make_employee())
        self.repo.get_all().clear()
        self.assertEqual(len(self.repo), 1)

    def test_replace(self):
        self.repo.add(make_employee())
        self.repo.replace(make_employee(salary=20000000))
        self.assertEqual(self.repo.get("NV001").salary, 20000000)
        with self.assertRaises(RepositoryError):
            self.repo.replace(make_employee("NV009"))

    def test_chi_nhan_doi_tuong_employee(self):
        for method in (self.repo.add, self.repo.replace):
            with self.subTest(method=method.__name__), self.assertRaises(TypeError):
                method(make_employee().to_dict())

    def test_khong_the_sua_ngam_du_lieu_dang_luu(self):
        """Lỗi 🔴 cũ: sửa object lấy từ get() rồi save() làm hỏng file."""
        self.repo.add(make_employee())
        emp = self.repo.get("NV001")
        with self.assertRaises(AttributeError):  # FrozenInstanceError là lớp con
            emp.salary = -5
        self.repo.save()
        other = EmployeeRepository(self.path)
        self.assertTrue(other.load())
        self.assertEqual(other.get("NV001").salary, 15000000)

    def test_remove(self):
        self.repo.add(make_employee())
        removed = self.repo.remove("nv001")
        self.assertEqual(removed.emp_id, "NV001")
        self.assertEqual(len(self.repo), 0)
        self.assertIsNone(self.repo.remove("NV001"))


class TestSaveLoad(RepositoryTestCase):
    def test_file_chua_ton_tai(self):
        self.assertFalse(self.repo.load())
        self.assertEqual(len(self.repo), 0)
        self.assertFalse(self.path.exists())

    def test_luu_roi_doc_lai(self):
        self.repo.add(make_employee("NV001", "Nguyễn Văn An"))
        self.repo.add(make_employee("NV002", "Trần Thị Bình", 12000000))
        self.repo.save()

        other = EmployeeRepository(self.path)
        self.assertTrue(other.load())
        self.assertEqual(other.get_all(), self.repo.get_all())

    def test_save_tao_thu_muc_va_giu_tieng_viet(self):
        self.repo.add(make_employee())
        self.repo.save()
        text = self.path.read_text(encoding="utf-8")
        self.assertIn("Nguyễn Văn An", text)  # không bị đổi thành ễ...
        self.assertFalse(self.path.with_name("employees.json.tmp").exists())

    def test_file_rong_danh_sach(self):
        self.write_file("[]")
        self.assertTrue(self.repo.load())
        self.assertEqual(len(self.repo), 0)

    def test_file_hong_khong_bi_ghi_de(self):
        self.write_file("{ day khong phai json")
        self.repo.add(make_employee())
        with self.assertRaisesRegex(RepositoryError, "hỏng"):
            self.repo.load()
        # Dữ liệu trong bộ nhớ và file hỏng đều giữ nguyên
        self.assertEqual(len(self.repo), 1)
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{ day khong phai json")

    def test_file_sai_ma_hoa(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_bytes("[{\"name\": \"Nguyễn\"}]".encode("utf-16"))
        with self.assertRaisesRegex(RepositoryError, "hỏng"):
            self.repo.load()

    def test_file_co_bom_van_doc_duoc(self):
        text = json.dumps([make_employee().to_dict()], ensure_ascii=False)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_bytes(b"\xef\xbb\xbf" + text.encode("utf-8"))
        self.assertTrue(self.repo.load())
        self.assertEqual(self.repo.get("NV001").name, "Nguyễn Văn An")

    def test_file_bat_thuong_bao_repository_error(self):
        cases = {
            "file rỗng 0 byte": "",
            "số quá dài": "[" + "1" * 5000 + "]",
            "lồng quá sâu": "[" * 100000 + "]" * 100000,
        }
        for label, content in cases.items():
            with self.subTest(label):
                self.write_file(content)
                with self.assertRaises(RepositoryError):
                    self.repo.load()

    def test_duong_dan_la_thu_muc(self):
        self.path.mkdir(parents=True)
        with self.assertRaises(RepositoryError):
            self.repo.load()

    def test_load_loi_cau_truc_giu_nguyen_bo_nho(self):
        self.repo.add(make_employee())
        self.write_file(json.dumps([{"emp_id": "NV009"}]))
        with self.assertRaises(RepositoryError):
            self.repo.load()
        self.assertEqual([e.emp_id for e in self.repo.get_all()], ["NV001"])

    def test_load_file_khong_ton_tai_xoa_bo_nho(self):
        self.repo.add(make_employee())
        self.assertFalse(self.repo.load())
        self.assertEqual(len(self.repo), 0)

    def test_save_loi_giu_file_cu_va_khong_sot_tmp(self):
        self.repo.add(make_employee())
        self.repo.save()
        old_text = self.path.read_text(encoding="utf-8")

        self.repo.add(make_employee("NV002"))
        with mock.patch("employee_manager.repository.os.replace",
                        side_effect=PermissionError("file đang bị khóa")):
            with self.assertRaises(RepositoryError):
                self.repo.save()
        self.assertEqual(self.path.read_text(encoding="utf-8"), old_text)
        self.assertFalse(self.path.with_name("employees.json.tmp").exists())

    def test_null_trong_file_bi_tu_choi(self):
        self.write_file(json.dumps([{**make_employee().to_dict(), "name": None}]))
        with self.assertRaises(RepositoryError):
            self.repo.load()

    def test_sai_cau_truc(self):
        cases = {
            "không phải list": json.dumps({"emp_id": "NV001"}),
            "phần tử không phải dict": json.dumps(["NV001"]),
            "thiếu trường": json.dumps([{"emp_id": "NV001"}]),
            "dữ liệu sai": json.dumps([{**make_employee().to_dict(), "salary": -5}]),
            "trùng mã": json.dumps([make_employee().to_dict(), make_employee().to_dict()]),
        }
        for label, content in cases.items():
            with self.subTest(label):
                self.write_file(content)
                with self.assertRaises(RepositoryError):
                    self.repo.load()



class TestErrorTypes(RepositoryTestCase):
    def test_file_hong_la_corrupt_data_error(self):
        self.write_file("{hong")
        with self.assertRaises(CorruptDataError):
            self.repo.load()

    def test_khong_mo_duoc_file_khong_phai_corrupt(self):
        self.path.mkdir(parents=True)  # đường dẫn là thư mục
        with self.assertRaises(RepositoryError) as ctx:
            self.repo.load()
        self.assertNotIsInstance(ctx.exception, CorruptDataError)

    def test_ctrl_c_khi_dang_luu_khong_sot_tmp(self):
        self.repo.add(make_employee())
        with mock.patch("employee_manager.repository.os.replace",
                        side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.repo.save()
        self.assertFalse(self.path.with_name("employees.json.tmp").exists())

if __name__ == "__main__":
    unittest.main()
