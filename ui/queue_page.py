"""หน้า Queue: รายการดาวน์โหลด พร้อมความคืบหน้า ความเร็ว เวลาที่เหลือ และปุ่มยกเลิก"""
import os
import subprocess

import customtkinter as ctk

from core import downloader
from ui import theme

THUMB = (128, 72)

STATUS_TEXT = {
    'queued': ('Waiting', theme.MUTED),
    'downloading': ('Downloading', theme.ACCENT),
    'processing': ('Processing', theme.WARNING),
    'done': ('Completed', theme.SUCCESS),
    'error': ('Failed', theme.ERROR),
    'cancelled': ('Cancelled', theme.MUTED),
}


def open_path(path):
    if path and os.path.exists(path):
        os.startfile(path)


def show_in_folder(path, folder=None):
    if path and os.path.exists(path):
        subprocess.Popen(['explorer', '/select,', os.path.normpath(path)])
    elif folder and os.path.isdir(folder):
        os.startfile(folder)


class JobCard(ctk.CTkFrame):
    def __init__(self, master, page, job):
        super().__init__(master, fg_color=theme.CARD, corner_radius=14, border_width=1, border_color=theme.BORDER)
        self.page = page
        self.job = job
        self.grid_columnconfigure(1, weight=1)

        image = theme.rounded(job.image, THUMB, 10) if job.image else theme.icon(
            {'mp3': 'music', 'thumbnail': 'image'}.get(job.fmt, 'video'), 26, theme.MUTED)
        ctk.CTkLabel(self, text='', image=image, width=THUMB[0], height=THUMB[1], corner_radius=10,
                     fg_color='transparent' if job.image else theme.INPUT).grid(row=0, column=0, rowspan=3, padx=14, pady=14)

        self.title = ctk.CTkLabel(self, text='', font=theme.font(14, 'bold'), anchor='w')
        self.title.grid(row=0, column=1, sticky='ew', pady=(14, 0))

        line = ctk.CTkFrame(self, fg_color='transparent')
        line.grid(row=1, column=1, sticky='ew', pady=(2, 6))
        self.status = ctk.CTkLabel(line, text='', font=theme.font(12, 'bold'), anchor='w', height=18)
        self.status.pack(side='left')
        self.detail = ctk.CTkLabel(line, text='', font=theme.font(12), text_color=theme.MUTED, anchor='w', height=18)
        self.detail.pack(side='left', padx=(8, 0))

        self.bar = ctk.CTkProgressBar(self, height=8, corner_radius=4)
        self.bar.grid(row=2, column=1, sticky='ew', pady=(0, 16))

        self.actions = ctk.CTkFrame(self, fg_color='transparent')
        self.actions.grid(row=0, column=2, rowspan=3, padx=(12, 14))
        self._action_state = None
        self.refresh()

    def _set_actions(self, state):
        if state == self._action_state:
            return
        self._action_state = state
        for w in self.actions.winfo_children():
            w.destroy()
        job = self.job
        if state == 'active':
            theme.icon_button(self.actions, 'cancel', lambda: self.page.app.jobs.cancel(job)).pack(side='left')
        elif state == 'done':
            theme.icon_button(self.actions, 'open', lambda: open_path(job.filepath)).pack(side='left', padx=2)
            theme.icon_button(self.actions, 'folder', lambda: show_in_folder(job.filepath, job.folder)).pack(
                side='left', padx=2)
            theme.icon_button(self.actions, 'delete', lambda: self.page.remove(job)).pack(side='left', padx=2)
        else:
            theme.icon_button(self.actions, 'refresh', lambda: self.page.retry(job)).pack(side='left', padx=2)
            theme.icon_button(self.actions, 'delete', lambda: self.page.remove(job)).pack(side='left', padx=2)

    def refresh(self):
        job = self.job
        self.title.configure(text=theme.shorten(job.title, 64))
        label, color = STATUS_TEXT[job.status]
        if job.status in ('downloading', 'processing') and job.phase:
            label = f'{label} · {job.phase}' if job.status == 'downloading' else job.phase
        self.status.configure(text=label, text_color=color)

        parts = [job.quality_label]
        if job.status == 'downloading':
            if job.total:
                parts.append(f'{downloader.format_size(job.downloaded)} of {downloader.format_size(job.total)}')
            if job.speed:
                parts.append(f'{downloader.format_size(job.speed)}/s')
            if job.eta is not None:
                parts.append(downloader.format_eta(job.eta))
        elif job.status == 'done' and job.filepath and os.path.exists(job.filepath):
            parts.append(downloader.format_size(os.path.getsize(job.filepath)))
        elif job.status == 'error':
            parts = [theme.shorten(job.error, 80)]
        self.detail.configure(text='  ·  '.join(p for p in parts if p),
                              text_color=theme.ERROR if job.status == 'error' else theme.MUTED)

        if job.status == 'processing':
            if self.bar.cget('mode') != 'indeterminate':
                self.bar.configure(mode='indeterminate')
                self.bar.start()
        else:
            if self.bar.cget('mode') != 'determinate':
                self.bar.stop()
                self.bar.configure(mode='determinate')
            self.bar.set(job.progress if job.status != 'queued' else 0)
        self.bar.configure(progress_color=theme.SUCCESS if job.status == 'done' else
                           theme.MUTED if job.status in ('error', 'cancelled') else theme.ACCENT)
        self._set_actions('active' if job.active else 'done' if job.status == 'done' else 'failed')


class QueuePage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color='transparent')
        self.app = app
        self.cards = {}

        top = ctk.CTkFrame(self, fg_color='transparent')
        top.pack(fill='x')
        self.header = theme.page_header(top, 'Queue', '')
        self.header.pack(side='left')
        theme.secondary_button(top, 'Clear finished', 'clear', command=self.clear_finished).pack(
            side='right', anchor='s')

        self.list = ctk.CTkScrollableFrame(self, fg_color='transparent')
        self.list.pack(fill='both', expand=True, pady=(20, 0))

        self.empty = ctk.CTkFrame(self, fg_color='transparent')
        ctk.CTkLabel(self.empty, text='', image=theme.icon('queue', 48, theme.MUTED)).pack()
        ctk.CTkLabel(self.empty, text='No downloads yet', font=theme.font(16, 'bold')).pack(pady=(12, 2))
        ctk.CTkLabel(self.empty, text='Downloads you start or add to the queue show up here',
                     font=theme.font(13), text_color=theme.MUTED).pack()
        theme.secondary_button(self.empty, 'Go to Download', 'download',
                               command=lambda: app.show('download')).pack(pady=16)
        self.rebuild()

    def _update_header(self):
        jobs = self.app.jobs.jobs
        running = sum(1 for j in jobs if j.status in ('downloading', 'processing'))
        waiting = sum(1 for j in jobs if j.status == 'queued')
        done = sum(1 for j in jobs if j.status == 'done')
        if not jobs:
            text = 'Nothing in the queue'
        else:
            text = f'{running} downloading  ·  {waiting} waiting  ·  {done} completed'
        self.header.subtitle.configure(text=text)
        if jobs:
            self.empty.place_forget()
        else:
            self.empty.place(relx=0.5, rely=0.45, anchor='center')

    def rebuild(self):
        for card in self.cards.values():
            card.destroy()
        self.cards = {}
        for job in self.app.jobs.jobs:
            card = JobCard(self.list, self, job)
            card.pack(fill='x', pady=(0, 10), padx=(0, 6))
            self.cards[job.id] = card
        self._update_header()

    def update_job(self, job):
        ids = [j.id for j in self.app.jobs.jobs]
        if job.id not in self.cards or list(self.cards) != ids:
            self.rebuild()
        else:
            self.cards[job.id].refresh()
            self._update_header()

    def remove(self, job):
        self.app.jobs.remove(job)
        self.rebuild()
        self.app.sidebar.set_badge(self.app.jobs.pending_count)

    def retry(self, job):
        self.app.jobs.remove(job)
        new = downloader.Job(job.url, job.fmt, job.quality, job.folder, name=job.name,
                             title=None if job.title == job.url else job.title, image=job.image)
        self.app.jobs.add(new)

    def clear_finished(self):
        self.app.jobs.clear_finished()
        self.rebuild()
