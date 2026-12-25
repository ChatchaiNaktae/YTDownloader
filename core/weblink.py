"""รับลิงก์จากหน้าเว็บ ผ่าน ytdownloader:open?url=<ลิงก์>

ตัวติดตั้งลงทะเบียน ytdownloader: ไว้กับ Windows พอกดปุ่มบนเว็บ Windows จะเปิดแอปพร้อมลิงก์นี้
ถ้าแอปเปิดอยู่แล้ว จะส่งลิงก์ให้หน้าต่างเดิมผ่านไฟล์ แล้วตัวที่เพิ่งเปิดจะปิดไป

เว็บไหนก็เรียก ytdownloader: ได้ จึงรับแค่ลิงก์ http/https ของเว็บสาธารณะ
และแอปแค่เติมลิงก์ลงช่อง ไม่เริ่มดาวน์โหลดเอง
"""
import ctypes
import ipaddress
import os
import re
import time
from urllib.parse import parse_qs, urlsplit

from core.storage import APP_DIR

SCHEME = 'ytdownloader'
INBOX = os.path.join(APP_DIR, 'open-link.txt')
MUTEX_NAME = 'Local\\YTDownloader-By-Chai'
MAX_LENGTH = 2000
_mutex = None


def is_public_url(url):
    if not url or len(url) > MAX_LENGTH or not re.fullmatch(r'https?://[^\s\x00-\x1f\x7f]+', url, re.I):
        return False
    try:
        host = (urlsplit(url).hostname or '').rstrip('.')
    except ValueError:
        return False
    try:
        return ipaddress.ip_address(host).is_global
    except ValueError:
        pass
    # ชื่อในเครื่องหรือในวงแลน และ IP ที่เขียนแบบย่อ เช่น 127.1
    last = host.rpartition('.')[2]
    return '.' in host and not re.match(r'(\d|0x)', last) and last not in ('localhost', 'local', 'internal', 'lan')


def from_args(args):
    """คืนลิงก์จาก ytdownloader: ใน argument ของโปรแกรม หรือ None ถ้าไม่มีหรือไม่ปลอดภัย"""
    for arg in args:
        if arg.lower().startswith(SCHEME + ':'):
            try:
                url = parse_qs(urlsplit(arg).query).get('url', [''])[0].strip()
            except ValueError:
                return None
            return url if is_public_url(url) else None
    return None


def mark_running():
    """บอกให้รู้ว่ามีแอปเปิดอยู่ Windows จะล้างให้เองเมื่อแอปปิด"""
    global _mutex
    kernel32 = ctypes.windll.kernel32
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    _mutex = kernel32.CreateMutexW(None, False, MUTEX_NAME)


def _is_running():
    kernel32 = ctypes.windll.kernel32
    kernel32.OpenMutexW.restype = ctypes.c_void_p
    handle = kernel32.OpenMutexW(0x00100000, False, MUTEX_NAME)  # SYNCHRONIZE
    if handle:
        kernel32.CloseHandle(ctypes.c_void_p(handle))
    return bool(handle)


def take():
    """หยิบลิงก์ที่ตัวอื่นส่งมา คืน None ถ้าไม่มี"""
    mine = f'{INBOX}.{os.getpid()}'
    try:
        os.replace(INBOX, mine)  # หยิบได้แค่ตัวเดียว แม้เปิดหลายหน้าต่าง
        with open(mine, encoding='utf-8') as f:
            url = f.read()
        os.remove(mine)
    except (OSError, UnicodeDecodeError):
        return None
    return url if is_public_url(url) else None


def send_to_running(url, timeout=5):
    """ส่งลิงก์ให้แอปที่เปิดอยู่ คืน True ถ้าตัวนั้นรับไปแล้ว"""
    if not _is_running():
        return False
    tmp = f'{INBOX}.{os.getpid()}.tmp'
    try:
        os.makedirs(APP_DIR, exist_ok=True)
        with open(tmp, 'w', encoding='utf-8') as f:
            f.write(url)
        os.replace(tmp, INBOX)
    except OSError:
        return False
    # ให้หน้าต่างเดิมเด้งขึ้นมาข้างหน้าได้ (ปกติ Windows ไม่ยอม)
    ctypes.windll.user32.AllowSetForegroundWindow(-1)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not os.path.exists(INBOX):
            return True
        time.sleep(0.05)
    # ตัวเดิมไม่ตอบ เอาลิงก์คืนแล้วเปิดหน้าต่างใหม่แทน
    return take() is None
