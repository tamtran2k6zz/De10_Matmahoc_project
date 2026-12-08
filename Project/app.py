"""Chạy ứng dụng bằng python Project/app.py."""

import sqlite3
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import appearance as ui
from vault import GROUPS, Vault, VaultError, generate_password


class Application:
    def __init__(self, root, idle_seconds=300, clock=time.monotonic):
        self.root = root
        self.idle_seconds, self.clock = idle_seconds, clock
        self.last_activity = clock()
        self.session = None
        self.path = Path.home() / "KhoCaNhan.kho"
        root.title("Kho cá nhân")
        root.geometry("1020x660")
        root.minsize(720, 550)
        ui.configure(root)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(0, weight=1)
        root.bind("<Configure>", self.fit)
        root.bind("<Control-l>", lambda _: self.lock() if self.session else None)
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

    def fit(self, event=None):
        if event is not None and event.widget is not self.root:
            return
        compact = 1 < self.root.winfo_width() < 890
        if compact == self.compact:
            return
        self.compact = compact
        if compact:
            self.sidebar.grid(row=0, column=0, columnspan=2, sticky="ew")
            self.main.grid(row=1, column=0, columnspan=2, sticky="nsew")
            self.root.rowconfigure(0, weight=0)
            self.root.rowconfigure(1, weight=1)
            self.brand.pack_forget()
            self.state.pack_forget()
        else:
            self.sidebar.grid(row=0, column=0, columnspan=1, sticky="ns")
            self.main.grid(row=0, column=1, columnspan=1, sticky="nsew")
            self.root.rowconfigure(0, weight=1)
            self.root.rowconfigure(1, weight=0)
            self.brand.pack(side="top", before=self.nav, anchor="w", padx=14, pady=(22, 26))
            self.state.pack(side="bottom", fill="x", padx=16, pady=20)
        for button in self.nav.winfo_children():
            button.pack_forget()
            button.pack(side="left" if compact else "top", fill="x", padx=5, pady=2)

    def page(self, title, active, subtitle=""):
        for child in self.root.winfo_children():
            child.destroy()
        self.root.unbind("<Control-f>")
        self.root.unbind("<Escape>")
        self.sidebar = tk.Frame(self.root, background=ui.NAV)
        self.brand = tk.Frame(self.sidebar, background=ui.NAV)
        ui.lock_mark(self.brand).pack(side="left", padx=(0, 8))
        tk.Label(self.brand, text="Kho cá nhân", background=ui.NAV, foreground=ui.TEXT,
                 font=(ui.FONT, 14, "bold")).pack(side="left")
        self.nav = tk.Frame(self.sidebar, background=ui.NAV)
        self.nav.pack(fill="x", padx=6, pady=6)
        if self.session:
            links = [("list", "Danh sách tài khoản", self.dashboard),
                     ("backup", "Sao lưu", self.backup), ("lock", "Khóa kho", self.lock)]
        else:
            links = [("open", "Mở khóa kho", self.access), ("new", "Tạo kho mới", lambda: self.access("new")),
                     ("restore", "Khôi phục bản sao", lambda: self.access("restore"))]
        for key, label, action in links:
            style = "Current.Nav.TButton" if key == active else "Nav.TButton"
            self.button(self.nav, label, action, style=style)
        self.state = tk.Frame(self.sidebar, background=ui.NAV)
        tk.Frame(self.state, height=1, background=ui.LINE).pack(fill="x", pady=(0, 12))
        tk.Label(self.state, text="Kho đang mở" if self.session else "Kho đang khóa",
                 bg=ui.NAV, fg=ui.MINT, font=(ui.FONT, 10, "bold")).pack(anchor="w")
        tk.Label(self.state, text=self.path.name if self.session else "Lưu trữ trên thiết bị",
                 wraplength=155, bg=ui.NAV, fg=ui.MUTED, font=(ui.FONT, 9)).pack(anchor="w")
        self.main = ttk.Frame(self.root, style="Base.TFrame", padding=(22, 12))
        self.compact = None
        self.fit()
        heading = ttk.Frame(self.main, style="Base.TFrame")
        heading.pack(fill="x")
        ttk.Label(heading, text=title, style="Title.TLabel").pack(side="left")
        self.heading = heading
        if subtitle:
            ttk.Label(self.main, text=subtitle, style="Sub.TLabel", wraplength=550).pack(anchor="w", pady=(0, 8))
        self.note = ttk.Label(self.main, text="", style="Error.TLabel", wraplength=590)
        self.note.pack(side="bottom", fill="x", pady=(4, 0))
        edge = tk.Frame(self.main, bg=ui.LINE, padx=1, pady=1)
        edge.pack(fill="both" if self.session else "x", expand=bool(self.session), pady=(8, 0))
        self.body = ttk.Frame(edge, padding=(18, 12))
        self.body.pack(fill="both", expand=True)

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

    def button(self, parent, text, command, primary=False, style=None):
        return ttk.Button(parent, text=text, cursor="hand2", command=lambda: self.run(command),
                          style=style or ("Primary.TButton" if primary else "TButton"))

    @staticmethod
    def entry(parent, label, secret=False, value=""):
        ttk.Label(parent, text=label).pack(anchor="w")
        field = ttk.Entry(parent, show="•" if secret else "", exportselection=False)
        field.pack(fill="x", pady=(3, 8))
        field.insert(0, value)
        return field

    def access(self, mode="open", note="", source=None):
        titles = {"open": "Mở khóa kho", "new": "Tạo kho cá nhân", "restore": "Khôi phục bản sao"}
        self.page(titles[mode], mode, "Kho thông tin đăng nhập cá nhân")
        form = ttk.Frame(self.body)
        form.pack(fill="x")
        hint = "Chọn bản sao mã hóa và lưu kho phục hồi vào một tệp mới." if mode == "restore" else (
            "Đặt mật khẩu chính có ít nhất 12 ký tự." if mode == "new"
            else "Nhập mật khẩu chính để xem danh sách tài khoản.")
        ttk.Label(form, text="Bản sao mã hóa" if mode == "restore" else "Tệp kho", style="PanelTitle.TLabel").pack(anchor="w")
        ttk.Label(form, text=hint, style="Hint.TLabel").pack(anchor="w", pady=(3, 12))
        row = ttk.Frame(form)
        row.pack(fill="x", pady=(0, 10))
        target = source if mode == "restore" else self.path
        ttk.Label(row, text=str(target or "Chưa chọn bản sao"), wraplength=390).pack(side="left")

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
        if mode != "open":
            self.button(actions, "Quay lại", self.access).pack(side="left")
        for field in (master, confirm):
            if field is not None:
                field.bind("<Return>", lambda _: self.run(submit))
        master.focus_set()
        self.note.configure(text=note, style="Info.TLabel")

    def choose_new(self, title, suffix):
        return filedialog.asksaveasfilename(parent=self.root, title=title, defaultextension=suffix,
                                            filetypes=[("Tệp mới", "*" + suffix)])

    def dashboard(self, note=""):
        self.page("Danh sách tài khoản", "list")
        self.button(self.heading, "Thêm tài khoản", self.editor, True).pack(side="right")
        search = self.entry(self.body, "Tìm theo dịch vụ hoặc tên đăng nhập")
        self.root.bind("<Control-f>", lambda _: search.focus_set())
        actions = ttk.Frame(self.body)
        actions.pack(side="bottom", fill="x", pady=(10, 0))
        count = ttk.Label(actions, style="Hint.TLabel")
        count.pack(side="right")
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
        table.tag_configure("alternate", background="#203047")
        empty = ttk.Label(pane, text="", style="Hint.TLabel")

        def refresh(*_):
            if self.expire() or not self.session:
                return
            children = table.get_children()
            if children:
                table.delete(*children)
            items = self.session.search(query.get())
            count.configure(text=f"{len(items)} tài khoản")
            for index, item in enumerate(items):
                table.insert("", "end", iid=item.id, values=(item.service, item.username),
                             tags=("alternate",) if index % 2 else ())
            if items:
                empty.place_forget()
            else:
                empty.configure(text="Không có kết quả phù hợp." if query.get() else "Kho trống. Chọn “Thêm tài khoản” để bắt đầu.")
                empty.place(relx=0.5, rely=0.55, anchor="center")
            update_actions()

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

        # Tk validation also fires for mouse paste and programmatic edits.
        query = tk.StringVar(master=search)
        search.configure(textvariable=query)
        trace_id = query.trace_add("write", refresh)
        search.bind("<Destroy>", lambda _: query.trace_remove("write", trace_id))
        table.bind("<Double-1>", lambda _: self.run(edit))
        table.bind("<Return>", lambda _: self.run(edit))
        edit_button = self.button(actions, "Xem / sửa", edit)
        delete_button = self.button(actions, "Xóa", remove, style="Danger.TButton")
        for button in (edit_button, delete_button):
            button.pack(side="left", padx=(0, 8))

        def update_actions(*_):
            for button in (edit_button, delete_button):
                button.state(["!disabled"] if table.selection() else ["disabled"])

        table.bind("<<TreeviewSelect>>", update_actions)
        refresh()
        self.note.configure(text=note, style="Info.TLabel")

    def backup(self):
        session = self.session
        destination = self.choose_new("Lưu bản sao mã hóa vào tệp mới", ".ksao")
        if destination and not self.expire() and self.session is session:
            session.backup(destination)
            self.note.configure(text="Đã lưu bản sao mã hóa.", style="Info.TLabel")

    def editor(self, account=None):
        self.page("Sửa tài khoản" if account else "Thêm tài khoản", "editor")
        self.root.bind("<Escape>", lambda _: self.run(self.dashboard))
        service = self.entry(self.body, "Dịch vụ", value=account.service if account else "")
        username = self.entry(self.body, "Tên đăng nhập", value=account.username if account else "")
        password = self.entry(self.body, "Mật khẩu tài khoản", True, account.password if account else "")
        visible = tk.BooleanVar()
        ttk.Checkbutton(self.body, text="Hiện mật khẩu", variable=visible,
                        command=lambda: password.configure(show="" if visible.get() else "•")).pack(anchor="w")
        ttk.Separator(self.body).pack(fill="x", pady=(10, 6))
        ttk.Label(self.body, text="Bộ sinh mật khẩu", style="PanelTitle.TLabel").pack(anchor="w")
        options = ttk.Frame(self.body)
        options.pack(fill="x", pady=(4, 5))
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
