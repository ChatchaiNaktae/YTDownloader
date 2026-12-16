"""หน้า Download: วางลิงก์ ดูพรีวิว เลือกรูปแบบ/ความละเอียด แล้วเริ่มโหลดหรือเพิ่มเข้าคิว"""
import os
import threading
from io import BytesIO
from tkinter import filedialog

import customtkinter as ctk
import requests
from PIL import Image

from core import downloader
from ui import theme

THUMB_SIZE = (336, 189)
FORMATS = {'Video  MP4': 'mp4', 'Audio  MP3': 'mp3', 'Thumbnail': 'thumbnail'}
FORMAT_LABELS = {v: k for k, v in FORMATS.items()}


def clear_entry(entry):
    """ล้างช่องกรอก แล้วแสดง placeholder กลับมา (CTkEntry ไม่ทำให้เองถ้าช่องยังไม่เคยเสียโฟกัส)"""
    entry.delete(0, 'end')
    if entry.focus_get() is not entry._entry:
        activate = getattr(entry, '_activate_placeholder', None)
        if activate:
            activate()


class EntryVar:
    """ทำตัวเหมือน StringVar แต่ไม่ผูก textvariable กับ CTkEntry (ไม่งั้น placeholder จะไม่ขึ้น)"""

    def __init__(self, entry, on_change):
        self.entry = entry
        self.on_change = on_change
        for seq in ('<KeyRelease>', '<<Paste>>', '<<Cut>>'):
            entry.bind(seq, lambda e: entry.after_idle(on_change), add='+')

    def get(self):
        return self.entry.get()

    def set(self, text):
        clear_entry(self.entry)
        if text:
            if getattr(self.entry, '_placeholder_text_active', False):
                deactivate = getattr(self.entry, '_deactivate_placeholder', None)
                if deactivate:
                    deactivate()
            self.entry.insert(0, text)
        self.on_change()


class DownloadPage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color='transparent')
        self.app = app
        self.settings = app.settings
        self.info = None
        self.image = None
        self._fetch_token = 0
        self._debounce = None

        theme.page_header(self, 'Download',
                          'Paste a link from YouTube, X, Instagram, Pixiv and many more sites').pack(fill='x')

        # ---- ช่องใส่ลิงก์ ----
        url_card = theme.card(self)
        url_card.pack(fill='x', pady=(20, 14))
        row = ctk.CTkFrame(url_card, fg_color='transparent')
        row.pack(fill='x', padx=16, pady=16)
        ctk.CTkLabel(row, text='', image=theme.icon('link', 18, theme.MUTED)).pack(side='left', padx=(4, 10))
        self.url_entry = ctk.CTkEntry(row, height=44, font=theme.font(14),
                                      placeholder_text='https://www.youtube.com/watch?v=...', border_width=0)
        self.url_entry.pack(side='left', fill='x', expand=True)
        self.clear_btn = theme.icon_button(row, 'cancel', self.clear)
        self.clear_btn.pack(side='left', padx=(6, 0))
        theme.secondary_button(row, 'Paste', 'paste', width=96, height=44, command=self.paste).pack(
            side='left', padx=(8, 0))
        self.url_var = EntryVar(self.url_entry, self._on_url_change)
        self._last_url = ''


        # ---- พรีวิวและตัวเลือก ----
        body = theme.card(self)
        body.pack(fill='both', expand=True)
        body.grid_columnconfigure(1, weight=1)

        left = ctk.CTkFrame(body, fg_color='transparent')
        left.grid(row=0, column=0, sticky='n', padx=(20, 10), pady=20)
        self.thumb = ctk.CTkLabel(left, text='', width=THUMB_SIZE[0], height=THUMB_SIZE[1], corner_radius=12,
                                  fg_color=theme.INPUT, image=theme.icon('video', 40, theme.MUTED))
        self.thumb.pack()
        self.title_label = ctk.CTkLabel(left, text='No video selected', font=theme.font(16, 'bold'),
                                        wraplength=THUMB_SIZE[0], justify='left', anchor='w')
        self.title_label.pack(fill='x', pady=(14, 2))
        self.meta_label = ctk.CTkLabel(left, text='Paste a link to see a preview', font=theme.font(12),
                                       text_color=theme.MUTED, anchor='w', justify='left',
                                       wraplength=THUMB_SIZE[0])
        self.meta_label.pack(fill='x')

        right = ctk.CTkFrame(body, fg_color='transparent')
        right.grid(row=0, column=1, sticky='nsew', padx=(10, 20), pady=20)

        self._section(right, 'Format')
        self.format_btn = ctk.CTkSegmentedButton(right, values=list(FORMATS), height=38, font=theme.font(13),
                                                 command=self._on_format_change)
        self.format_btn.pack(fill='x')

        self._section(right, 'Quality')
        self.quality_menu = ctk.CTkOptionMenu(right, values=['Best'], height=38, font=theme.font(13),
                                              dropdown_font=theme.font(13), command=self._on_quality_change)
        self.quality_menu.pack(fill='x')

        self._section(right, 'File name')
        self.name_entry = ctk.CTkEntry(right, height=38, font=theme.font(13), border_width=0,
                                       placeholder_text='Leave blank to use the original title')
        self.name_entry.pack(fill='x')

        self._section(right, 'Save to')
        folder_row = ctk.CTkFrame(right, fg_color=theme.INPUT, corner_radius=8, height=38)
        folder_row.pack(fill='x')
        ctk.CTkLabel(folder_row, text='', image=theme.icon('folder', 16, theme.MUTED)).pack(side='left', padx=(12, 8))
        self.folder_label = ctk.CTkLabel(folder_row, text='', font=theme.font(13), anchor='w')
        self.folder_label.pack(side='left', fill='x', expand=True)
        ctk.CTkButton(folder_row, text='Change', width=72, height=30, font=theme.font(12),
                      fg_color='transparent', hover_color=theme.HOVER, text_color=theme.ACCENT,
                      command=self.change_folder).pack(side='right', padx=4, pady=4)

        actions = ctk.CTkFrame(right, fg_color='transparent')
        actions.pack(fill='x', side='bottom', pady=(18, 0))
        self.download_btn = ctk.CTkButton(actions, text='Download', height=48, font=theme.font(15, 'bold'),
                                          image=theme.icon('download', 18, theme.WHITE), compound='left',
                                          command=lambda: self.start(front=True))
        self.download_btn.pack(side='right', fill='x', expand=True, padx=(10, 0))
        theme.secondary_button(actions, 'Add to Queue', 'add', height=48, width=150,
                               command=lambda: self.start(front=False)).pack(side='right')

        self.format_btn.set(FORMAT_LABELS.get(self.settings['format'], 'Video  MP4'))
        self._refresh_quality()
        self._refresh_folder()

    def _section(self, master, text):
        ctk.CTkLabel(master, text=text, font=theme.font(12, 'bold'), text_color=theme.MUTED,
                     anchor='w').pack(fill='x', pady=(12, 6))

    def on_show(self):
        self._refresh_folder()
        self.format_btn.set(FORMAT_LABELS.get(self.settings['format'], 'Video  MP4'))
        self._refresh_quality()

    # ---- ลิงก์และพรีวิว ----
    def paste(self):
        try:
            text = self.clipboard_get().strip()
        except Exception:
            self.app.toast('Clipboard is empty', 'error')
            return
        self.url_var.set(text)

    def clear(self):
        self.url_var.set('')
        clear_entry(self.name_entry)

    def _on_url_change(self, *_):
        url = self.url_var.get().strip()
        if url == self._last_url:
            return
        self._last_url = url
        if self._debounce:
            self.after_cancel(self._debounce)
        self._debounce = self.after(500, self._fetch_preview)

    def _reset_preview(self, title='No video selected', meta='Paste a link to see a preview'):
        self.info = None
        self.image = None
        self.thumb.configure(image=theme.icon('video', 40, theme.MUTED), fg_color=theme.INPUT)
        self.title_label.configure(text=title)
        self.meta_label.configure(text=meta, text_color=theme.MUTED)
        self._refresh_quality()

    def _fetch_preview(self):
        url = self.url_var.get().strip()
        self._fetch_token += 1
        token = self._fetch_token
        if not url.startswith(('http://', 'https://')):
            self._reset_preview() if not url else self._reset_preview('Not a valid link',
                                                                      'Links start with http:// or https://')
            return
        self._reset_preview('Fetching info…', 'This takes a few seconds')

        def work():
            try:
                info = downloader.fetch_info(url)
                image = None
                if info.get('thumbnail'):
                    try:
                        r = requests.get(info['thumbnail'], timeout=10)
                        image = Image.open(BytesIO(r.content))
                        image.load()
                    except Exception:
                        image = None
                self.app.call_ui(self._apply_preview, token, info, image)
            except Exception as e:
                self.app.call_ui(self._preview_failed, token, downloader.clean_error(e))

        threading.Thread(target=work, daemon=True).start()

    def _apply_preview(self, token, info, image):
        if token != self._fetch_token:
            return
        self.info = info
        self.image = image
        self.title_label.configure(text=theme.shorten(info['title'], 110))
        meta = ' · '.join(x for x in (info['uploader'], downloader.format_duration(info['duration'])) if x)
        self.meta_label.configure(text=meta, text_color=theme.MUTED)
        if image:
            self.thumb.configure(image=theme.rounded(image, THUMB_SIZE), fg_color='transparent')
        self._refresh_quality()

    def _preview_failed(self, token, error):
        if token != self._fetch_token:
            return
        self._reset_preview("Couldn't load a preview", 'The link may be private, restricted or unsupported. '
                                                       'You can still try to download it.')

    # ---- ตัวเลือก ----
    @property
    def fmt(self):
        return FORMATS[self.format_btn.get()]

    def _on_format_change(self, _value):
        self.settings.set('format', self.fmt)
        self._refresh_quality()

    def _on_quality_change(self, value):
        if self.fmt == 'mp4':
            # จำความละเอียดที่เลือกไว้ เว้นแต่เลือก Best ตอนคลิปไม่มีตัวเลือก
            self.settings.set('video_quality', value)
        elif self.fmt == 'mp3':
            self.settings.set('audio_quality', value.split()[0])

    def _refresh_quality(self):
        fmt = self.fmt
        if fmt == 'thumbnail':
            self.quality_menu.configure(values=['Original'], state='disabled')
            self.quality_menu.set('Original')
        elif fmt == 'mp3':
            values = [f'{q} kbps' for q in downloader.AUDIO_QUALITIES]
            self.quality_menu.configure(values=values, state='normal')
            self.quality_menu.set(f"{self.settings['audio_quality']} kbps")
        else:
            values = (downloader.available_video_qualities(self.info['heights'])
                      if self.info and self.info['heights'] else downloader.VIDEO_QUALITIES)
            self.quality_menu.configure(values=values, state='normal')
            self.quality_menu.set(self._pick_video_quality(values))

    def _pick_video_quality(self, values):
        wanted = self.settings['video_quality']
        if wanted in values:
            return wanted
        if wanted == 'Best':
            return 'Best'
        # คลิปนี้ไม่มีความละเอียดที่ตั้งไว้ เลือกตัวที่ใกล้ที่สุดที่ไม่เกิน
        target = int(wanted[:-1])
        lower = [v for v in values[1:] if int(v[:-1]) <= target]
        return lower[0] if lower else values[-1]

    def _refresh_folder(self):
        folder = self.settings['folder']
        self.folder_label.configure(text=theme.shorten(folder, 46))

    def change_folder(self):
        folder = filedialog.askdirectory(initialdir=self.settings['folder'])
        if folder:
            self.settings.set('folder', os.path.normpath(folder))
            self._refresh_folder()

    # ---- เริ่มดาวน์โหลด ----
    def start(self, front):
        url = self.url_var.get().strip()
        if not url:
            self.app.toast('Paste a link first', 'error')
            self.url_entry.focus_set()
            return
        if not url.startswith(('http://', 'https://')):
            self.app.toast('That is not a valid link', 'error')
            return
        if self.fmt == 'thumbnail' and not downloader.is_youtube(url):
            self.app.toast('Thumbnail download only works with YouTube links', 'error')
            return
        if not os.path.isdir(self.settings['folder']):
            self.app.toast('The save folder no longer exists, choose another one', 'error')
            return

        quality = self.quality_menu.get().split()[0]
        title = self.info['title'] if self.info else None
        job = downloader.Job(url, self.fmt, quality, self.settings['folder'],
                             name=self.name_entry.get(), title=title, image=self.image)
        self.app.jobs.add(job, front=front)

        self._fetch_token += 1
        self.url_var.set('')
        clear_entry(self.name_entry)
        if self._debounce:
            self.after_cancel(self._debounce)
            self._debounce = None
        self._reset_preview()
        if front:
            self.app.show('queue')
        else:
            self.app.toast('Added to queue')
