"""ส่วนที่คุยกับ yt-dlp: ดึงข้อมูลคลิป, ดาวน์โหลด และคิวดาวน์โหลด

ไฟล์นี้ไม่แตะ UI เลย ทุกอย่างที่ต้องแจ้ง UI จะส่งผ่าน callback ที่ UI ส่งมาเอง
"""
import itertools
import os
import re
import threading
import time

import yt_dlp

from core.storage import resource_path

VIDEO_QUALITIES = ['Best', '2160p', '1440p', '1080p', '720p', '480p', '360p']
AUDIO_QUALITIES = ['320', '192', '128']
ANSI = re.compile(r'\x1b\[[0-9;]*m')


class Cancelled(Exception):
    pass


def clean_error(e):
    msg = ANSI.sub('', str(e))
    return re.sub(r'^ERROR:\s*', '', msg).strip()


def is_youtube(url):
    return 'youtube.com' in url or 'youtu.be' in url


def js_runtimes():
    """JavaScript engine ที่ yt-dlp ใช้แก้ challenge ของ YouTube

    yt-dlp เลือกตัวที่เร็วที่สุดที่มีในเครื่องเอง (deno > node > quickjs)
    QuickJS (qjs.exe) แนบมากับแอป เลยโหลด YouTube ได้แม้เครื่องไม่มี Node.js
    """
    runtimes = {'deno': {}, 'node': {}}
    qjs = resource_path('qjs.exe')
    if os.path.isfile(qjs):
        runtimes['quickjs'] = {'path': qjs}
    return runtimes


def base_opts():
    """ตัวเลือกพื้นฐานที่ใช้ทุกครั้ง เพื่อลดปัญหา HTTP Error 403 จาก YouTube"""
    return {
        # YouTube ต้องใช้ JavaScript runtime แก้ challenge ไม่งั้นลิงก์วิดีโอจะโดน 403
        'js_runtimes': js_runtimes(),
        # อนุญาตให้ดึงสคริปต์ solver จาก GitHub ถ้าตัวที่ติดมาใช้ไม่ได้
        'remote_components': ['ejs:github'],
        'retries': 10,
        'fragment_retries': 10,
        'http_chunk_size': 10 * 1024 * 1024,
        'quiet': True,
        'no_warnings': True,
        'noprogress': True,
    }


def fetch_info(url):
    """ดึงข้อมูลคลิปสำหรับพรีวิว คืนค่า dict ที่ UI ใช้ได้เลย"""
    with yt_dlp.YoutubeDL({**base_opts(), 'noplaylist': True}) as ydl:
        info = ydl.extract_info(url, download=False)
    if info.get('_type') == 'playlist' and info.get('entries'):
        info = next(iter(info['entries']))
    heights = sorted({f['height'] for f in info.get('formats') or []
                      if f.get('height') and f.get('vcodec') not in (None, 'none')}, reverse=True)
    return {
        'title': info.get('title') or 'Untitled',
        'uploader': info.get('uploader') or info.get('channel') or info.get('extractor_key') or '',
        'duration': info.get('duration'),
        'thumbnail': info.get('thumbnail'),
        'heights': heights,
    }


def available_video_qualities(heights):
    """ตัวเลือกความละเอียดที่คลิปนี้มีจริง เช่น ['Best', '1080p', '720p']"""
    return ['Best'] + [f'{h}p' for h in heights]


def format_duration(seconds):
    if not seconds:
        return ''
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f'{h}:{m:02d}:{s:02d}' if h else f'{m}:{s:02d}'


def format_size(num):
    if not num:
        return ''
    for unit in ('B', 'KB', 'MB', 'GB'):
        if num < 1024 or unit == 'GB':
            return f'{num:.0f} {unit}' if unit == 'B' else f'{num:.1f} {unit}'
        num /= 1024


def format_eta(seconds):
    if seconds is None:
        return ''
    seconds = int(seconds)
    m, s = divmod(seconds, 60)
    return f'{m}:{s:02d} left' if m < 60 else f'{m // 60}h {m % 60}m left'


class Job:
    """งานดาวน์โหลดหนึ่งรายการในคิว"""
    _ids = itertools.count(1)

    def __init__(self, url, fmt, quality, folder, name='', title=None, image=None):
        self.id = next(self._ids)
        self.url = url
        self.fmt = fmt                # mp4 / mp3 / thumbnail
        self.quality = quality        # 'Best', '1080p', '192' ...
        self.folder = folder
        self.name = name.strip()
        self.title = title or url
        self.image = image            # PIL image ของพรีวิว (ถ้ามี)
        self.status = 'queued'        # queued / downloading / processing / done / error / cancelled
        self.progress = 0.0
        self.speed = None
        self.eta = None
        self.downloaded = None
        self.total = None
        self.phase = ''
        self.error = ''
        self.filepath = None
        self.cancel_event = threading.Event()

    @property
    def quality_label(self):
        if self.fmt == 'mp3':
            return f'MP3 · {self.quality} kbps'
        if self.fmt == 'thumbnail':
            return 'Thumbnail'
        return f'MP4 · {self.quality}'

    @property
    def active(self):
        return self.status in ('queued', 'downloading', 'processing')

    def build_opts(self):
        template = self.name or '%(title)s'
        opts = {
            **base_opts(),
            'noplaylist': True,
            'outtmpl': os.path.join(self.folder, f'{template}.%(ext)s'),
            'ffmpeg_location': resource_path('.'),
            'windowsfilenames': True,
        }
        if self.fmt == 'mp3':
            opts.update({
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': str(self.quality),
                }],
            })
        elif self.fmt == 'thumbnail':
            opts.update({
                'skip_download': True,
                'writethumbnail': True,
                'outtmpl': os.path.join(self.folder, template),
            })
        else:
            # เลือกความละเอียดสูงสุดที่ไม่เกินที่เลือกไว้ และชอบไฟล์ mp4/m4a ถ้าความละเอียดเท่ากัน
            sort = ['ext:mp4:m4a']
            if self.quality != 'Best':
                sort.insert(0, f'res:{self.quality[:-1]}')
            opts.update({
                'format': 'bv*+ba/b',
                'format_sort': sort,
                'merge_output_format': 'mp4',
            })
        return opts


class Downloader:
    """รันงานดาวน์โหลดหนึ่งงาน แจ้งความคืบหน้าผ่าน on_update(job)"""

    def __init__(self, job, on_update):
        self.job = job
        self.on_update = on_update
        self._last_push = 0
        self._partials = set()

    def _push(self, force=False):
        now = time.monotonic()
        if force or now - self._last_push > 0.15:
            self._last_push = now
            self.on_update(self.job)

    def _progress_hook(self, d):
        job = self.job
        if job.cancel_event.is_set():
            raise Cancelled()
        info = d.get('info_dict') or {}
        if job.title == job.url and info.get('title'):
            job.title = info['title']
        if d.get('tmpfilename'):
            self._partials.add(d['tmpfilename'])
        if d['status'] == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate')
            job.downloaded = d.get('downloaded_bytes')
            job.total = total
            job.progress = (job.downloaded / total) if total and job.downloaded else job.progress
            job.speed = d.get('speed')
            job.eta = d.get('eta')
            if info.get('vcodec') not in (None, 'none') and info.get('acodec') == 'none':
                job.phase = 'Video'
            elif info.get('acodec') not in (None, 'none') and info.get('vcodec') == 'none':
                job.phase = 'Audio'
            else:
                job.phase = ''
            self._push()
        elif d['status'] == 'finished':
            job.progress = 1.0
            self._push(force=True)

    def _postprocessor_hook(self, d):
        if d['status'] == 'started':
            self.job.status = 'processing'
            self.job.phase = {'Merger': 'Merging', 'FFmpegExtractAudio': 'Converting to MP3'}.get(
                d.get('postprocessor'), 'Processing')
            self._push(force=True)

    def _post_hook(self, filepath):
        self.job.filepath = filepath

    def _download(self, opts):
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.add_progress_hook(self._progress_hook)
            ydl.add_postprocessor_hook(self._postprocessor_hook)
            ydl.add_post_hook(self._post_hook)
            info = ydl.extract_info(self.job.url, download=True)
            if info and self.job.title == self.job.url:
                self.job.title = info.get('title') or self.job.url
            if self.job.fmt == 'thumbnail' and info:
                thumbs = [t.get('filepath') for t in info.get('thumbnails') or [] if t.get('filepath')]
                self.job.filepath = thumbs[-1] if thumbs else None

    def _remove_partials(self):
        for path in self._partials:
            for p in (path, path + '.part', path + '.ytdl'):
                try:
                    if os.path.isfile(p) and (p.endswith('.part') or p.endswith('.ytdl')):
                        os.remove(p)
                except OSError:
                    pass

    def run(self):
        job = self.job
        job.status = 'downloading'
        self._push(force=True)
        opts = job.build_opts()
        try:
            try:
                self._download(opts)
            except yt_dlp.utils.DownloadError as e:
                if '403' not in str(e) or job.cancel_event.is_set():
                    raise
                # ลองใหม่ด้วย client อื่นของ YouTube (บางคลิปโดนบล็อกเฉพาะบาง client)
                job.phase = 'Got 403, retrying'
                job.progress = 0
                self._push(force=True)
                opts['extractor_args'] = {'youtube': {'player_client': ['tv', 'web_safari', 'mweb']}}
                self._download(opts)
            job.status = 'done'
            job.progress = 1.0
            job.phase = ''
        except Exception as e:
            if job.cancel_event.is_set() or isinstance(e, Cancelled):
                job.status = 'cancelled'
                self._remove_partials()
            else:
                job.status = 'error'
                job.error = clean_error(e)
        self._push(force=True)


class JobQueue:
    """คิวดาวน์โหลด โหลดทีละงานตามลำดับใน thread แยก

    on_update(job) ถูกเรียกจาก thread ดาวน์โหลด UI ต้องส่งต่อเข้า main thread เอง
    """

    def __init__(self, on_update):
        self.jobs = []
        self.on_update = on_update
        self._cond = threading.Condition()
        threading.Thread(target=self._worker, daemon=True).start()

    def add(self, job, front=False):
        with self._cond:
            if front:
                # ไปต่อหลังงานที่กำลังโหลดอยู่ แต่ก่อนงานที่รอคิว
                idx = next((i for i, j in enumerate(self.jobs) if j.status == 'queued'), len(self.jobs))
                self.jobs.insert(idx, job)
            else:
                self.jobs.append(job)
            self._cond.notify()
        self.on_update(job)

    def cancel(self, job):
        job.cancel_event.set()
        if job.status == 'queued':
            job.status = 'cancelled'
            self.on_update(job)

    def remove(self, job):
        with self._cond:
            if job in self.jobs and not job.active:
                self.jobs.remove(job)

    def clear_finished(self):
        with self._cond:
            self.jobs = [j for j in self.jobs if j.active]

    @property
    def pending_count(self):
        return sum(1 for j in self.jobs if j.active)

    def _next_job(self):
        with self._cond:
            while True:
                job = next((j for j in self.jobs if j.status == 'queued'), None)
                if job:
                    return job
                self._cond.wait()

    def _worker(self):
        while True:
            job = self._next_job()
            Downloader(job, self.on_update).run()
