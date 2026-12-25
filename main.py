"""Universal Downloader Pro - By Chai

จุดเริ่มต้นของแอป: เลือก yt-dlp ตัวที่จะใช้ก่อน แล้วค่อยเปิดหน้าต่าง
"""
import sys

from core import weblink

# กดมาจากหน้าเว็บตอนที่แอปเปิดอยู่แล้ว: ส่งลิงก์ให้หน้าต่างเดิมแล้วจบ
LINK = weblink.from_args(sys.argv[1:])
if __name__ == '__main__':
    if LINK and weblink.send_to_running(LINK):
        sys.exit()
    weblink.mark_running()

import updater  # noqa: E402

# เลือก yt-dlp ตัวที่อัปเดตไว้ (ถ้ามี) ต้องทำก่อนส่วนไหนก็ตาม import yt_dlp
ENGINE_INFO = updater.activate()

from ui.app import App  # noqa: E402


if __name__ == '__main__':
    App(ENGINE_INFO, LINK).mainloop()
