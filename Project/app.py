"""Chạy ứng dụng bằng python Project/app.py."""

import sqlite3
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from vault import GROUPS, Vault, VaultError, generate_password


class Application:
    def __init__(self, root, idle_seconds=300, clock=time.monotonic):
        self.root = root
        self.idle_seconds, self.clock = idle_seconds, clock
        self.last_activity = clock()
        self.session = None
        self.path = Path.home() / "KhoCaNhan.kho"
        root.title("Kho cá nhân")
        root.geometry("820x540")
        root.minsize(680, 480)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", 10), background="#f4f6f7", foreground="#172d37")
        style.configure("TButton", padding=(12, 7))
        style.configure("Primary.TButton", background="#185b57", foreground="white")
        style.map("Primary.TButton", background=[("active", "#124842")])
        style.configure("Title.TLabel", font=("Segoe UI", 23, "bold"))
        style.configure("Hint.TLabel", foreground="#455d65")
        style.configure("Error.TLabel", foreground="#942e21")
        style.configure("Treeview", rowheight=30, fieldbackground="white")
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        root.configure(background="#f4f6f7")
        for event in ("<KeyPress>", "<ButtonPress>", "<Motion>", "<MouseWheel>"):
            root.bind_all(event, self.activity, add="+")
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.report_callback_exception = self.unexpected_error
        self.access()
        self.timer = root.after(500, self.tick)

    def unexpected_error(self, *_):
        self.lock("Đã khóa kho sau lỗi giao diện. Bạn có thể mở lại kho.")

    def close(self):
        self.root.after_cancel(self.timer)
        if self.session:
            self.session.lock()
        self.root.destroy()

    def expire(self):
        if self.session and self.clock() - self.last_activity >= self.idle_seconds:
            self.lock("Kho đã tự khóa do không có thao tác.")
            return True
        return False

    def activity(self, _event):
        if self.session and not self.expire():
            self.last_activity = self.clock()

    def tick(self):
        self.expire()
        self.timer = self.root.after(500, self.tick)

    def lock(self, note="Kho đã khóa."):
        if self.session:
            self.session.lock()
            self.session = None
        self.access(note=note)

    def page(self, title):
        for child in self.root.winfo_children():
            child.destroy()
        self.body = ttk.Frame(self.root, padding=(24, 18))
        self.body.pack(fill="both", expand=True)
        bar = ttk.Frame(self.body)
        bar.pack(fill="x", pady=(0, 12))
        ttk.Label(bar, text=title, style="Title.TLabel").pack(side="left")
        if self.session:
            self.button(bar, "Khóa kho", self.lock).pack(side="right")
        self.note = ttk.Label(self.body, text="", style="Error.TLabel", wraplength=620)
        self.note.pack(side="bottom", fill="x", pady=(8, 0))

    def run(self, command):
        if self.expire():
            return
        try:
            command()
        except VaultError as exc:
            self.note.configure(text=str(exc), style="Error.TLabel")
        except FileExistsError:
            self.note.configure(text="Tên tệp đã được sử dụng. Hãy chọn tên mới.", style="Error.TLabel")
        except (OSError, sqlite3.Error):
            self.note.configure(text="Không thể đọc hoặc ghi tệp. Hãy kiểm tra vị trí và quyền truy cập.",
                                style="Error.TLabel")

    def button(self, parent, text, command, primary=False):
        return ttk.Button(parent, text=text, command=lambda: self.run(command),
                          style="Primary.TButton" if primary else "TButton")

    @staticmethod
    def entry(parent, label, secret=False, value=""):
        ttk.Label(parent, text=label).pack(anchor="w")
        field = ttk.Entry(parent, show="•" if secret else "", exportselection=False)
        field.pack(fill="x", pady=(3, 8))
        field.insert(0, value)
        return field

    def access(self, mode="open", note="", source=None):
        titles = {"open": "Mở khóa kho", "new": "Tạo kho cá nhân", "restore": "Khôi phục bản sao"}
        self.page(titles[mode])
        form = ttk.Frame(self.body)
        form.pack(fill="x")
        hint = "Chọn bản sao mã hóa và lưu kho phục hồi vào một tệp mới." if mode == "restore" else (
            "Đặt mật khẩu chính có ít nhất 12 ký tự." if mode == "new"
            else "Nhập mật khẩu chính để xem danh sách tài khoản.")
        ttk.Label(form, text=hint, style="Hint.TLabel").pack(anchor="w", pady=(0, 12))
        row = ttk.Frame(form)
        row.pack(fill="x", pady=(0, 10))
        target = source if mode == "restore" else self.path
        ttk.Label(row, text=str(target or "Chưa chọn bản sao"), wraplength=490).pack(side="left")

        def choose():
            if mode == "new":
                selected = self.choose_new("Chọn vị trí tạo kho", ".kho")
            else:
                ext = "*.ksao" if mode == "restore" else "*.kho"
                selected = filedialog.askopenfilename(parent=self.root, filetypes=[("Tệp kho", ext), ("Tất cả", "*")])
            if selected:
                if mode != "restore":
                    self.path = Path(selected)
                self.access(mode, source=selected)

        self.button(row, "Chọn tệp…", choose).pack(side="right")
        master = self.entry(form, "Mật khẩu chính", True)
        confirm = self.entry(form, "Nhập lại mật khẩu chính", True) if mode == "new" else None

        def submit():
            password = master.get()
            master.delete(0, "end")
            if mode == "new":
                matched = password == confirm.get()
                confirm.delete(0, "end")
                if not matched:
                    raise VaultError("Hai lần nhập mật khẩu chưa khớp.")
                session = Vault.create(self.path, password)
            elif mode == "restore":
                if not source:
                    raise VaultError("Hãy chọn bản sao để khôi phục.")
                destination = self.choose_new("Lưu kho phục hồi vào tệp mới", ".kho")
                if not destination:
                    return
                session = Vault.restore(source, destination, password)
            else:
                session = Vault.open(self.path, password)
            self.path, self.session = session.path, session
            self.last_activity = self.clock()
            self.dashboard()

        actions = ttk.Frame(form)
        actions.pack(fill="x", pady=5)
        self.button(actions, {"new": "Tạo kho", "open": "Mở khóa", "restore": "Khôi phục"}[mode],
                    submit, True).pack(side="left", padx=(0, 8))
        if mode == "open":
            self.button(actions, "Tạo kho mới", lambda: self.access("new")).pack(side="left", padx=(0, 8))
            self.button(actions, "Khôi phục bản sao", lambda: self.access("restore")).pack(side="left")
        else:
            self.button(actions, "Quay lại", self.access).pack(side="left")
        for field in (master, confirm):
            if field is not None:
                field.bind("<Return>", lambda _: self.run(submit))
        master.focus_set()
        self.note.configure(text=note)

    def choose_new(self, title, suffix):
        return filedialog.asksaveasfilename(parent=self.root, title=title, defaultextension=suffix,
                                            filetypes=[("Tệp mới", "*" + suffix)])

    def dashboard(self, note=""):
        self.page("Danh sách tài khoản")
        search = self.entry(self.body, "Tìm theo dịch vụ hoặc tên đăng nhập")
        actions = ttk.Frame(self.body)
        actions.pack(side="bottom", fill="x", pady=(10, 0))
        pane = ttk.Frame(self.body)
        pane.pack(fill="both", expand=True)
        table = ttk.Treeview(pane, columns=("service", "username"), show="headings", selectmode="browse")
        for name, label in (("service", "Dịch vụ"), ("username", "Tên đăng nhập")):
            table.heading(name, text=label, anchor="w")
            table.column(name, width=220, minwidth=100)
        scroll = ttk.Scrollbar(pane, command=table.yview)
        table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        table.pack(fill="both", expand=True)

        def refresh(*_):
            if self.expire() or not self.session:
                return
            children = table.get_children()
            if children:
                table.delete(*children)
            for item in self.session.search(search.get()):
                table.insert("", "end", iid=item.id, values=(item.service, item.username))

        def selected():
            ids = table.selection()
            if not ids:
                raise VaultError("Chọn một tài khoản trong danh sách.")
            return ids[0]

        def edit():
            account_id = selected()
            self.editor(next(a for a in self.session.search() if a.id == account_id))

        def remove():
            session, account_id = self.session, selected()
            yes = messagebox.askyesno("Xóa tài khoản", "Xóa tài khoản đã chọn khỏi kho này?", parent=self.root)
            if yes and not self.expire() and self.session is session:
                session.delete(account_id)
                self.dashboard("Đã xóa tài khoản.")

        def backup():
            session = self.session
            destination = self.choose_new("Lưu bản sao mã hóa vào tệp mới", ".ksao")
            if destination and not self.expire() and self.session is session:
                session.backup(destination)
                self.note.configure(text="Đã lưu bản sao mã hóa.", style="Hint.TLabel")

        search.bind("<KeyRelease>", refresh)
        table.bind("<Double-1>", lambda _: self.run(edit))
        for label, command in (("Thêm tài khoản", self.editor), ("Xem / sửa", edit),
                               ("Xóa", remove), ("Sao lưu", backup)):
            self.button(actions, label, command, label == "Thêm tài khoản").pack(side="left", padx=(0, 8))
        refresh()
        self.note.configure(text=note, style="Hint.TLabel")

    def editor(self, account=None):
        self.page("Sửa tài khoản" if account else "Thêm tài khoản")
        service = self.entry(self.body, "Dịch vụ", value=account.service if account else "")
        username = self.entry(self.body, "Tên đăng nhập", value=account.username if account else "")
        password = self.entry(self.body, "Mật khẩu tài khoản", True, account.password if account else "")
        visible = tk.BooleanVar()
        ttk.Checkbutton(self.body, text="Hiện mật khẩu", variable=visible,
                        command=lambda: password.configure(show="" if visible.get() else "•")).pack(anchor="w")
        options = ttk.Frame(self.body)
        options.pack(fill="x", pady=(12, 8))
        ttk.Label(options, text="Độ dài").pack(side="left")
        length = ttk.Spinbox(options, from_=12, to=128, width=4)
        length.set("20")
        length.pack(side="left", padx=5)
        groups = {name: tk.BooleanVar(value=True) for name in GROUPS}
        for name, enabled in groups.items():
            ttk.Checkbutton(options, text=name, variable=enabled).pack(side="left", padx=3)

        def generate():
            try:
                size = int(length.get())
            except ValueError:
                raise VaultError("Độ dài phải là số nguyên từ 12 đến 128.") from None
            result = generate_password(size, [name for name, var in groups.items() if var.get()])
            password.delete(0, "end")
            password.insert(0, result)

        def save():
            self.session.put(service.get(), username.get(), password.get(), account.id if account else None)
            self.dashboard("Đã lưu tài khoản.")

        self.button(options, "Sinh mật khẩu", generate).pack(side="left", padx=4)
        actions = ttk.Frame(self.body)
        actions.pack(fill="x", pady=8)
        self.button(actions, "Lưu tài khoản", save, True).pack(side="left", padx=(0, 8))
        self.button(actions, "Hủy", self.dashboard).pack(side="left")
        service.focus_set()


if __name__ == "__main__":
    root = tk.Tk()
    Application(root)
    root.mainloop()
