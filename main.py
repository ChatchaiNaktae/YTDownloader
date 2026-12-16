"""Universal Downloader Pro - By Chai

จุดเริ่มต้นของแอป: เลือก yt-dlp ตัวที่จะใช้ก่อน แล้วค่อยเปิดหน้าต่าง
"""
import updater

# เลือก yt-dlp ตัวที่อัปเดตไว้ (ถ้ามี) ต้องทำก่อนส่วนไหนก็ตาม import yt_dlp
ENGINE_INFO = updater.activate()

from ui.app import App  # noqa: E402


if __name__ == '__main__':
    App(ENGINE_INFO).mainloop()
