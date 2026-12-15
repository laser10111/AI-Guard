"""Windows interface for the in-process Edge client. Synthetic accounts only."""
import asyncio
import re
from functools import wraps
import secrets
import sqlite3
import tempfile
import tkinter as tk
from datetime import datetime
from pathlib import Path

import httpx

from cloud.detection import RULES
from cloud.main import create_collector
from edge.export import flush
from edge.proxy import DemoGateway, ProxyQueue
from telemetry import SOURCES
from edge.main import SESSION_COOKIE, create_app
from edge.recovery import Recovery
from edge.store import QueueFull

ORIGIN = "https://127.0.0.1:8443"
ART = Path(__file__).with_name("edge_ui")
LIGHT = dict(paper="#fffefa", side="#f3f2ec", ink="#20211e", muted="#656660",
             line="#d9d9cf", input="#ffffff", border="#aaaaa1", hover="#eae9e2",
             accent="#e24f1b", good="#087057", bad="#b12b24", dots="#dadad1")
DARK = dict(paper="#1c1d1d", side="#151616", ink="#f2f1e9", muted="#b2b4af",
            line="#373939", input="#242626", border="#595d5b", hover="#323533",
            accent="#ff7945", good="#68d9b2", bad="#ff9681", dots="#333635")
ROLES = {"student": "Użytkownik", "admin": "Administrator"}


ALERT_TEXT = {
    "repeated": ("Jedno konto", "błędów dla jednego konta"),
    "spread": ("Wiele kont", "różnych kont z błędem"),
    "night": ("Nocna seria", "błędy między 00 a 06 UTC"),
    "volume": ("Duży ruch", "prób, w tym także blokady"),
}


def field_match(pattern, html):
    match = re.search(pattern, html)
    if not match:
        raise ValueError("Invalid Edge response")
    return match.group(1)


def csrf(page):
    page.raise_for_status()
    return field_match(r'name="csrf" value="([^"]+)"', page.text)


def guarded(action):
    @wraps(action)
    def attempt(self):
        try:
            return action(self)
        except (ValueError, sqlite3.Error, QueueFull, httpx.HTTPError, TimeoutError, OSError):
            self.monitoring = False
            self.client.cookies.clear()
            self.secret.set("")
            self.backup.set("")
            self.new_password.set("")
            self.confirm.set("")
            self.remembered.clear()
            self.profile = self.logout_token = None
            self.journal()
            self.notice = ("Nie potwierdzono operacji. Spróbuj ponownie.", "bad")
            self.view()
    return attempt


class Demo:
    def __init__(self, root, database, runner):
        self.root, self.run = root, runner.run
        app = create_app(database)
        self.store = app.state.store
        self.recovery = Recovery(self.store)
        self.tokens = {source: secrets.token_hex(32) for source in SOURCES}
        self.proxy = ProxyQueue(database.with_name("proxy.sqlite3"))
        self.cloud = create_collector(database.with_name("cloud.sqlite3"), self.tokens)
        self.monitoring = False
        self.show_alerts = False
        self.delivery_error = False
        self.expiry_timer = None
        self.recovering = False
        self.backup = tk.StringVar(root)
        self.new_password = tk.StringVar(root)
        self.confirm = tk.StringVar(root)
        self.visible_code = tk.StringVar(root)
        self.hide_timer = None
        self.accounts = {name: secrets.token_urlsafe(18) for name in ROLES}
        for name, password in self.accounts.items():
            app.state.store.create_user(name, password, "user" if name == "student" else "admin")
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=DemoGateway(app, self.proxy)), base_url=ORIGIN,
            event_hooks={"response": [self.forward]},
            headers={"Origin": ORIGIN}, trust_env=False, follow_redirects=False)
        self.dark = False
        self.history = []
        self.profile = None
        self.logout_token = None
        self.notice = ("", "muted")
        self.username = tk.StringVar(root, "student")
        self.secret = tk.StringVar(root, self.accounts["student"])
        self.remember = tk.BooleanVar(root, False)
        self.remembered = {}
        self.username.trace_add("write", self.login_name_changed)
        self.images = {key: tk.PhotoImage(master=root, file=str(ART / (key + ".png")))
                       for key in ("print", "print-large", "mark")}
        self.images["small"] = self.images["mark"].subsample(2)
        root.title("AI Guard — Edge")
        root.iconphoto(True, self.images["mark"])
        root.resizable(True, True)
        root.minsize(810, 520)
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        w, h = min(1120, sw - 60), min(714, sh - 100)
        root.geometry(f"{w}x{h}+{max(0,(sw-w)//2)}+{max(0,(sh-h)//2-20)}")
        root.bind("<Control-t>", lambda _: self.toggle())
        self.scale = self.density(w, h)
        self.pending = None
        self.render()
        root.bind("<Configure>", self.resize)

    async def forward(self, _response=None):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.cloud),
                                     trust_env=False) as client:
            details = {}
            await flush(client, self.store, self.proxy, self.tokens, diagnostics=details)
        self.delivery_error = self.proxy.dropped > 0 or any(
            x.get("error") or x.get("quarantined") or x.get("pending") for x in details.values())

    @staticmethod
    def density(width, height):
        return min(2, max(.8, round(min(width / 1010, height / 635), 1)))

    def px(self, n):
        return round(n * self.scale)

    def resize(self, event):
        if event.widget != self.root:
            return
        if self.pending:
            self.root.after_cancel(self.pending)
        self.pending = self.root.after(70, self.fit)

    def fit(self):
        self.pending = None
        scale = self.density(self.root.winfo_width(), self.root.winfo_height())
        if self.scale != scale:
            self.scale = scale
            self.render()

    def toggle(self):
        self.dark = not self.dark
        self.render()

    def label(self, parent, text, size=15, color="ink", bold=False, mono=False):
        face = "Cascadia Mono" if mono else "Segoe UI Semibold" if bold else "Segoe UI"
        return tk.Label(parent, text=text, bg=parent["bg"], fg=self.c[color], bd=0,
                        font=(face, -self.px(size)), padx=0, pady=0, anchor="w")

    def button(self, parent, title, action, primary=False, size=15):
        bg = "#ff733d" if primary else parent["bg"]
        fg = "#171814" if primary else self.c["ink"]
        hover = "#ff895a" if primary else self.c["hover"]
        btn = tk.Button(parent, text=title, command=action, cursor="hand2", relief="flat",
                        font=("Segoe UI Semibold", -self.px(size)), borderwidth=0,
                        bg=bg, fg=fg, activebackground=hover, activeforeground=fg,
                        padx=self.px(10), pady=self.px(9), highlightthickness=0)
        btn.bind("<Enter>", lambda _: btn.configure(bg=hover))
        btn.bind("<Leave>", lambda _: btn.configure(bg=bg))
        btn.bind("<Return>", lambda _: btn.invoke())
        return btn

    def render(self):
        c = self.c = DARK if self.dark else LIGHT
        root = self.root
        focused = root.focus_get()
        field = None
        if isinstance(focused, tk.Entry):
            field = focused.cget("textvariable")
            cursor = focused.index("insert")
        for child in root.winfo_children():
            child.destroy()
        root.configure(bg=c["line"])
        root.grid_columnconfigure((0, 1), weight=1, uniform="columns")
        root.grid_rowconfigure(1, weight=1)
        header = tk.Frame(root, bg=c["paper"], padx=self.px(32), pady=self.px(15))
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 1))
        logo = self.images["small" if self.scale < 1.6 else "mark"]
        tk.Label(header, image=logo, bg=c["paper"], bd=0).pack(side="left")
        self.label(header, "AI Guard", 21, bold=True).pack(side="left", padx=self.px(11))
        self.label(header, "Edge", 16, "muted").pack(side="left")
        self.theme_button = self.button(header, "☀   Jasny" if self.dark else "☾   Ciemny",
                                        self.toggle, size=14)
        self.theme_button.pack(side="right")
        self.left = tk.Frame(root, bg=c["paper"])
        self.left.grid(row=1, column=0, sticky="nsew", padx=(0, 1))
        self.side = tk.Frame(root, bg=c["side"])
        self.side.grid(row=1, column=1, sticky="nsew")
        self.left.grid_columnconfigure(0, weight=1)
        self.left.grid_rowconfigure(0, weight=1)
        self.panel = tk.Frame(self.left, bg=c["paper"])
        self.panel.grid(row=0, column=0, sticky="ew")
        self.left.bind("<Configure>", self.margins)
        self.side.bind("<Configure>", self.margins)
        self.ledger = tk.Frame(self.side, bg=c["side"])
        self.ledger.pack(fill="both", expand=True, pady=self.px(45))
        self.view()
        self.journal()
        if field and field in self.entries:
            entry = self.entries[field]
            entry.focus_set()
            entry.icursor(cursor)
        elif not self.profile:
            self.submit.focus_set()

    def margins(self, event):
        pad = max(self.px(28), (event.width-self.px(380))//2)
        if event.widget == self.left:
            self.panel.grid_configure(padx=pad)
        else:
            self.ledger.pack_configure(padx=max(self.px(28), pad-self.px(18)))

    def view(self):
        for child in self.panel.winfo_children():
            child.destroy()
        self.entries = {}
        if self.visible_code.get():
            self.backup_view()
        elif self.recovering:
            self.reset_view()
        elif self.profile:
            self.session()
        else:
            self.form()
        self.message = self.label(self.panel, self.notice[0], 14, self.notice[1], True)
        self.message.pack(fill="x", pady=(self.px(12), 0))

    def status(self, text="", color="muted"):
        self.notice = (text, color)
        self.message.config(text=text, fg=self.c[color])

    def form(self):
        p = self.panel
        self.label(p, "Logowanie", 29, bold=True).pack(anchor="w", pady=(0, self.px(19)))
        tabs = tk.Frame(p, bg=p["bg"])
        tabs.pack(fill="x", pady=(0, self.px(6)))
        tabs.grid_columnconfigure((0, 1), weight=1, uniform="tabs")
        self.tabs = {}
        for col, (name, title) in enumerate(ROLES.items()):
            btn = self.button(tabs, title, lambda n=name: self.fill(n))
            btn.grid(row=0, column=col, sticky="ew")
            line = tk.Frame(tabs, height=self.px(3))
            line.grid(row=1, column=col, sticky="ew")
            self.tabs[name] = btn, line
        self.user, self.admin = (pair[0] for pair in self.tabs.values())
        self.name = self.field("Login", self.username)
        self.password = self.field("Hasło", self.secret, "•", forgot=True)
        self.remember_box = tk.Checkbutton(
            p, text="Zapamiętaj hasło", variable=self.remember, command=self.update_choice,
            bg=p["bg"], activebackground=p["bg"], fg=self.c["ink"], activeforeground=self.c["ink"],
            selectcolor=self.c["input"], font=("Segoe UI", -self.px(14)),
            cursor="hand2", relief="flat", borderwidth=0, highlightthickness=0, padx=0, pady=0)
        self.remember_box.pack(anchor="w", pady=(self.px(13), 0))
        self.submit = self.button(p, "Zaloguj się", self.login, True, 14)
        self.submit.pack(fill="x", ipady=self.px(1), pady=(self.px(16), 0))
        self.highlight()

    def field(self, title, var, mask="", forgot=False):
        line = tk.Frame(self.panel, bg=self.c["paper"])
        line.pack(fill="x", pady=(self.px(9 if self.recovering else 17), self.px(5)))
        self.label(line, title, 14, bold=True).pack(side="left")
        if forgot:
            self.forgot = self.button(line, "Zapomniałem hasła", self.open_reset, size=13)
            self.forgot.config(padx=0, pady=0, fg=self.c["muted"])
            self.forgot.pack(side="right")
        border = tk.Frame(self.panel, bg=self.c["border"])
        border.pack(fill="x")
        box = tk.Frame(border, bg=self.c["input"], padx=self.px(13), pady=self.px(8 if self.recovering else 10))
        box.pack(fill="x", padx=1, pady=1)
        entry = tk.Entry(box, textvariable=var, show=mask, font=("Segoe UI", -self.px(16)),
                         bg=box["bg"], fg=self.c["ink"], insertbackground=self.c["ink"],
                         relief="flat", bd=0, exportselection=False, highlightthickness=0)
        entry.pack(fill="x")
        self.entries[str(var)] = entry
        entry.bind("<Return>", lambda _: self.submit.invoke())
        entry.bind("<FocusIn>", lambda _: border.config(bg=self.c["accent"]))
        entry.bind("<FocusOut>", lambda _: border.config(bg=self.c["border"]))
        if not self.recovering:
            entry.bind("<KeyRelease>", lambda _: self.highlight())
        return entry

    def highlight(self):
        for name, (btn, line) in self.tabs.items():
            on = name == self.username.get().strip().lower()
            line.config(bg=self.c["accent" if on else "line"])
            btn.config(fg=self.c["ink" if on else "muted"])

    def login_name_changed(self, *_):
        # Only a successfully authenticated password may be recalled on logout.
        name = self.username.get().lower()
        self.remember.set(name in self.remembered)
        self.secret.set("" if self.recovering else self.remembered.get(name, ""))

    def update_choice(self):
        if not self.remember.get():
            self.remembered.pop(self.username.get().lower(), None)

    def fill(self, name):
        self.username.set(name)
        if name in self.accounts:
            self.secret.set(self.accounts[name])
        self.highlight()
        self.status()
        self.submit.focus_set()

    def open_reset(self):
        self.recovering = True
        self.secret.set("")
        self.notice = ("", "muted")
        self.view()
        self.code_entry.focus_set()

    def reset_view(self):
        p = self.panel
        self.label(p, "Odzyskiwanie dostępu", 26, bold=True).pack(anchor="w")
        self.name = self.field("Login", self.username)
        self.code_entry = self.field("Kod zapasowy", self.backup, "•")
        self.password = self.field("Nowe hasło (12–128 znaków)", self.new_password, "•")
        self.repeat = self.field("Powtórz hasło", self.confirm, "•")
        self.submit = self.button(p, "Zmień hasło", self.change_password, True, 14)
        self.submit.pack(fill="x", pady=(self.px(17), 0))
        self.cancel = self.button(p, "Wróć do logowania", self.close_reset, size=14)
        self.cancel.pack(fill="x")

    def close_reset(self, changed=False):
        self.recovering = False
        for field in (self.backup, self.new_password, self.confirm):
            field.set("")
        name = self.username.get().strip().lower()
        if changed:
            self.accounts.pop(name, None)
            self.remembered.pop(name, None)
        self.username.set(name)
        self.notice = ("Hasło zmienione. Zaloguj się ponownie." if changed else "", "good")
        self.view()
        self.password.focus_set()

    @guarded
    def change_password(self):
        if not self.backup.get().strip() or not self.username.get().strip():
            self.status("Wpisz login i kod zapasowy.", "bad")
            return
        if self.new_password.get() != self.confirm.get():
            self.status("Hasła nie są identyczne.", "bad")
            return
        result = self.recovery.reset(self.username.get().strip(), self.backup.get(),
                                     self.new_password.get())
        self.run(self.forward())
        self.record("Zmiana hasła", result)
        if result == 200:
            self.close_reset(changed=True)
            return
        if result != 400:
            self.backup.set("")
        error = {400: "Hasło musi mieć od 12 do 128 znaków.",
                 401: "Nieprawidłowy login lub kod zapasowy.",
                 429: "Limit prób. Odczekaj 5 minut."}
        self.status(error[result], "bad")

    @guarded
    def generate_backup(self):
        token = self.client.cookies.get(SESSION_COOKIE)
        code = self.recovery.issue(token)
        self.run(self.forward())
        if code is None:
            self.status("Zaloguj się ponownie, aby uzyskać kod.", "bad")
            return
        self.record("Wydanie kodu", 200)
        self.visible_code.set(code)
        self.notice = ("", "muted")
        self.view()
        self.hide_timer = self.root.after(60000, self.hide_backup)

    def backup_view(self):
        p = self.panel
        self.label(p, "Kod zapasowy", 28, bold=True).pack(anchor="w")
        self.label(p, "Zapisz kod przed wylogowaniem.", 15, "muted").pack(
            anchor="w", pady=(self.px(8), self.px(20)))
        box = tk.Frame(p, bg=self.c["hover"], pady=self.px(16))
        box.pack(fill="x")
        value = tk.Entry(box, textvariable=self.visible_code, state="readonly",
                         readonlybackground=box["bg"], fg=self.c["ink"], justify="center",
                         font=("Cascadia Mono", -self.px(22)), relief="flat",
                         bd=0, exportselection=False, highlightthickness=0)
        value.pack(fill="x")
        self.entries[str(self.visible_code)] = value
        self.label(p, "Kod zniknie z ekranu po minucie.", 14, "muted").pack(
            anchor="w", pady=(self.px(16), self.px(5)))
        self.label(p, "Działa raz, do zamknięcia aplikacji.", 14, "muted").pack(anchor="w")
        self.done = self.button(p, "Ukryj kod i wróć", self.hide_backup, True, 14)
        self.done.pack(fill="x", pady=(self.px(24), 0))

    def hide_backup(self):
        if self.hide_timer:
            self.root.after_cancel(self.hide_timer)
            self.hide_timer = None
        self.visible_code.set("")
        self.view()

    def session(self):
        p = self.panel
        name, role = self.profile
        self.label(p, "Aktywna sesja", 34, bold=True).pack(anchor="w", pady=(0, self.px(22)))
        for key, value in (("Login", name), ("Rola", role)):
            row = tk.Frame(p, bg=p["bg"])
            row.pack(fill="x", pady=self.px(13))
            self.label(row, key, 15, "muted").pack(side="left")
            self.label(row, value, 16, bold=True).pack(side="right")
            tk.Frame(p, bg=self.c["line"], height=1).pack(fill="x")
        self.check = self.button(p, "Sprawdź dostęp do /admin", self.access, True, 16)
        self.check.pack(fill="x", ipady=self.px(3), pady=(self.px(36), self.px(10)))
        if role == "Administrator":
            self.monitor = self.button(p, "Dziennik lokalny" if self.monitoring else
                                       "Monitoring Cloud", self.switch_journal)
            self.monitor.pack(fill="x")
        self.issue = self.button(p, "Wygeneruj kod zapasowy", self.generate_backup)
        self.issue.pack(fill="x")
        self.exit = self.button(p, "Wyloguj się", self.logout)
        self.exit.pack(fill="x")

    @guarded
    def switch_journal(self):
        if self.monitoring:
            self.monitoring = False
        else:
            result = self.run(self.client.get("/admin"))
            if result.status_code != 200:
                self.status("Wymagana aktywna sesja administratora.", "bad")
                return
            self.monitoring = True
            self.show_alerts = False
        self.view()
        self.journal()

    def switch_alerts(self):
        if self.monitoring:
            self.show_alerts = not self.show_alerts
            self.journal()

    def alert_rows(self, parent, alerts):
        self.label(parent, "Ostatnie alerty   /   okno 5 min", 14, bold=True).pack(
            anchor="w", pady=(self.px(18), self.px(6)))
        if not alerts:
            self.label(parent, "Brak alertów w tej sesji pokazu.", 14, "muted").pack(anchor="w")
        for rule, clock in alerts:
            title, reason = ALERT_TEXT[rule]
            threshold, priority = RULES[rule]
            row = tk.Frame(parent, bg=self.c["hover"])
            row.pack(fill="x", pady=self.px(3))
            color = {1: "muted", 2: "accent", 3: "bad"}[priority]
            tk.Frame(row, bg=self.c[color], width=self.px(3)).pack(side="left", fill="y")
            body = tk.Frame(row, bg=row["bg"])
            body.pack(fill="x", padx=self.px(10), pady=self.px(5))
            self.label(body, clock, 12, "muted", mono=True).pack(side="right")
            self.label(body, title, 14, bold=True).pack(anchor="w")
            self.label(body, f"{threshold} {reason}", 12, "muted").pack(anchor="w")

    def cloud_journal(self, p):
        try:
            user = self.store.session_user(self.client.cookies.get(SESSION_COOKIE))
            if not user or user["role"] != "admin":
                self.monitoring = False
                self.label(p, "Wymagana sesja administratora.", 15, "bad").pack(anchor="w")
                return
            totals, rows = self.cloud.state.ledger.summary()
            alerts = [(rule, datetime.fromisoformat(stamp).strftime("%H:%M UTC"))
                      for rule, stamp in self.cloud.state.ledger.recent_alerts()]
            if any(rule not in ALERT_TEXT for rule, _ in alerts):
                raise ValueError("Invalid rule")
        except (sqlite3.Error, ValueError, TypeError):
            self.monitoring = False
            self.label(p, "Odczyt niedostępny.", 15, "bad").pack(anchor="w")
            return
        self.expiry_timer = self.root.after(2000, self.journal)
        head = tk.Frame(p, bg=p["bg"])
        head.pack(fill="x", pady=(0, self.px(18)))
        self.label(head, "Monitoring Cloud", 21, bold=True).pack(side="left")
        title = "Logowania" if self.show_alerts else ("●  Alerty" if alerts else "Alerty")
        self.alert_button = self.button(head, title, self.switch_alerts,
                                        primary=bool(alerts) and not self.show_alerts, size=13)
        self.alert_button.pack(side="right")
        stats = tk.Frame(p, bg=p["bg"])
        stats.pack(fill="x")
        for i, (name, key, color) in enumerate((
                ("Udane", "login_success", "good"), ("Nieudane", "login_failure", "bad"),
                ("Żądania HTTP", "http_request", "ink"))):
            stats.grid_columnconfigure(i, weight=1, uniform="stats")
            cell = tk.Frame(stats, bg=self.c["hover"], padx=self.px(10), pady=self.px(9))
            cell.grid(row=0, column=i, sticky="ew", padx=(0, self.px(4)))
            self.label(cell, name, 12, "muted").pack(anchor="w")
            self.label(cell, str(totals.get(key, 0)), 23, color, bold=True).pack(anchor="w")
        if self.delivery_error:
            self.label(p, "Niepełne dane z Edge", 14, "bad").pack(anchor="w")
        if self.show_alerts:
            self.alert_rows(p, alerts)
            return
        blocked = totals.get("login_throttled", 0)
        self.label(p, f"Ostatnie logowania   •   Blokady Edge: {blocked}", 14, bold=True).pack(
            anchor="w", pady=(self.px(22), self.px(8)))
        for stamp, kind, status in rows:
            tk.Frame(p, height=1, bg=self.c["line"]).pack(fill="x")
            row = tk.Frame(p, bg=p["bg"])
            row.pack(fill="x", pady=self.px(8))
            clock = datetime.fromisoformat(stamp).astimezone().strftime("%H:%M:%S")
            self.label(row, clock, 13, "muted", mono=True).pack(side="left")
            ok = kind == "login_success"
            self.label(row, "Udane" if ok else "Nieudane", 14, "good" if ok else "bad",
                       bold=True).pack(side="left", padx=self.px(24))
            self.label(row, f"HTTP {status}" if status else "Brak HTTP", 13,
                       "muted", mono=True).pack(side="right")

    def record(self, action, code):
        self.history.insert(0, (datetime.now().strftime("%H:%M:%S"), action, code))
        del self.history[8:]
        self.journal()

    def journal(self):
        c, p = self.c, self.ledger
        for child in p.winfo_children():
            child.destroy()
        if self.expiry_timer:
            self.root.after_cancel(self.expiry_timer)
            self.expiry_timer = None
        if self.monitoring:
            self.cloud_journal(p)
            return
        head = tk.Frame(p, bg=p["bg"])
        head.pack(fill="x", pady=(0, self.px(17)))
        self.label(head, "Dziennik zdarzeń", 21, bold=True).pack(side="left")
        self.label(head, "Błąd wysyłki" if self.delivery_error else "v0.3.0", 12,
                   "bad" if self.delivery_error else "muted", mono=True).pack(side="right")
        tk.Frame(p, bg=c["border"], height=1).pack(fill="x")
        if not self.history:
            self.empty_journal(p)
            return
        for time, action, status in [("CZAS", "OPERACJA", "KOD"), *self.history]:
            title = isinstance(status, str)
            row = tk.Frame(p, bg=p["bg"])
            row.pack(fill="x", pady=self.px(12))
            self.label(row, time, 12 if title else 13, "muted", mono=True).pack(
                side="left")
            self.label(row, action, 12 if title else 15, "muted" if title else "ink",
                       mono=title).place(relx=.26, rely=.5, anchor="w")
            color = "muted" if title else "bad" if status >= 400 else "good"
            self.label(row, str(status), 12 if title else 16, color, mono=True).pack(side="right")
            tk.Frame(p, bg=c["line"], height=1).pack(fill="x")

    def empty_journal(self, parent):
        canvas = tk.Canvas(parent, highlightthickness=0, bg=parent["bg"], bd=0)
        canvas.pack(fill="both", expand=True)
        art = self.images["print-large" if self.scale >= 1.4 else "print"]

        def draw(event):
            canvas.delete("all")
            cx, cy = event.width//2, (event.height-self.px(45))//2
            step = self.px(19)
            for x in range(cx % step, event.width, step):
                for y in range(cy % step, event.height-self.px(76), step):
                    canvas.create_rectangle(x, y, x+1, y+1, outline="", fill=self.c["dots"])
            a, b = art.width()//2+self.px(9), self.px(14)
            for i in (-1, 1):
                for j in (-1, 1):
                    x, y = cx+i*a, cy+j*a
                    canvas.create_line(x-i*b, y, x, y, x, y-j*b, fill=self.c["border"], width=2)
            canvas.create_image(cx, cy, image=art)
            canvas.create_text(cx, event.height-self.px(33), text="Brak zdarzeń",
                               fill=self.c["muted"], font=("Segoe UI", -self.px(15)))
        canvas.bind("<Configure>", draw)

    @guarded
    def login(self):
        page = self.run(self.client.get("/login"))
        password = self.secret.get()
        result = self.run(self.client.post("/login", data={
            "username": self.username.get(), "password": password, "csrf": csrf(page)}))
        self.secret.set("")
        code = result.status_code
        self.record("Logowanie", code)
        if code != 303:
            error = {401: "Nieprawidłowy login lub hasło.", 400: "Sprawdź dane formularza.",
                     429: "Limit prób. Odczekaj 5 minut."}.get(code, "Odmowa logowania.")
            self.status(error, "bad")
            return
        home = self.run(self.client.get("/"))
        if home.status_code != 200:
            raise ValueError("Session unavailable")
        self.logout_token = csrf(home)
        self.record("Odczyt sesji", home.status_code)
        name = field_match(r"Zalogowano: ([^<]+)", home.text)
        role = field_match(r"Rola: (admin|user)<", home.text)
        if self.remember.get():
            self.remembered[name] = password
        self.profile = name, "Administrator" if role == "admin" else "Użytkownik"
        self.notice = ("", "muted")
        self.view()

    def signed_out(self, notice):
        self.monitoring = False
        self.journal()
        self.logout_token = self.profile = None
        self.username.set(self.username.get().strip().lower())
        self.notice = (notice, "good")
        self.view()
        self.submit.focus_set()

    @guarded
    def access(self):
        code = self.run(self.client.get("/admin")).status_code
        self.record("Strefa administratora", code)
        if code == 401:
            self.signed_out("Sesja wygasła.")
        else:
            text = {200: "Dostęp przyznany", 403: "Brak uprawnień"}.get(code, "Błąd")
            self.status(f"{code}   •   {text}", "good" if code == 200 else "bad")

    @guarded
    def logout(self):
        self.monitoring = False
        result = self.run(self.client.post("/logout", data={"csrf": self.logout_token}))
        self.record("Wylogowanie", result.status_code)
        code = self.run(self.client.get("/admin")).status_code
        self.record("Dostęp po wylogowaniu", code)
        if code == 401:
            self.signed_out("Sesja zakończona.")
        else:
            self.status("Nie potwierdzono wylogowania.", "bad")


def main():
    with tempfile.TemporaryDirectory(prefix="ai-guard-demo-") as lab, asyncio.Runner() as runner:
        root = tk.Tk()
        demo = Demo(root, Path(lab) / "edge.sqlite3", runner)
        try:
            root.mainloop()
        finally:
            demo.remembered.clear()
            runner.run(demo.client.aclose())


if __name__ == "__main__":
    main()
