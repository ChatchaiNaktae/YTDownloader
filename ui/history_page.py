"""หน้า History: ไฟล์ที่โหลดเสร็จแล้ว เปิดไฟล์/โฟลเดอร์ได้"""
import os
import time
from tkinter import messagebox

import customtkinter as ctk

from ui import theme
from ui.queue_page import open_path, show_in_folder

FORMAT_ICON = {'mp4': 'video', 'mp3': 'music', 'thumbnail': 'image'}


def describe(item):
    fmt = item.get('format')
    if fmt == 'mp3':
        q = f"MP3 · {item.get('quality')} kbps"
    elif fmt == 'thumbnail':
        q = 'Thumbnail'
    else:
        q = f"MP4 · {item.get('quality')}"
    when = time.strftime('%d %b %Y, %H:%M', time.localtime(item.get('time', 0)))
    return f'{q}  ·  {when}'


class HistoryPage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color='transparent')
        self.app = app

        top = ctk.CTkFrame(self, fg_color='transparent')
        top.pack(fill='x')
        self.header = theme.page_header(top, 'History', '')
        self.header.pack(side='left')
        theme.secondary_button(top, 'Clear all', 'delete', command=self.clear_all).pack(side='right', anchor='s')

        self.list = ctk.CTkScrollableFrame(self, fg_color='transparent')
        self.list.pack(fill='both', expand=True, pady=(20, 0))

        self.empty = ctk.CTkFrame(self, fg_color='transparent')
        ctk.CTkLabel(self.empty, text='', image=theme.icon('history', 48, theme.MUTED)).pack()
        ctk.CTkLabel(self.empty, text='No history yet', font=theme.font(16, 'bold')).pack(pady=(12, 2))
        ctk.CTkLabel(self.empty, text='Finished downloads are listed here so you can open them later',
                     font=theme.font(13), text_color=theme.MUTED).pack()
        self._dirty = True

    def on_show(self):
        if self._dirty:
            self._render()

    def refresh(self):
        self._dirty = True
        if self.app.current == 'history':
            self._render()

    def _render(self):
        self._dirty = False
        for w in self.list.winfo_children():
            w.destroy()
        items = self.app.history.items
        n = len(items)
        self.header.subtitle.configure(text=f'{n} download{"s" if n != 1 else ""}' if n else 'Nothing here yet')
        if not items:
            self.empty.place(relx=0.5, rely=0.45, anchor='center')
            return
        self.empty.place_forget()
        for item in items:
            self._row(item)

    def _row(self, item):
        path = item.get('path')
        exists = bool(path) and os.path.exists(path)
        row = theme.card(self.list, corner_radius=12)
        row.pack(fill='x', pady=(0, 8), padx=(0, 6))
        row.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(row, text='', width=44, height=44, corner_radius=10, fg_color=theme.ACCENT_SOFT,
                     image=theme.icon(FORMAT_ICON.get(item.get('format'), 'video'), 20, theme.ACCENT)).grid(
            row=0, column=0, rowspan=2, padx=14, pady=12)
        ctk.CTkLabel(row, text=theme.shorten(item.get('title') or 'Untitled', 80), font=theme.font(14, 'bold'),
                     anchor='w', height=20).grid(row=0, column=1, sticky='sew', pady=(12, 0))
        meta = describe(item) + ('' if exists else '  ·  File moved or deleted')
        ctk.CTkLabel(row, text=meta, font=theme.font(12), text_color=theme.MUTED if exists else theme.WARNING,
                     anchor='w', height=18).grid(row=1, column=1, sticky='new', pady=(0, 12))

        actions = ctk.CTkFrame(row, fg_color='transparent')
        actions.grid(row=0, column=2, rowspan=2, padx=(8, 12))
        if exists:
            theme.icon_button(actions, 'open', lambda: open_path(path)).pack(side='left', padx=2)
            theme.icon_button(actions, 'folder', lambda: show_in_folder(path)).pack(side='left', padx=2)
        theme.icon_button(actions, 'cancel', lambda: self.remove(item)).pack(side='left', padx=2)

    def remove(self, item):
        self.app.history.remove(item)
        self._render()

    def clear_all(self):
        if not self.app.history.items:
            return
        if messagebox.askyesno('Clear history', 'Remove all items from the history?\n'
                                                'Your downloaded files are not deleted.'):
            self.app.history.clear()
            self._render()
