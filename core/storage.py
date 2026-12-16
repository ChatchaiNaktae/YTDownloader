"""เก็บการตั้งค่าและประวัติการดาวน์โหลดเป็นไฟล์ JSON ที่ %LOCALAPPDATA%\\YTDownloader"""
import json
import os
import sys
import threading
import time

APP_DIR = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'YTDownloader')
SETTINGS_FILE = os.path.join(APP_DIR, 'settings.json')
HISTORY_FILE = os.path.join(APP_DIR, 'history.json')
HISTORY_LIMIT = 200


def resource_path(relative_path):
    """หา path ของไฟล์ที่แนบมากับแอป ใช้ได้ทั้งตอนรันจากโค้ดและจาก .exe ของ PyInstaller"""
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, relative_path)


def default_download_dir():
    path = os.path.join(os.path.expanduser('~'), 'Downloads')
    return path if os.path.isdir(path) else os.path.expanduser('~')


def _read_json(path, default):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def _write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


class Settings:
    DEFAULTS = {
        'theme': 'Dark',            # Dark / Light / System
        'folder': None,             # None = โฟลเดอร์ Downloads
        'format': 'mp4',            # mp4 / mp3 / thumbnail
        'video_quality': 'Best',    # Best / 2160p / 1440p / 1080p / 720p / 480p / 360p
        'audio_quality': '192',     # 128 / 192 / 320
        'clipboard': True,          # เจอลิงก์ใน clipboard แล้วใส่ให้เอง
    }

    def __init__(self):
        self.data = dict(self.DEFAULTS)
        self.data.update(_read_json(SETTINGS_FILE, {}))
        if not self.data.get('folder') or not os.path.isdir(self.data['folder']):
            self.data['folder'] = default_download_dir()

    def __getitem__(self, key):
        return self.data[key]

    def set(self, key, value):
        self.data[key] = value
        try:
            _write_json(SETTINGS_FILE, self.data)
        except OSError:
            pass


class History:
    def __init__(self):
        self.items = _read_json(HISTORY_FILE, [])
        if not isinstance(self.items, list):
            self.items = []
        self._lock = threading.Lock()

    def _save(self):
        try:
            _write_json(HISTORY_FILE, self.items)
        except OSError:
            pass

    def add(self, title, path, fmt, quality, url):
        with self._lock:
            self.items.insert(0, {
                'title': title, 'path': path, 'format': fmt, 'quality': quality,
                'url': url, 'time': time.time(),
            })
            del self.items[HISTORY_LIMIT:]
            self._save()

    def remove(self, item):
        with self._lock:
            if item in self.items:
                self.items.remove(item)
                self._save()

    def clear(self):
        with self._lock:
            self.items = []
            self._save()
