import secrets
import tkinter as tk
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from tkinter import ttk
from unittest.mock import patch

from app import Application
from vault import Vault


class InterfaceTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = tk.Tk()
        self.root.withdraw()
        self.now = 1000
        self.app = Application(self.root, clock=lambda: self.now)
        self.addCleanup(self.app.close)
        self.app.path = Path(directory.name) / "demo.kho"
        self.master = secrets.token_urlsafe(18)
        self.app.access()

    def widgets(self, parent=None):
        for child in (parent or self.root).winfo_children():
            yield child
            yield from self.widgets(child)

    def click(self, text):
        self.root.update()
        button = next(w for w in self.widgets() if isinstance(w, ttk.Button) and w.cget("text") == text)
        button.invoke()

    def fields(self):
        return [w for w in self.widgets() if type(w) is ttk.Entry]

    def create(self):
        self.click("Tạo kho mới")
        for field in self.fields():
            field.insert(0, self.master)
        self.click("Tạo kho")
        self.assertIsNotNone(self.app.session)

    def test_create_generate_save_lock_and_reopen(self):
        self.create()
        self.click("Thêm tài khoản")
        service, username, password = self.fields()
        service.insert(0, "Thư thử")
        username.insert(0, "sv-demo")
        self.click("Sinh mật khẩu")
        self.assertEqual(len(password.get()), 20)
        self.assertTrue(password.cget("show"))
        self.click("Lưu tài khoản")
        table = next(w for w in self.widgets() if isinstance(w, ttk.Treeview))
        row = table.get_children()[0]
        self.assertEqual(tuple(table.item(row)["values"]), ("Thư thử", "sv-demo"))
        table.selection_set(row)
        self.click("Xem / sửa")
        self.assertEqual(self.fields()[1].get(), "sv-demo")
        self.click("Khóa kho")
        self.assertIsNone(self.app.session)
        self.assertFalse(table.winfo_exists())
        self.fields()[0].insert(0, self.master + "x")
        self.click("Mở khóa")
        self.assertIsNone(self.app.session)
        self.assertEqual(self.fields()[0].get(), "")
        self.fields()[0].insert(0, self.master)
        self.click("Mở khóa")
        self.assertEqual(len(self.app.session.search()), 1)

    def test_idle_while_editing_discards_draft(self):
        self.create()
        self.click("Thêm tài khoản")
        secret_field = self.fields()[-1]
        secret_field.insert(0, "unsaved-demo")
        self.now += 290
        self.app.activity(None)
        self.now += 299
        self.assertFalse(self.app.expire())
        self.now += 1
        self.click("Lưu tài khoản")
        self.assertIsNone(self.app.session)
        self.assertFalse(secret_field.winfo_exists())
        self.assertEqual(Vault.open(self.app.path, self.master).search(), [])

    def test_timer_locks_without_an_input_event(self):
        self.create()
        self.root.after_cancel(self.app.timer)
        self.now += 301
        self.app.tick()
        self.assertIsNone(self.app.session)
        self.assertIn("tự khóa", self.app.note.cget("text"))

    def test_backup_and_restore_through_ui(self):
        self.create()
        self.app.session.put("Đào tạo", "demo", "fixture")
        backup = self.app.path.with_suffix(".ksao")
        target = self.app.path.with_name("restored.kho")
        with patch.object(self.app, "choose_new", return_value=str(backup)):
            self.click("Sao lưu")
        self.click("Khóa kho")
        self.click("Khôi phục bản sao")
        with patch("app.filedialog.askopenfilename", return_value=str(backup)):
            self.click("Chọn tệp…")
        self.fields()[0].insert(0, self.master)
        with patch.object(self.app, "choose_new", return_value=str(target)):
            self.click("Khôi phục")
        self.assertEqual(self.app.path, target)
        self.assertEqual(self.app.session.search()[0].service, "Đào tạo")

    def test_filter_selection_and_narrow_layout(self):
        self.create()
        for service in ("Thư thử", "Lịch thử"):
            self.app.session.put(service, "demo", "fixture")
        self.app.dashboard()
        search = self.fields()[0]
        table = next(w for w in self.widgets() if isinstance(w, ttk.Treeview))
        delete = next(w for w in self.widgets() if isinstance(w, ttk.Button) and w.cget("text") == "Xóa")
        self.assertTrue(delete.instate(["disabled"]))
        search.insert(0, "LỊCH")
        self.assertEqual(len(table.get_children()), 1)
        self.assertEqual(table.item(table.get_children()[0])["values"][0], "Lịch thử")
        self.click("Xóa bộ lọc")
        self.assertEqual(search.get(), "")
        self.assertEqual(len(table.get_children()), 2)
        table.selection_set(table.get_children()[0])
        self.root.update()
        self.assertFalse(delete.instate(["disabled"]))
        self.root.deiconify()
        self.root.geometry("720x550")
        self.root.update()
        self.assertTrue(self.app.compact)
        self.assertLessEqual(delete.winfo_rootx() + delete.winfo_width(),
                             self.root.winfo_rootx() + self.root.winfo_width())
        self.click("Khóa kho")
        self.assertIsNone(self.app.session)

    def test_three_scene_tracks_lock_state_and_viewport(self):
        from vault_art import projected_faces

        self.root.deiconify()
        self.root.update()
        self.assertTrue(self.app.art.find_withtag("model"))
        locked = projected_faces(False, 0)
        self.assertNotEqual(locked, projected_faces(False, 8))
        self.create()
        self.root.update()
        self.assertTrue(self.app.art.opened)
        self.assertNotEqual(locked, projected_faces(True, 0))
        self.root.geometry("720x550")
        self.click("Thêm tài khoản")
        self.app.notify("Thông báo kiểm thử.")
        self.root.update()
        self.assertFalse(self.app.art.winfo_ismapped())
        for label in ("Lưu tài khoản", "Sinh mật khẩu"):
            button = next(w for w in self.widgets() if isinstance(w, ttk.Button) and w.cget("text") == label)
            self.assertTrue(button.winfo_ismapped())
            self.assertLessEqual(button.winfo_rooty() + button.winfo_height(),
                                 self.root.winfo_rooty() + self.root.winfo_height())
        self.root.geometry("1080x690")
        self.click("Khóa kho")
        self.root.update()
        self.assertFalse(self.app.art.opened)
        self.assertTrue(self.app.art.find_withtag("model"))

    def test_lock_clears_only_clipboard_content_owned_by_the_app(self):
        # Use an isolated clipboard so the test cannot erase the user's data.
        clipboard = []
        with patch.object(self.root, "clipboard_clear", side_effect=clipboard.clear), \
             patch.object(self.root, "clipboard_append", side_effect=clipboard.append), \
             patch.object(self.root, "clipboard_get", side_effect=lambda: clipboard[-1]):
            for replaced in (False, True):
                self.app.copy_secret("demo")
                if replaced:
                    clipboard[:] = ["new copy"]
                self.app.lock()
                self.assertEqual(clipboard, ["new copy"] if replaced else [])
                self.assertIsNone(self.app._clip_secret)
