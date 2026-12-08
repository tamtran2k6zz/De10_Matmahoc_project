"""Chạy ứng dụng bằng python Project/app.py."""

import sqlite3
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import appearance as ui
from vault import GROUPS, Vault, VaultError, generate_password
from vault_art import VaultArt


class Application:
    def __init__(self, root, idle_seconds=300, clock=time.monotonic):
        self.root = root
        self.idle_seconds, self.clock = idle_seconds, clock
        self.last_activity = clock()
        self.session = None
        self.path = Path.home() / "KhoCaNhan.kho"
        self._clip_timer = None
        self._clip_secret = None
        self.compact = None

        root.title("Kho cá nhân")
        root.geometry("1080x690")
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
        self.clear_clipboard()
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
        self.clear_clipboard()
        if self.session:
            self.session.lock()
            self.session = None
        self.access(note=note)

    def copy_secret(self, text, label="mật khẩu"):
        """Sao chép vào clipboard và tự động xóa sau 15 giây."""
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update_idletasks()
        self._clip_secret = text
        if self._clip_timer:
            self.root.after_cancel(self._clip_timer)

        self._clip_timer = self.root.after(15000, self.clear_clipboard)
        self.notify(f"Đã sao chép {label}. Bộ nhớ tạm sẽ được xóa sau 15 giây.")

    def clear_clipboard(self):
        if self._clip_timer is not None:
            self.root.after_cancel(self._clip_timer)
            self._clip_timer = None
        if self._clip_secret is not None:
            try:
                if self.root.clipboard_get() == self._clip_secret:
                    self.root.clipboard_clear()
            except tk.TclError:
                pass
            self._clip_secret = None

    def notify(self, text="", kind="info"):
        if not hasattr(self, "note") or not self.note.winfo_exists():
            return
        if not text:
            self.note.pack_forget()
            return
        style = "Error.TLabel" if kind == "error" else "Info.TLabel"
        self.note.configure(text=text, style=style)
        self.note.pack(side="bottom", before=self.panel, fill="x", pady=(6, 0))

    def fit(self, event=None):
        if event is not None and event.widget is not self.root:
            return
        if not hasattr(self, "sidebar") or not self.sidebar.winfo_exists():
            return
        width = self.root.winfo_width()
        compact = 1 < width < 900
        if compact == self.compact:
            return
        self.compact = compact
        self.main.configure(padding=(16, 8) if compact else (30, 22))

        if compact:
            self.sidebar.configure(width=0)
            self.sidebar.pack_propagate(True)
            self.sidebar.grid(row=0, column=0, columnspan=2, sticky="ew")
            self.sep_v.grid_forget()
            self.main.grid(row=1, column=0, columnspan=2, sticky="nsew")
            self.root.columnconfigure(0, weight=0)
            self.root.columnconfigure(1, weight=1)
            self.root.rowconfigure(0, weight=0)
            self.root.rowconfigure(1, weight=1)
            self.brand.pack_forget()
            self.state.pack_forget()
            self.nav_label.pack_forget()
            self.art.pack_forget()
        else:
            self.sidebar.configure(width=235)
            self.sidebar.pack_propagate(False)
            self.sidebar.grid(row=0, column=0, columnspan=1, sticky="ns")
            self.sep_v.grid(row=0, column=0, sticky="nse")
            self.main.grid(row=0, column=1, columnspan=1, sticky="nsew")
            self.root.columnconfigure(0, weight=0)
            self.root.columnconfigure(1, weight=1)
            self.root.rowconfigure(0, weight=1)
            self.root.rowconfigure(1, weight=0)
            self.brand.pack(side="top", before=self.nav_wrap, anchor="w", padx=18, pady=(24, 22))
            self.nav_label.pack(side="top", before=self.nav, anchor="w", padx=14, pady=(0, 6))
            self.state.pack(side="bottom", fill="x", padx=16, pady=18)
            self.art.pack(side="top", fill="both", expand=True, padx=6)

        for item in self.nav.winfo_children():
            item.pack_forget()
            if compact:
                item.pack(side="left", padx=4, pady=6)
            else:
                item.pack(side="top", fill="x", pady=3)

    def page(self, title, active, subtitle="", centered=False):
        for child in self.root.winfo_children():
            child.destroy()
        self.root.unbind("<Control-f>")
        self.root.unbind("<Escape>")

        # Sidebar
        self.sidebar = tk.Frame(self.root, background=ui.NAV, width=235)
        self.sep_v = tk.Frame(self.root, background=ui.LINE_SOFT, width=1)

        self.brand = tk.Frame(self.sidebar, background=ui.NAV)
        ui.lock_mark(self.brand, size=38, bg=ui.NAV).pack(side="left", padx=(0, 10))
        brand_text = tk.Frame(self.brand, background=ui.NAV)
        brand_text.pack(side="left")
        tk.Label(
            brand_text, text="Kho cá nhân", background=ui.NAV, foreground=ui.TEXT,
            font=(ui.FONT, 13, "bold")
        ).pack(anchor="w")
        tk.Label(
            brand_text, text="AES-256 · Argon2id", background=ui.NAV, foreground=ui.SUBTLE,
            font=(ui.FONT, 8)
        ).pack(anchor="w")

        self.nav_wrap = tk.Frame(self.sidebar, background=ui.NAV)
        self.nav_wrap.pack(fill="x", padx=10, pady=4)
        self.nav_label = tk.Label(
            self.nav_wrap,
            text="QUẢN LÝ KHO" if self.session else "TRUY CẬP",
            background=ui.NAV,
            foreground=ui.SUBTLE,
            font=(ui.FONT, 8, "bold"),
        )
        self.nav = tk.Frame(self.nav_wrap, background=ui.NAV)
        self.nav.pack(fill="x")

        if self.session:
            links = [
                ("list", "Danh sách tài khoản", self.dashboard),
                ("backup", "Sao lưu", self.backup),
                ("lock", "Khóa kho", self.lock),
            ]
        else:
            links = [
                ("open", "Mở khóa kho", self.access),
                ("new", "Tạo kho mới", lambda: self.access("new")),
                ("restore", "Khôi phục bản sao", lambda: self.access("restore")),
            ]

        for key, label, action in links:
            is_active = key == active
            row = tk.Frame(self.nav, background=ui.NAV)
            if is_active:
                tk.Frame(row, width=3, background=ui.MINT_HOVER).pack(side="left", fill="y", pady=4)
            style = "Current.Nav.TButton" if is_active else "Nav.TButton"
            self.button(row, label, action, style=style).pack(side="left", fill="x", expand=True)

        # Trạng thái ở đáy Sidebar
        self.state = tk.Frame(self.sidebar, background=ui.NAV)
        tk.Frame(self.state, height=1, background=ui.LINE_SOFT).pack(fill="x", pady=(0, 14))
        status_row = tk.Frame(self.state, background=ui.NAV)
        status_row.pack(fill="x")
        ui.status_dot(status_row, bool(self.session), bg=ui.NAV).pack(side="left", padx=(0, 8))
        tk.Label(
            status_row,
            text="Kho đang mở" if self.session else "Kho đang khóa",
            bg=ui.NAV,
            fg=ui.MINT_HOVER if self.session else ui.MUTED,
            font=(ui.FONT, 9, "bold"),
        ).pack(side="left")
        tk.Label(
            self.state,
            text=self.path.name if self.session else "Lưu trữ cục bộ trên thiết bị",
            wraplength=195,
            justify="left",
            bg=ui.NAV,
            fg=ui.SUBTLE,
            font=(ui.FONT, 8),
        ).pack(anchor="w", pady=(4, 0))

        # Vùng nội dung chính
        self.main = ttk.Frame(self.root, style="Base.TFrame", padding=(30, 22))
        self.art = VaultArt(self.sidebar, opened=self.session is not None)
        self.compact = None
        self.fit()

        # Header của trang
        heading = ttk.Frame(self.main, style="Base.TFrame")
        heading.pack(fill="x")
        title_box = ttk.Frame(heading, style="Base.TFrame")
        title_box.pack(side="left", fill="x", expand=True)
        ttk.Label(title_box, text=title, style="Title.TLabel").pack(anchor="w")
        if subtitle:
            ttk.Label(title_box, text=subtitle, style="Sub.TLabel", wraplength=600).pack(anchor="w", pady=(2, 0))
        self.heading = heading

        # Banner thông báo (ẩn mặc định)
        self.note = ttk.Label(self.main, text="", style="Info.TLabel", wraplength=600)

        # Thẻ nội dung (Card)
        if centered:
            stage = ttk.Frame(self.main, style="Base.TFrame")
            stage.pack(fill="both", expand=True, pady=(18, 0))
            self.panel = stage
            stage.columnconfigure(0, weight=1)
            stage.columnconfigure(1, weight=0, minsize=520)
            stage.columnconfigure(2, weight=1)
            edge = tk.Frame(stage, bg=ui.LINE, padx=1, pady=1)
            edge.grid(row=0, column=1, sticky="ew", pady=(10, 0))
            self.body = ttk.Frame(edge, padding=(26, 24))
            self.body.pack(fill="both", expand=True)
        else:
            edge = tk.Frame(self.main, bg=ui.LINE, padx=1, pady=1)
            edge.pack(fill="both", expand=True, pady=(16, 0))
            self.panel = edge
            self.body = ttk.Frame(edge, padding=(22, 12))
            self.body.pack(fill="both", expand=True)

    def run(self, command):
        if self.expire():
            return
        try:
            command()
        except VaultError as exc:
            self.notify(str(exc), kind="error")
        except FileExistsError:
            self.notify("Tên tệp đã được sử dụng. Hãy chọn tên mới.", kind="error")
        except (OSError, sqlite3.Error):
            self.notify("Không thể đọc hoặc ghi tệp. Hãy kiểm tra vị trí và quyền truy cập.", kind="error")

    def button(self, parent, text, command, primary=False, style=None):
        return ttk.Button(
            parent,
            text=text,
            cursor="hand2",
            command=lambda: self.run(command),
            style=style or ("Primary.TButton" if primary else "TButton"),
        )

    @staticmethod
    def entry(parent, label, secret=False, value=""):
        ttk.Label(parent, text=label.upper(), style="Field.TLabel").pack(anchor="w", pady=(0, 5))
        field = ttk.Entry(parent, show="•" if secret else "", exportselection=False)
        field.pack(fill="x", pady=(0, 8))
        field.insert(0, value)
        return field

    def access(self, mode="open", note="", source=None):
        titles = {
            "open": ("Mở khóa kho", "Nhập mật khẩu chính để giải mã danh sách tài khoản trên thiết bị."),
            "new": ("Tạo kho cá nhân mới", "Khởi tạo tệp kho mã hóa cục bộ với mật khẩu chính tối thiểu 12 ký tự."),
            "restore": ("Khôi phục từ bản sao", "Giải mã bản sao (.ksao) và lưu thành một tệp kho mới."),
        }
        title, subtitle = titles[mode]
        self.page(title, mode, subtitle, centered=True)

        form = ttk.Frame(self.body)
        form.pack(fill="x")

        # Khung chọn tệp kho
        ttk.Label(
            form,
            text="BẢN SAO MÃ HÓA" if mode == "restore" else "VỊ TRÍ TỆP KHO",
            style="Field.TLabel",
        ).pack(anchor="w", pady=(0, 6))

        file_box = tk.Frame(form, bg=ui.LINE, padx=1, pady=1)
        file_box.pack(fill="x", pady=(0, 18))
        file_inner = ttk.Frame(file_box, style="Inset.TFrame", padding=(12, 8))
        file_inner.pack(fill="x")

        target = source if mode == "restore" else self.path
        ttk.Label(
            file_inner,
            text=str(target or "Chưa chọn tệp bản sao"),
            style="Inset.TLabel",
            wraplength=330,
        ).pack(side="left", fill="x", expand=True, padx=(0, 10))

        def choose():
            if mode == "new":
                selected = self.choose_new("Chọn vị trí tạo kho", ".kho")
            else:
                ext = "*.ksao" if mode == "restore" else "*.kho"
                selected = filedialog.askopenfilename(
                    parent=self.root, filetypes=[("Tệp kho", ext), ("Tất cả", "*")]
                )
            if selected:
                if mode != "restore":
                    self.path = Path(selected)
                self.access(mode, source=selected)

        self.button(file_inner, "Chọn tệp…", choose).pack(side="right")

        master = self.entry(form, "Mật khẩu chính", secret=True)
        confirm = self.entry(form, "Nhập lại mật khẩu chính", secret=True) if mode == "new" else None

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
        actions.pack(fill="x", pady=(6, 0))
        btn_text = {"new": "Tạo kho", "open": "Mở khóa", "restore": "Khôi phục"}[mode]
        self.button(actions, btn_text, submit, primary=True).pack(side="left", padx=(0, 10))
        if mode != "open":
            self.button(actions, "Quay lại", self.access, style="Ghost.TButton").pack(side="left")

        for field in (master, confirm):
            if field is not None:
                field.bind("<Return>", lambda _: self.run(submit))
        master.focus_set()
        self.notify(note, kind="info")

    def choose_new(self, title, suffix):
        return filedialog.asksaveasfilename(
            parent=self.root,
            title=title,
            defaultextension=suffix,
            filetypes=[("Tệp mới", "*" + suffix)],
        )

    def dashboard(self, note=""):
        self.page("Danh sách tài khoản", "list", "Nhấn đúp vào tài khoản để xem chi tiết hoặc chỉnh sửa.")
        self.button(self.heading, "Thêm tài khoản", self.editor, primary=True).pack(side="right", pady=(4, 0))

        # Thanh tìm kiếm + đếm số lượng
        toolbar = ttk.Frame(self.body)
        toolbar.pack(fill="x", pady=(0, 14))

        search_wrap = ttk.Frame(toolbar)
        search_wrap.pack(side="left", fill="x", expand=True, padx=(0, 12))
        ttk.Label(search_wrap, text="TÌM KIẾM (CTRL+F)", style="Field.TLabel").pack(anchor="w", pady=(0, 4))

        search_row = ttk.Frame(search_wrap)
        search_row.pack(fill="x")
        search = ttk.Entry(search_row, exportselection=False)
        search.pack(side="left", fill="x", expand=True)
        def clear_filter():
            query.set("")
            search.focus_set()

        clear_btn = self.button(search_row, "Xóa bộ lọc", clear_filter, style="Ghost.TButton")

        count = ttk.Label(toolbar, text="0 tài khoản", style="Badge.TLabel")
        count.pack(side="right", anchor="s", pady=(0, 3))

        self.root.bind("<Control-f>", lambda _: search.focus_set())

        # Thanh hành động phía dưới
        actions = ttk.Frame(self.body)
        actions.pack(side="bottom", fill="x", pady=(14, 0))

        # Bảng danh sách tài khoản
        table_border = tk.Frame(self.body, bg=ui.LINE_SOFT, padx=1, pady=1)
        table_border.pack(fill="both", expand=True)
        pane = ttk.Frame(table_border)
        pane.pack(fill="both", expand=True)

        table = ttk.Treeview(pane, columns=("service", "username"), show="headings", selectmode="browse")
        table.heading("service", text="DỊCH VỤ", anchor="w")
        table.heading("username", text="TÊN ĐĂNG NHẬP", anchor="w")
        table.column("service", width=260, minwidth=140)
        table.column("username", width=320, minwidth=140)

        scroll = ttk.Scrollbar(pane, command=table.yview)
        table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        table.pack(fill="both", expand=True)
        table.tag_configure("alternate", background=ui.CARD_ALT)

        empty = ttk.Label(pane, text="", style="Hint.TLabel", justify="center")

        def refresh(*_):
            if self.expire() or not self.session:
                return
            if query.get():
                clear_btn.pack(side="left", padx=(6, 0))
            else:
                clear_btn.pack_forget()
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
        self.notify(note)

    def backup(self):
        session = self.session
        destination = self.choose_new("Lưu bản sao mã hóa vào tệp mới", ".ksao")
        if destination and not self.expire() and self.session is session:
            session.backup(destination)
            self.notify("Đã lưu bản sao mã hóa.")

    def editor(self, account=None):
        self.page("Sửa tài khoản" if account else "Thêm tài khoản", "editor")
        self.root.bind("<Escape>", lambda _: self.run(self.dashboard))
        service = self.entry(self.body, "Dịch vụ", value=account.service if account else "")
        username = self.entry(self.body, "Tên đăng nhập", value=account.username if account else "")
        password = self.entry(self.body, "Mật khẩu tài khoản", True, account.password if account else "")
        visible = tk.BooleanVar()
        secret_actions = ttk.Frame(self.body)
        secret_actions.pack(fill="x")
        ttk.Checkbutton(secret_actions, text="Hiện mật khẩu", variable=visible,
                        command=lambda: password.configure(show="" if visible.get() else "•")).pack(side="left")
        self.button(secret_actions, "Sao chép", lambda: self.copy_secret(password.get()),
                    style="Ghost.TButton").pack(side="right")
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
        self.button(self.heading, "Lưu tài khoản", save, True).pack(side="right")
        self.button(self.heading, "Hủy", self.dashboard).pack(side="right", padx=(0, 8))
        service.focus_set()


if __name__ == "__main__":
    root = tk.Tk()
    Application(root)
    root.mainloop()
