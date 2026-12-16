"""ตัวอัปเดต yt-dlp ในแอป

YouTube เปลี่ยนระบบป้องกันบ่อย ทีม yt-dlp ก็ออกเวอร์ชันใหม่มาแก้ตาม
แต่ yt-dlp ที่ฝังอยู่ใน .exe จะเก่าลงเรื่อย ๆ โมดูลนี้จึงโหลด yt-dlp ตัวใหม่จาก PyPI
(แหล่งทางการ) มาเก็บไว้ที่ %LOCALAPPDATA%\\YTDownloader\\engine แล้วให้แอปใช้ตัวนั้นแทน

วิธีใช้: เรียก activate() ก่อน `import yt_dlp` เสมอ
"""
import hashlib
import importlib.metadata
import io
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

APP_DIR = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'YTDownloader')
ENGINE_DIR = os.path.join(APP_DIR, 'engine')
STATE_FILE = os.path.join(ENGINE_DIR, 'state.json')

PYPI_LATEST = 'https://pypi.org/pypi/{}/json'
PYPI_VERSION = 'https://pypi.org/pypi/{}/{}/json'
TIMEOUT = 30


def parse_version(version):
    """'2026.12.12' -> (2026, 12, 12) ใช้เทียบว่าเวอร์ชันไหนใหม่กว่า"""
    return tuple(int(x) for x in re.findall(r'\d+', version or ''))


def _load_state():
    try:
        with open(STATE_FILE, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def _save_state(state):
    os.makedirs(ENGINE_DIR, exist_ok=True)
    tmp = STATE_FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(state, f)
    os.replace(tmp, STATE_FILE)


def _purge_modules():
    for name in list(sys.modules):
        if name.split('.')[0] in ('yt_dlp', 'yt_dlp_ejs'):
            del sys.modules[name]


def _cleanup(keep):
    """ลบ engine เวอร์ชันเก่าที่ไม่ได้ใช้แล้ว"""
    try:
        for name in os.listdir(ENGINE_DIR):
            path = os.path.join(ENGINE_DIR, name)
            if os.path.isdir(path) and name != keep:
                shutil.rmtree(path, ignore_errors=True)
    except OSError:
        pass


def bundled_version():
    """เวอร์ชัน yt-dlp ที่ติดมากับแอป (ใน .exe หรือที่ pip ติดตั้งไว้)"""
    try:
        return importlib.metadata.version('yt-dlp')
    except Exception:
        return None


def activate():
    """เลือกว่าจะใช้ yt-dlp ตัวไหน ต้องเรียกก่อน `import yt_dlp`

    ใช้ตัวที่อัปเดตไว้ ถ้ามันใหม่กว่าตัวที่ติดมากับแอปและ import ได้
    ถ้า import ไม่ผ่าน จะกลับไปใช้ตัวที่ติดมากับแอปและจำไว้ว่าเวอร์ชันนั้นเสีย
    """
    info = {'bundled': bundled_version(), 'engine': None, 'error': None}
    state = _load_state()
    version = state.get('current')
    if not version or version == state.get('bad'):
        _cleanup(keep=None)
        return info

    path = os.path.join(ENGINE_DIR, version)
    newer = not info['bundled'] or parse_version(version) > parse_version(info['bundled'])
    if not newer or not os.path.isdir(os.path.join(path, 'yt_dlp')):
        # ตัวที่ติดมากับแอปใหม่กว่าแล้ว (เช่น build .exe ใหม่) ไม่ต้องใช้ engine เก่า
        state.pop('current', None)
        _save_state(state)
        _cleanup(keep=None)
        return info

    sys.path.insert(0, path)
    try:
        import yt_dlp  # noqa: F401
        info['engine'] = version
        _cleanup(keep=version)
    except Exception as e:
        sys.path.remove(path)
        _purge_modules()
        state['bad'] = version
        state.pop('current', None)
        _save_state(state)
        info['error'] = f'{type(e).__name__}: {e}'
    return info


def _get_json(url):
    import requests
    r = requests.get(url, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def latest_version():
    return _get_json(PYPI_LATEST.format('yt-dlp'))['info']['version']


def _install_wheel(release, dest):
    """โหลดไฟล์ wheel จาก PyPI ตรวจ SHA-256 แล้วแตกไฟล์ลง dest"""
    import requests
    wheel = next((u for u in release['urls']
                  if u['packagetype'] == 'bdist_wheel' and u['filename'].endswith('-none-any.whl')), None)
    if not wheel:
        raise RuntimeError(f"No universal wheel for {release['info']['name']} {release['info']['version']}")
    r = requests.get(wheel['url'], timeout=TIMEOUT)
    r.raise_for_status()
    if hashlib.sha256(r.content).hexdigest() != wheel['digests']['sha256']:
        raise RuntimeError(f"Checksum mismatch for {wheel['filename']}")
    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
        zf.extractall(dest)


def _ejs_version(release):
    """หาเวอร์ชัน yt-dlp-ejs (ตัวแก้ JS challenge) ที่ yt-dlp เวอร์ชันนี้ต้องการ"""
    for req in release['info'].get('requires_dist') or []:
        if req.lower().startswith('yt-dlp-ejs'):
            m = re.search(r'==\s*([\w.]+)', req)
            return m.group(1) if m else _get_json(PYPI_LATEST.format('yt-dlp-ejs'))['info']['version']
    return None


def install(version):
    """โหลด yt-dlp (และ yt-dlp-ejs ที่คู่กัน) เวอร์ชันที่ระบุมาเก็บไว้ ใช้ได้หลังเปิดแอปใหม่"""
    release = _get_json(PYPI_VERSION.format('yt-dlp', version))
    target = os.path.join(ENGINE_DIR, version)
    tmp = target + '.tmp'
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    try:
        _install_wheel(release, tmp)
        ejs = _ejs_version(release)
        if ejs:
            _install_wheel(_get_json(PYPI_VERSION.format('yt-dlp-ejs', ejs)), tmp)
        shutil.rmtree(target, ignore_errors=True)
        os.replace(tmp, target)
    except Exception:
        shutil.rmtree(tmp, ignore_errors=True)
        raise

    state = _load_state()
    state['current'] = version
    if state.get('bad') == version:
        state.pop('bad')
    _save_state(state)


def check_and_install(running_version, auto=True):
    """เช็คเวอร์ชันล่าสุดแล้วติดตั้งถ้าใหม่กว่า

    คืนค่า (status, version) โดย status เป็น 'uptodate', 'ready' (โหลดไว้แล้ว รอเปิดแอปใหม่),
    'installed' หรือ 'skipped' (ตัวนี้เคยพัง การเช็คอัตโนมัติจะข้ามไป)
    """
    latest = latest_version()
    if parse_version(latest) <= parse_version(running_version):
        return 'uptodate', latest
    state = _load_state()
    if auto and state.get('bad') == latest:
        return 'skipped', latest
    if state.get('current') == latest and os.path.isdir(os.path.join(ENGINE_DIR, latest, 'yt_dlp')):
        return 'ready', latest
    install(latest)
    return 'installed', latest


def restart_app():
    """เปิดแอปขึ้นมาใหม่ (ผู้เรียกต้องปิดหน้าต่างเดิมเอง)"""
    env = dict(os.environ)
    # ให้ .exe แบบ onefile แตกไฟล์ใหม่ ไม่ใช้โฟลเดอร์ชั่วคราวของตัวเดิมที่กำลังจะปิด
    env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
    if getattr(sys, 'frozen', False):
        args = [sys.executable]
    else:
        args = [sys.executable, os.path.abspath(sys.argv[0])]
    subprocess.Popen(args, env=env, close_fds=True)
