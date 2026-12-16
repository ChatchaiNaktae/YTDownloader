"""หน้า Settings: ธีม ค่าเริ่มต้นของการดาวน์โหลด ตัวอัปเดต yt-dlp และข้อมูลแอป"""
import os
import threading
from tkinter import filedialog, messagebox

import customtkinter as ctk

import updater
from core import downloader
from core.version import APP_VERSION
from ui import theme

FORMAT_NAMES = {'mp4': 'Video MP4', 'mp3': 'Audio MP3', 'thumbnail': 'Thumbnail'}
FORMAT_KEYS = {v: k for k, v in FORMAT_NAMES.items()}


class SettingsPage(ctk.CTkScrollableFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color='transparent')
        self.app = app
        s = app.settings
        self._pending_version = None

        theme.page_header(self, 'Settings', 'Appearance, download defaults and the download engine').pack(
            fill='x', padx=(0, 8))

        # ---- Appearance ----
        box = self._section('Appearance')
        self._row(box, 'Theme', 'Choose how the app looks', lambda m: ctk.CTkSegmentedButton(
            m, values=['Dark', 'Light', 'System'], width=260, height=34, font=theme.font(13),
            command=app.set_theme), attr='theme_btn')
        self.theme_btn.set(s['theme'])

        # ---- Downloads ----
        box = self._section('Downloads')
        self._row(box, 'Save folder', '', self._folder_widget, attr='folder_btn')
        self._update_folder_desc()
        self._row(box, 'Default format', 'Used when you open the app', lambda m: ctk.CTkSegmentedButton(
            m, values=list(FORMAT_KEYS), width=320, height=34, font=theme.font(13),
            command=lambda v: s.set('format', FORMAT_KEYS[v])), attr='format_btn')
        self.format_btn.set(FORMAT_NAMES.get(s['format'], 'Video MP4'))
        self._row(box, 'Video quality', 'Highest resolution to download; lower is used if a video lacks it',
                  lambda m: ctk.CTkOptionMenu(m, values=downloader.VIDEO_QUALITIES, width=160, height=34,
                                              font=theme.font(13), dropdown_font=theme.font(13),
                                              command=lambda v: s.set('video_quality', v)), attr='video_menu')
        self.video_menu.set(s['video_quality'])
        self._row(box, 'MP3 quality', 'Bitrate for audio downloads',
                  lambda m: ctk.CTkOptionMenu(m, values=[f'{q} kbps' for q in downloader.AUDIO_QUALITIES],
                                              width=160, height=34, font=theme.font(13),
                                              dropdown_font=theme.font(13),
                                              command=lambda v: s.set('audio_quality', v.split()[0])),
                  attr='audio_menu')
        self.audio_menu.set(f"{s['audio_quality']} kbps")
        self._row(box, 'Detect copied links', 'Fill in the link box when you copy a link and come back to the app',
                  lambda m: ctk.CTkSwitch(m, text='', width=46, command=self._toggle_clipboard),
                  attr='clip_switch', last=True)
        self.clip_switch.select() if s['clipboard'] else self.clip_switch.deselect()

        # ---- Engine ----
        box = self._section('Download engine')
        self._row(box, 'yt-dlp', '', lambda m: theme.secondary_button(
            m, 'Update Engine', 'sync', width=150, command=lambda: self.check_update(auto=False)),
            attr='update_btn', last=True, desc_attr='engine_desc')
        self._set_engine_desc()

        # ---- About ----
        box = self._section('About')
        about = ctk.CTkFrame(box, fg_color='transparent')
        about.pack(fill='x', padx=20, pady=18)
        ctk.CTkLabel(about, text=f'Universal Downloader Pro {APP_VERSION} - By Chai', font=theme.font(14, 'bold'),
                     anchor='w').pack(anchor='w')
        ctk.CTkLabel(about, text='Download video, audio and thumbnails from YouTube, X, Instagram, Pixiv and more.\n'
                                 'Powered by yt-dlp and FFmpeg.', font=theme.font(12), text_color=theme.MUTED,
                     anchor='w', justify='left').pack(anchor='w', pady=(2, 0))

    # ---- โครงของหน้า ----
    def _section(self, title):
        ctk.CTkLabel(self, text=title.upper(), font=theme.font(11, 'bold'), text_color=theme.MUTED,
                     anchor='w').pack(fill='x', pady=(24, 8))
        box = theme.card(self)
        box.pack(fill='x', padx=(0, 8))
        return box

    def _row(self, box, title, desc, make_widget, attr, last=False, desc_attr=None):
        row = ctk.CTkFrame(box, fg_color='transparent')
        row.pack(fill='x', padx=20, pady=14)
        text = ctk.CTkFrame(row, fg_color='transparent')
        text.pack(side='left', fill='x', expand=True)
        ctk.CTkLabel(text, text=title, font=theme.font(14), anchor='w', height=20).pack(anchor='w')
        d = ctk.CTkLabel(text, text=desc, font=theme.font(12), text_color=theme.MUTED, anchor='w',
                         justify='left', height=18)
        d.pack(anchor='w')
        setattr(self, desc_attr or f'{attr}_desc', d)
        widget = make_widget(row)
        widget.pack(side='right')
        setattr(self, attr, widget)
        if not last:
            ctk.CTkFrame(box, height=1, fg_color=theme.BORDER).pack(fill='x', padx=20)

    # ---- Downloads ----
    def _folder_widget(self, master):
        return theme.secondary_button(master, 'Change', 'folder', width=110, command=self._change_folder)

    def _update_folder_desc(self):
        self.folder_btn_desc.configure(text=theme.shorten(self.app.settings['folder'], 70))

    def _change_folder(self):
        folder = filedialog.askdirectory(initialdir=self.app.settings['folder'])
        if folder:
            self.app.settings.set('folder', os.path.normpath(folder))
            self._update_folder_desc()

    def _toggle_clipboard(self):
        self.app.settings.set('clipboard', bool(self.clip_switch.get()))

    def on_show(self):
        self._update_folder_desc()
        self.format_btn.set(FORMAT_NAMES.get(self.app.settings['format'], 'Video MP4'))
        self.video_menu.set(self.app.settings['video_quality'])
        self.audio_menu.set(f"{self.app.settings['audio_quality']} kbps")

    # ---- ตัวอัปเดต yt-dlp ----
    def _set_engine_desc(self, extra=''):
        source = 'updated copy' if self.app.engine_info.get('engine') else 'built into the app'
        self.engine_desc.configure(text=f'Version {self.app.running_version} ({source}){extra}')

    def check_update(self, auto=False):
        if self._pending_version:
            self._ask_restart(self._pending_version)
            return
        self.update_btn.configure(state='disabled', text='Checking…')
        self._set_engine_desc('  ·  checking for updates')

        def work():
            try:
                status, version = updater.check_and_install(self.app.running_version, auto=auto)
                self.app.call_ui(self._update_done, auto, status, version, None)
            except Exception as e:
                self.app.call_ui(self._update_done, auto, None, None, f'{type(e).__name__}: {e}')

        threading.Thread(target=work, daemon=True).start()

    def _update_done(self, auto, status, version, error):
        self.update_btn.configure(state='normal', text='Update Engine')
        if error:
            self._set_engine_desc('  ·  update check failed')
            if not auto:
                messagebox.showerror('Update Error', f'Could not update yt-dlp:\n{error}')
        elif status in ('installed', 'ready'):
            self._pending_version = version
            self._set_engine_desc(f'  ·  {version} ready, restart to apply')
            self.update_btn.configure(text='Restart to Apply')
            self.app.update_engine_label(f'\n{version} ready — restart')
            if auto:
                self.app.toast(f'yt-dlp {version} downloaded. Restart from Settings to use it')
            else:
                self._ask_restart(version)
        else:
            self._set_engine_desc('  ·  up to date')
            if not auto:
                self.app.toast(f'yt-dlp is up to date ({self.app.running_version})', 'success')

    def _ask_restart(self, version):
        busy = self.app.jobs.pending_count
        warn = f'\n\n{busy} download(s) in progress will be stopped.' if busy else ''
        if messagebox.askyesno('Engine Updated', f'yt-dlp {version} is ready.\nRestart the app now to use it?{warn}'):
            updater.restart_app()
            self.app.destroy()
