"""สี ฟอนต์ และไอคอนของแอป (ทุกสีเป็นคู่ (Light, Dark) ตามแบบของ CustomTkinter)"""
import os

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont

ACCENT = ('#E53935', '#E53935')
ACCENT_HOVER = ('#C62828', '#C62828')
ACCENT_SOFT = ('#FDECEC', '#3A1D1D')

BG = ('#F4F4F6', '#111113')
SIDEBAR = ('#FFFFFF', '#18181B')
CARD = ('#FFFFFF', '#1C1C20')
BORDER = ('#E4E4E7', '#2A2A30')
INPUT = ('#F4F4F5', '#26262B')
SECONDARY = ('#E7E7EA', '#26262B')
SECONDARY_HOVER = ('#DCDCE0', '#2E2E35')
HOVER = ('#EDEDF0', '#2C2C32')
TEXT = ('#18181B', '#F4F4F5')
MUTED = ('#71717A', '#A1A1AA')
SUCCESS = ('#16A34A', '#22C55E')
ERROR = ('#DC2626', '#F87171')
WARNING = ('#D97706', '#FBBF24')
WHITE = ('#FFFFFF', '#FFFFFF')

FONT_FAMILY = 'Segoe UI'

# รหัสไอคอนจากฟอนต์ Segoe Fluent Icons / Segoe MDL2 Assets ที่มากับ Windows
ICONS = {
    'download': '\uE896', 'queue': '\uE8FD', 'history': '\uE81C', 'settings': '\uE713',
    'paste': '\uE77F', 'folder': '\uE838', 'cancel': '\uE711', 'delete': '\uE74D',
    'open': '\uE8A7', 'link': '\uE71B', 'video': '\uE714', 'music': '\uE8D6',
    'image': '\uEB9F', 'check': '\uE73E', 'error': '\uEA39', 'refresh': '\uE72C',
    'add': '\uE710', 'play': '\uE768', 'clear': '\uE894', 'sync': '\uE895',
}

_fonts = {}
_icons = {}


def font(size=13, weight='normal'):
    key = (size, weight)
    if key not in _fonts:
        _fonts[key] = ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)
    return _fonts[key]


def apply():
    """ปรับธีมของ CustomTkinter ให้เป็นสีแดง ต้องเรียกก่อนสร้าง widget ใด ๆ"""
    ctk.set_default_color_theme('blue')
    t = ctk.ThemeManager.theme
    t['CTkFont']['family'] = FONT_FAMILY
    t['CTkButton'].update(fg_color=list(ACCENT), hover_color=list(ACCENT_HOVER), corner_radius=8)
    t['CTkProgressBar'].update(progress_color=list(ACCENT), fg_color=list(INPUT))
    t['CTkSwitch'].update(progress_color=list(ACCENT))
    t['CTkCheckBox'].update(fg_color=list(ACCENT), hover_color=list(ACCENT_HOVER))
    t['CTkRadioButton'].update(fg_color=list(ACCENT), hover_color=list(ACCENT_HOVER))
    t['CTkSegmentedButton'].update(
        selected_color=list(ACCENT), selected_hover_color=list(ACCENT_HOVER),
        fg_color=list(INPUT), unselected_color=list(INPUT), unselected_hover_color=list(HOVER),
        text_color=list(TEXT))
    t['CTkOptionMenu'].update(
        fg_color=list(INPUT), button_color=list(INPUT), button_hover_color=list(HOVER),
        text_color=list(TEXT), corner_radius=8)
    t['CTkEntry'].update(fg_color=list(INPUT), border_color=list(BORDER), text_color=list(TEXT), corner_radius=8)
    t['CTkScrollbar'].update(button_color=list(BORDER), button_hover_color=list(MUTED))
    t['CTkLabel'].update(text_color=list(TEXT))


def _icon_font_path():
    fonts = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
    for name in ('SegoeIcons.ttf', 'segmdl2.ttf'):
        path = os.path.join(fonts, name)
        if os.path.isfile(path):
            return path
    return None


def _render(glyph, px, color):
    img = Image.new('RGBA', (px, px), (0, 0, 0, 0))
    path = _icon_font_path()
    if path:
        f = ImageFont.truetype(path, int(px * 0.8))
        ImageDraw.Draw(img).text((px / 2, px / 2), glyph, font=f, fill=color, anchor='mm')
    return img


def icon(name, size=18, color=TEXT):
    """ไอคอนเป็น CTkImage สลับสีตามธีมให้เอง"""
    key = (name, size, tuple(color))
    if key not in _icons:
        glyph = ICONS[name]
        px = size * 2  # วาดใหญ่ 2 เท่าให้คมบนจอ DPI สูง
        _icons[key] = ctk.CTkImage(light_image=_render(glyph, px, color[0]),
                                   dark_image=_render(glyph, px, color[1]), size=(size, size))
    return _icons[key]


def rounded(img, size, radius=12):
    """ครอปรูปให้เต็มกรอบ size แล้วทำมุมโค้ง"""
    w, h = size
    src_ratio = img.width / img.height
    if src_ratio > w / h:
        new_w = int(img.height * w / h)
        left = (img.width - new_w) // 2
        img = img.crop((left, 0, left + new_w, img.height))
    else:
        new_h = int(img.width * h / w)
        top = (img.height - new_h) // 2
        img = img.crop((0, top, img.width, top + new_h))
    scale = 2
    img = img.convert('RGBA').resize((w * scale, h * scale), Image.LANCZOS)
    mask = Image.new('L', img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius * scale, fill=255)
    img.putalpha(mask)
    return ctk.CTkImage(light_image=img, dark_image=img, size=size)


def card(master, **kw):
    kw.setdefault('fg_color', CARD)
    kw.setdefault('corner_radius', 14)
    kw.setdefault('border_width', 1)
    kw.setdefault('border_color', BORDER)
    return ctk.CTkFrame(master, **kw)


def secondary_button(master, text='', icon_name=None, **kw):
    kw.setdefault('fg_color', SECONDARY)
    kw.setdefault('hover_color', SECONDARY_HOVER)
    kw.setdefault('text_color', TEXT)
    kw.setdefault('height', 36)
    kw.setdefault('font', font(13))
    if icon_name:
        kw['image'] = icon(icon_name, 16)
        kw.setdefault('compound', 'left')
    return ctk.CTkButton(master, text=text, **kw)


def icon_button(master, icon_name, command, color=MUTED, **kw):
    kw.setdefault('fg_color', 'transparent')
    kw.setdefault('hover_color', HOVER)
    kw.setdefault('width', 34)
    kw.setdefault('height', 34)
    return ctk.CTkButton(master, text='', image=icon(icon_name, 16, color), command=command, **kw)


def page_header(master, title, subtitle):
    frame = ctk.CTkFrame(master, fg_color='transparent')
    ctk.CTkLabel(frame, text=title, font=font(26, 'bold'), anchor='w').pack(anchor='w')
    sub = ctk.CTkLabel(frame, text=subtitle, font=font(13), text_color=MUTED, anchor='w')
    sub.pack(anchor='w')
    frame.subtitle = sub
    return frame


def shorten(text, limit):
    return text if len(text) <= limit else text[:limit - 1].rstrip() + '…'
