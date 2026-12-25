"""หน้าต่างหลัก: sidebar ด้านซ้าย และหน้าต่าง ๆ ด้านขวา"""
import ctypes
import queue
import re
import sys

import customtkinter as ctk
import yt_dlp

from core import weblink
from core.downloader import JobQueue
from core.storage import History, Settings, resource_path
from core.version import APP_VERSION
from ui import theme
from ui.download_page import DownloadPage
from ui.history_page import HistoryPage
from ui.queue_page import QueuePage
from ui.settings_page import SettingsPage

APP_TITLE = 'Universal Downloader Pro - By Chai'
URL_RE = re.compile(r'^https?://\S+$')

NAV = [
    ('download', 'Download'),
    ('queue', 'Queue'),
    ('history', 'History'),
    ('settings', 'Settings'),
]


class Sidebar(ctk.CTkFrame):
    def __init__(self, app):
        super().__init__(app, width=230, corner_radius=0, fg_color=theme.SIDEBAR)
        self.app = app
        self.grid_propagate(False)
        self.pack_propagate(False)

        brand = ctk.CTkFrame(self, fg_color='transparent')
        brand.pack(fill='x', padx=20, pady=(24, 28))
        logo = ctk.CTkLabel(brand, text='', width=40, height=40, corner_radius=10, fg_color=theme.ACCENT,
                            image=theme.icon('play', 18, theme.WHITE))
        logo.pack(side='left')
        names = ctk.CTkFrame(brand, fg_color='transparent')
        names.pack(side='left', padx=(12, 0))
        ctk.CTkLabel(names, text='Universal', font=theme.font(15, 'bold'), anchor='w', height=18).pack(anchor='w')
        ctk.CTkLabel(names, text='Downloader Pro', font=theme.font(12), text_color=theme.MUTED,
                     anchor='w', height=16).pack(anchor='w')

        self.buttons = {}
        for key, label in NAV:
            btn = ctk.CTkButton(self, text=label, anchor='w', height=44, corner_radius=10,
                                font=theme.font(14), fg_color='transparent', hover_color=theme.HOVER,
                                text_color=theme.TEXT, image=theme.icon(key, 18, theme.MUTED),
                                compound='left', command=lambda k=key: app.show(k))
            btn.pack(fill='x', padx=14, pady=3)
            self.buttons[key] = btn

        self.badge = ctk.CTkLabel(self, text='', width=24, height=20, corner_radius=10,
                                  font=theme.font(11, 'bold'), fg_color=theme.ACCENT, text_color=theme.WHITE)

        footer = ctk.CTkFrame(self, fg_color='transparent')
        footer.pack(side='bottom', fill='x', padx=20, pady=18)
        self.engine_label = ctk.CTkLabel(footer, text='', font=theme.font(11), text_color=theme.MUTED, anchor='w')
        self.engine_label.pack(anchor='w')
        ctk.CTkLabel(footer, text=f'v{APP_VERSION}  ·  By Chai', font=theme.font(11), text_color=theme.MUTED, anchor='w').pack(anchor='w')

    def set_active(self, key):
        for k, btn in self.buttons.items():
            active = k == key
            btn.configure(fg_color=theme.ACCENT if active else 'transparent',
                          hover_color=theme.ACCENT_HOVER if active else theme.HOVER,
                          text_color=theme.WHITE if active else theme.TEXT,
                          image=theme.icon(k, 18, theme.WHITE if active else theme.MUTED))
        self._active = key
        self._style_badge()

    def set_badge(self, count):
        if count:
            self.badge.configure(text=str(count))
            self.badge.place(in_=self.buttons['queue'], relx=1.0, x=-12, rely=0.5, anchor='e')
            self._style_badge()
        else:
            self.badge.place_forget()

    def _style_badge(self):
        active = getattr(self, '_active', None) == 'queue'
        self.badge.configure(fg_color=theme.WHITE if active else theme.ACCENT,
                             text_color=theme.ACCENT if active else theme.WHITE,
                             bg_color=theme.ACCENT if active else theme.SIDEBAR)

    def set_engine(self, text):
        self.engine_label.configure(text=text)


class App(ctk.CTk):
    def __init__(self, engine_info, link=None):
        theme.apply()
        self.settings = Settings()
        ctk.set_appearance_mode(self.settings['theme'])
        super().__init__(fg_color=theme.BG)

        self.title(APP_TITLE)
        try:
            self.iconbitmap(resource_path('icon.ico'))
        except Exception:
            pass
        w, h = 1120, 740
        x = (self.winfo_screenwidth() - w) // 2
        y = max(0, (self.winfo_screenheight() - h) // 2 - 20)
        self.geometry(f'{w}x{h}+{x}+{y}')
        self.minsize(960, 660)

        self.engine_info = engine_info
        self.running_version = yt_dlp.version.__version__
        self.history = History()
        self._ui_calls = queue.Queue()
        self._last_clipboard = None
        self._recorded = set()
        self.jobs = JobQueue(lambda job: self.call_ui(self._on_job_update, job))

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.sidebar = Sidebar(self)
        self.sidebar.grid(row=0, column=0, sticky='ns')

        content = ctk.CTkFrame(self, fg_color='transparent')
        content.grid(row=0, column=1, sticky='nsew')
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(0, weight=1)
        self.pages = {
            'download': DownloadPage(content, self),
            'queue': QueuePage(content, self),
            'history': HistoryPage(content, self),
            'settings': SettingsPage(content, self),
        }
        for page in self.pages.values():
            page.grid(row=0, column=0, sticky='nsew', padx=36, pady=(30, 24))

        self.toast_label = ctk.CTkLabel(content, text='', corner_radius=10, font=theme.font(13),
                                        fg_color=theme.TEXT, text_color=theme.BG, height=38)
        self._toast_after = None

        self.current = None
        self.show('download')
        self.update_engine_label()
        self.bind('<FocusIn>', self._on_focus)
        self._poll()
        self.after(50, self.apply_titlebar)

        if engine_info.get('error'):
            self.after(800, lambda: self.toast('The updated yt-dlp failed to load, using the built-in one', 'error'))
        if link:
            self.after(300, lambda: self.open_link(link))
        self.after(400, self._check_link)
        self.after(1500, lambda: self.pages['settings'].check_update(auto=True))

    # ---- เรียก UI จาก thread อื่นอย่างปลอดภัย ----
    def call_ui(self, fn, *args):
        self._ui_calls.put((fn, args))

    def _poll(self):
        try:
            while True:
                fn, args = self._ui_calls.get_nowait()
                try:
                    fn(*args)
                except Exception as e:  # ไม่ให้ error ใน callback เดียวทำให้ loop หยุด
                    print('UI callback error:', e, file=sys.stderr)
        except queue.Empty:
            pass
        self.after(50, self._poll)

    # ---- การนำทาง ----
    def show(self, key):
        self.current = key
        page = self.pages[key]
        # CTkScrollableFrame ต้องยกกรอบนอกของมันขึ้นมา ไม่ใช่ตัวมันเอง
        getattr(page, '_parent_frame', page).tkraise()
        self.sidebar.set_active(key)
        on_show = getattr(self.pages[key], 'on_show', None)
        if on_show:
            on_show()

    def toast(self, text, kind='info'):
        colors = {'info': theme.TEXT, 'success': theme.SUCCESS, 'error': theme.ERROR}
        self.toast_label.configure(text=f'   {text}   ', fg_color=colors.get(kind, theme.TEXT),
                                   text_color=theme.BG if kind == 'info' else theme.WHITE)
        self.toast_label.place(relx=0.5, rely=1.0, y=-22, anchor='s')
        self.toast_label.lift()
        if self._toast_after:
            self.after_cancel(self._toast_after)
        self._toast_after = self.after(2800, self.toast_label.place_forget)

    def update_engine_label(self, extra=''):
        source = 'updated' if self.engine_info.get('engine') else 'built-in'
        self.sidebar.set_engine(f'yt-dlp {self.running_version} ({source}){extra}')

    def set_theme(self, mode):
        ctk.set_appearance_mode(mode)
        self.settings.set('theme', mode)
        self.after(50, self.apply_titlebar)

    def apply_titlebar(self):
        """ทำให้แถบชื่อหน้าต่างของ Windows เป็นสีเข้มตามธีม"""
        try:
            dark = ctk.get_appearance_mode() == 'Dark'
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            value = ctypes.c_int(1 if dark else 0)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(value), ctypes.sizeof(value))
            # บังคับให้ Windows วาดแถบชื่อใหม่
            self.withdraw()
            self.deiconify()
        except Exception:
            pass

    # ---- คิวและประวัติ ----
    def _on_job_update(self, job):
        self.pages['queue'].update_job(job)
        self.sidebar.set_badge(self.jobs.pending_count)
        if job.status == 'done' and job.id not in self._recorded:
            self._recorded.add(job.id)
            self.history.add(job.title, job.filepath, job.fmt, job.quality, job.url)
            self.pages['history'].refresh()
            self.toast(f'Downloaded: {theme.shorten(job.title, 50)}', 'success')
        elif job.status == 'error' and job.id not in self._recorded:
            self._recorded.add(job.id)
            self.toast(f'Download failed: {theme.shorten(job.title, 44)}', 'error')

    # ---- ลิงก์จากหน้าเว็บ ----
    def _check_link(self):
        link = weblink.take()
        if link:
            self.open_link(link)
        self.after(400, self._check_link)

    def open_link(self, link):
        """เติมลิงก์ให้แล้วเอาหน้าต่างขึ้นมา ผู้ใช้เป็นคนกดดาวน์โหลดเอง"""
        self.pages['download'].url_var.set(link)
        self.show('download')
        if self.state() == 'iconic':
            self.deiconify()
        self.lift()
        self.focus_force()
        self.toast('Link received from the website')

    # ---- ลิงก์ใน clipboard ----
    def _on_focus(self, event):
        if event.widget is not self or not self.settings['clipboard']:
            return
        try:
            text = self.clipboard_get().strip()
        except Exception:
            return
        if text == self._last_clipboard or not URL_RE.match(text):
            return
        self._last_clipboard = text
        page = self.pages['download']
        if page.url_var.get().strip():
            return
        page.url_var.set(text)
        self.show('download')
        self.toast('Link pasted from clipboard')
