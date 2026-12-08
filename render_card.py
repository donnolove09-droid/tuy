# -*- coding: utf-8 -*-
"""ASN CHECKER - render account result as a PNG card (skin grid, like the app UI)."""
import os
import io
import re
import time
import hashlib
import threading
from concurrent.futures import ThreadPoolExecutor

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

BASE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(BASE, "assets", "fonts")
CACHE_DIR = os.environ.get("CACHE_DIR") or os.path.join(BASE, "cache")
os.makedirs(CACHE_DIR, exist_ok=True)

W = 1080
MAX_TILES = 48
COLS = 8

# colors
BG = (8, 10, 14)
CARD = (17, 20, 27)
CARD2 = (23, 26, 34)
RED = (229, 46, 62)
RED_D = (150, 20, 33)
PINK = (255, 84, 145)
WHITE = (238, 241, 246)
GRAY = (137, 145, 160)
DIM = (86, 94, 108)
GREEN = (70, 214, 138)
GOLD = (255, 196, 78)
CYAN = (86, 214, 255)

GRADE_COLORS = {
    "SSS+": (255, 214, 102),
    "SSS": (255, 196, 78),
    "SS+": (255, 108, 196),
    "SS": (255, 84, 145),
    "SSM": (180, 130, 255),
    "S+": (86, 214, 255),
    "S": (108, 168, 255),
    "Special": (255, 140, 90),
    "Tuyệt Sắc": (255, 160, 220),
    "Hữu hạn": (200, 170, 120),
    "A": (120, 200, 140),
    "Anime": (140, 190, 255),
}

_font_lock = threading.Lock()
_fonts = {}


def F(size, bold=False):
    key = (size, bold)
    with _font_lock:
        if key in _fonts:
            return _fonts[key]
        path = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
        try:
            f = ImageFont.truetype(path, size)
        except Exception:
            f = ImageFont.load_default()
        _fonts[key] = f
        return f


# ─────────────────────────── http / image cache ────────────────────────────
_session = requests.Session()
_session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "image/avif,image/webp,image/png,image/jpeg,*/*;q=0.8",
    "Referer": "https://lienquan.garena.vn/",
})
try:
    import urllib3
    urllib3.disable_warnings()
except Exception:
    pass


def _cache_path(url):
    h = hashlib.md5(url.encode("utf-8")).hexdigest()[:20]
    ext = ".png" if url.lower().endswith(".png") else ".jpg"
    return os.path.join(CACHE_DIR, h + ext)


def fetch_image(url, timeout=9):
    """Download and cache an image; returns PIL.Image or None."""
    if not url:
        return None
    path = _cache_path(url)
    try:
        if os.path.exists(path) and os.path.getsize(path) > 800:
            return Image.open(path).convert("RGBA")
    except Exception:
        pass
    for attempt in range(2):
        try:
            r = _session.get(url, timeout=timeout, verify=False)
            if r.status_code == 200 and len(r.content) > 800:
                with open(path, "wb") as fh:
                    fh.write(r.content)
                return Image.open(io.BytesIO(r.content)).convert("RGBA")
        except Exception:
            time.sleep(0.4 + attempt * 0.6)
    return None


def fetch_many(urls, workers=12):
    urls = list(dict.fromkeys([u for u in urls if u]))
    if not urls:
        return {}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        res = list(ex.map(fetch_image, urls))
    return dict(zip(urls, res))


# ───────────────────────────── drawing helpers ─────────────────────────────
def rounded(draw, box, r, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def text_w(draw, txt, font):
    b = draw.textbbox((0, 0), txt, font=font)
    return b[2] - b[0]


def ellipsize(draw, txt, font, max_w):
    if text_w(draw, txt, font) <= max_w:
        return txt
    while txt and text_w(draw, txt + "…", font) > max_w:
        txt = txt[:-1]
    return (txt + "…") if txt else ""


def cover(img, size):
    """Resize+crop to fill size (like CSS object-fit: cover)."""
    w, h = size
    if not img:
        return None
    src = img.copy()
    src_w, src_h = src.size
    scale = max(w / src_w, h / src_h)
    nw, nh = max(1, int(src_w * scale)), max(1, int(src_h * scale))
    src = src.resize((nw, nh), Image.LANCZOS)
    left = (nw - w) // 2
    top = int((nh - h) * 0.18)
    return src.crop((left, top, left + w, top + h))


def circular(img, size, border=None, bw=3):
    d = int(size)
    out = Image.new("RGBA", (d, d), (0, 0, 0, 0))
    im = cover(img, (d, d)) if img else Image.new("RGBA", (d, d), (40, 44, 54, 255))
    mask = Image.new("L", (d * 4, d * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, d * 4 - 1, d * 4 - 1), fill=255)
    mask = mask.resize((d, d), Image.LANCZOS)
    out.paste(im, (0, 0), mask)
    if border:
        dd = ImageDraw.Draw(out)
        dd.ellipse((bw // 2, bw // 2, d - bw // 2 - 1, d - bw // 2 - 1), outline=border, width=bw)
    return out


def rrect_image(img, size, radius):
    w, h = size
    im = cover(img, (w, h)) if img else Image.new("RGBA", (w, h), (26, 30, 38, 255))
    mask = Image.new("L", (w * 2, h * 2), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), radius=radius * 2, fill=255)
    mask = mask.resize((w, h), Image.LANCZOS)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


def vgradient(size, c1, c2):
    w, h = size
    base = Image.new("RGB", (1, h))
    d = ImageDraw.Draw(base)
    for y in range(h):
        t = y / max(1, h - 1)
        d.point((0, y), tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)))
    return base.resize((w, h))


def hgradient(size, c1, c2, c1_alpha=255):
    w, h = size
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for x in range(w):
        t = x / max(1, w - 1)
        a = int(c1_alpha * (1 - t) ** 1.4)
        d.line([(x, 0), (x, h)], fill=(c1[0], c1[1], c1[2], a))
    return img


# ─────────────────────────────── main render ───────────────────────────────
def _fmt(v, dash="—"):
    if v in (None, "", 0, "0"):
        return dash
    return str(v)


def render_card(hit: dict, index: int = 0, title: str = "ASN CHECKER") -> bytes:
    """Render one HIT result dict into JPEG bytes."""
    sk = hit.get("aov_skins") or {}
    items = [it for it in (sk.get("items") or []) if it.get("img") or it.get("avatar")]
    order = {"SSS+": 0, "SSS": 1, "SS+": 2, "SS": 3, "SSM": 4, "S+": 5, "S": 6,
             "Special": 7, "Tuyệt Sắc": 8, "Hữu hạn": 9, "A": 10}
    items.sort(key=lambda it: (order.get(it.get("grade") or "", 20), -(len(it.get("name") or ""))))
    shown = items[:MAX_TILES]
    rest = max(0, len(items) - len(shown))

    hero = shown[0] if shown else None
    urls = []
    for it in shown:
        urls.append(it.get("avatar") or it.get("img"))
    if hero:
        urls.append(hero.get("img"))
    imgs = fetch_many(urls)

    # ---------- block heights ----------
    HDR_H = 74
    HERO_H = 430
    STRIP_H = 132
    BAR_H = 54
    MARGIN, GAP = 18, 8
    TILE_W = (W - 2 * MARGIN - (COLS - 1) * GAP) // COLS
    TILE_IMG_H, TILE_NAME_H = TILE_W, 46
    rows = (len(shown) + COLS - 1) // COLS if shown else 1
    GRID_H = rows * (TILE_IMG_H + TILE_NAME_H + GAP)
    FOOT_H = 76
    if rest:
        FOOT_H += 34
    H = HDR_H + HERO_H + STRIP_H + BAR_H + GRID_H + FOOT_H + 30

    card = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(card)

    # subtle red glow top-right
    glow = Image.new("RGBA", (W, 520), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((W - 620, -320, W + 220, 340), fill=(140, 20, 30, 90))
    glow = glow.filter(ImageFilter.GaussianBlur(150))
    card.paste(Image.alpha_composite(card.crop((0, 0, W, 520)).convert("RGBA"), glow).convert("RGB"), (0, 0))

    # ---------- header ----------
    d.rectangle((0, 0, W, HDR_H), fill=(12, 14, 19))
    d.rectangle((0, HDR_H - 2, W, HDR_H), fill=(46, 16, 22))
    d.rectangle((0, 0, 8, HDR_H), fill=RED)
    d.text((28, 20), title.upper(), font=F(30, True), fill=WHITE)
    d.text((28 + text_w(d, title.upper(), F(30, True)) + 16, 28), "LIÊN QUÂN · FULL INFO",
           font=F(16, True), fill=RED)
    tag = f"MS:{index:04d}" if index else "LIVE"
    d.rounded_rectangle((W - 190, 18, W - 28, 56), radius=10, fill=(30, 12, 16), outline=(80, 26, 34))
    d.text((W - 190 + (162 - text_w(d, tag, F(20, True))) // 2, 27), tag, font=F(20, True), fill=RED)

    # ---------- hero ----------
    y0 = HDR_H
    hero_box = (0, y0, W, y0 + HERO_H)
    d.rectangle(hero_box, fill=(13, 15, 21))
    hero_img = fetch_image(hero.get("img")) if hero else None
    if hero_img:
        art = cover(hero_img, (W, HERO_H))
        art = Image.blend(art, Image.new("RGBA", art.size, (10, 10, 14, 255)), 0.42)
        card.paste(art.convert("RGB"), (0, y0))
    fade = hgradient((int(W * 0.72), HERO_H), (10, 12, 17), (10, 12, 17), 254)
    card.paste(fade, (0, y0), fade)
    d.rectangle((0, y0 + HERO_H - 3, W, y0 + HERO_H), fill=(58, 20, 26))

    av_url = hit.get("avatar") or (hero.get("avatar") if hero else "")
    avatar = fetch_image(av_url) if av_url else None
    AV = 132
    ax, ay = 40, y0 + 34
    av = circular(avatar, AV, border=RED, bw=4)
    card.paste(av, (ax, ay), av)
    lv = hit.get("aov_level") or 0
    if lv:
        bw_, bh_ = 52, 28
        bx, by = ax + 4, ay + AV - 16
        d.rounded_rectangle((bx, by, bx + bw_, by + bh_), radius=14, fill=(190, 26, 40))
        d.text((bx + (bw_ - text_w(d, str(lv), F(17, True))) // 2, by + 4), str(lv),
               font=F(17, True), fill=WHITE)

    nick = hit.get("nickname") or hit.get("aov_name") or "Unknown"
    tx = ax + AV + 26
    d.text((tx, ay + 2), ellipsize(d, nick, F(46, True), W - tx - 60), font=F(46, True), fill=WHITE)
    rank = hit.get("aov_rank") or ""
    if rank:
        st = hit.get("aov_rank_stars") or 0
        rlbl = f"{rank}" + (f"  ·  {st} ★" if st else "")
        d.text((tx, ay + 62), rlbl, font=F(26, True), fill=GOLD)
    name_lq = hit.get("aov_name") or ""
    sub = []
    if name_lq and name_lq != nick:
        sub.append(name_lq)
    if hit.get("aov_server"):
        sub.append(str(hit["aov_server"]))
    if sub:
        d.text((tx, ay + 100), ellipsize(d, "  ·  ".join(sub), F(20), W - tx - 60),
               font=F(20), fill=GRAY)

    # stats row
    sy = y0 + 210
    stats = [
        ("TRẬN", _fmt(hit.get("aov_matches"), "0")),
        ("TỶ LỆ THẮNG", (f"{float(hit['aov_win_rate']):.1f}%" if hit.get("aov_win_rate") else "—")),
        ("UY TÍN", _fmt(hit.get("aov_reputation"))),
        ("TƯỚNG", _fmt(sk.get("total_champs"), "0")),
    ]
    colw = 176
    for i, (k, v) in enumerate(stats):
        x = 40 + i * (colw + 12)
        d.rounded_rectangle((x, sy, x + colw, sy + 84), radius=12, fill=(20, 23, 31), outline=(38, 42, 52))
        d.text((x + 14, sy + 12), k, font=F(15, True), fill=DIM)
        d.text((x + 14, sy + 36), str(v), font=F(30, True), fill=WHITE)

    # big number = owned skins
    total_sk = sk.get("total_skins") or 0
    bnum = str(total_sk)
    d.text((40, sy + 100), bnum, font=F(56, True), fill=PINK)
    d.text((40 + text_w(d, bnum, F(56, True)) + 12, sy + 128), "SKIN", font=F(20, True), fill=PINK)

    # grade chips (right side of stats)
    chips = [("SSS", sk.get("sss") or 0), ("SS", sk.get("ss") or 0),
             ("S+", sk.get("s_plus") or 0), ("ANIME", sk.get("anime") or 0)]
    cx = W - 40 - 150 * 2 - 10
    for i, (lbl, val) in enumerate(chips):
        x = cx + (i % 2) * 160
        y = sy + (i // 2) * 58
        d.rounded_rectangle((x, y, x + 150, y + 48), radius=10, fill=(20, 23, 31), outline=(40, 44, 54))
        d.text((x + 12, y + 12), lbl, font=F(18, True), fill=GRADE_COLORS.get(lbl.title() if lbl != "S+" else "S+", GRAY))
        vs = str(int(val))
        d.text((x + 150 - 12 - text_w(d, vs, F(24, True)), y + 8), vs, font=F(24, True), fill=WHITE)

    # ---------- info strip ----------
    y1 = y0 + HERO_H
    d.rectangle((0, y1, W, y1 + STRIP_H), fill=(12, 14, 20))
    tel = hit.get("email_verified")
    mail = hit.get("masked_email") or ("Yes" if tel else "No")
    phone = (hit.get("aov_prefill_mobile") or hit.get("masked_phone")
             or hit.get("fcmobile_prefill_mobile") or "")
    bound = "Yes" if (phone or hit.get("mobile_bound")) else "No"
    fb = hit.get("fb_linked") or "No"
    ban = hit.get("aov_banned") or "NO"
    rows2 = [
        ("UID", _fmt(hit.get("uid"))),
        ("SERVER", _fmt(hit.get("aov_server") or hit.get("uac") or hit.get("region"))),
        ("MAIL", str(mail)[:26]),
        ("SĐT", f"{bound}{(' · ' + phone) if phone else ''}"[:28]),
        ("FACEBOOK", str(fb)[:18]),
        ("REG", _fmt(hit.get("aov_reg_time"))[:20]),
    ]
    for i, (k, v) in enumerate(rows2):
        x = 40 + (i % 3) * 340
        y = y1 + 22 + (i // 3) * 56
        d.text((x, y), k, font=F(15, True), fill=DIM)
        d.text((x, y + 20), str(v), font=F(21, True),
               fill=(RED if (k == "SERVER" and ban.upper() == "YES") else WHITE))
    if ban.upper() == "YES":
        d.rounded_rectangle((W - 168, y1 + 24, W - 40, y1 + 66), radius=10, fill=(60, 12, 16), outline=(150, 30, 40))
        d.text((W - 168 + 16, y1 + 33), "BANNED", font=F(21, True), fill=(255, 120, 130))

    # ---------- grid bar ----------
    y2 = y1 + STRIP_H
    d.rectangle((0, y2, W, y2 + BAR_H), fill=(16, 18, 25))
    d.rectangle((24, y2 + 16, 30, y2 + 38), fill=RED)
    d.text((44, y2 + 14), f"TRANG PHỤC  ({len(items)})", font=F(21, True), fill=WHITE)
    d.text((W - 340, y2 + 18), "sắp theo độ hiếm", font=F(16), fill=DIM)

    # ---------- tiles ----------
    gy = y2 + BAR_H + 6
    if not shown:
        d.text((40, gy + 30), "Không có dữ liệu trang phục / không đọc được inventory.",
               font=F(24), fill=GRAY)
    for i, it in enumerate(shown):
        col, row = i % COLS, i // COLS
        x = MARGIN + col * (TILE_W + GAP)
        y = gy + row * (TILE_IMG_H + TILE_NAME_H + GAP)
        d.rounded_rectangle((x, y, x + TILE_W, y + TILE_IMG_H + TILE_NAME_H), radius=12,
                            fill=CARD, outline=(36, 40, 50))
        src = imgs.get(it.get("avatar") or it.get("img"))
        tile = rrect_image(src, (TILE_W - 8, TILE_IMG_H - 8), 9)
        card.paste(tile, (x + 4, y + 4), tile)
        g = it.get("grade") or ""
        if g:
            col_g = GRADE_COLORS.get(g, (120, 200, 140))
            gl = g if len(g) <= 5 else g[:5]
            gw = text_w(d, gl, F(14, True)) + 14
            d.rounded_rectangle((x + 6, y + 6, x + 6 + gw, y + 26), radius=6, fill=(0, 0, 0))
            d.rounded_rectangle((x + 6, y + 6, x + 6 + gw, y + 26), radius=6, outline=col_g)
            d.text((x + 13, y + 9), gl, font=F(14, True), fill=col_g)
        nm = (it.get("name") or "")
        hero_name = (it.get("hero") or "").strip()
        d.text((x + 8, y + TILE_IMG_H + 2), ellipsize(d, nm, F(13), TILE_W - 16), font=F(13), fill=WHITE)
        d.text((x + 8, y + TILE_IMG_H + 22), ellipsize(d, hero_name, F(12), TILE_W - 16), font=F(12), fill=DIM)

    # ---------- footer ----------
    fy = gy + GRID_H + 8
    d.rectangle((0, fy, W, H), fill=(11, 13, 18))
    d.rectangle((0, fy, W, fy + 2), fill=(46, 16, 22))
    line = []
    if sk.get("sss"):
        line.append(f"SSS {sk['sss']}")
    if sk.get("ss"):
        line.append(f"SS {sk['ss']}")
    if sk.get("s_plus"):
        line.append(f"S+ {sk['s_plus']}")
    if sk.get("anime"):
        line.append(f"ANIME {sk['anime']}")
    d.text((28, fy + 22), "  ·  ".join(line) or "—", font=F(20, True), fill=GOLD)
    if rest:
        d.text((28, fy + 50), f"+{rest} trang phục khác", font=F(16), fill=GRAY)
    stamp = hit.get("account") or ""
    d.text((W - 28 - text_w(d, stamp[:34], F(15)), fy + 26), stamp[:34], font=F(15), fill=DIM)
    d.text((W - 28 - text_w(d, "@asn_checker_bot", F(15)), fy + 48), "@asn_checker_bot",
           font=F(15), fill=DIM)

    # ---------- output ----------
    out = io.BytesIO()
    card.convert("RGB").save(out, "JPEG", quality=87, optimize=True, progressive=True)
    data = out.getvalue()
    if len(data) > 8_000_000:  # keep under telegram photo limits
        out = io.BytesIO()
        card.convert("RGB").resize((int(W * 0.85), int(H * 0.85)), Image.LANCZOS).save(
            out, "JPEG", quality=82, optimize=True)
        data = out.getvalue()
    return data


def render_text(hit: dict) -> str:
    """Plain-text summary in the old aov.txt style (kept for /txt export)."""
    sk = hit.get("aov_skins") or {}
    L = []
    L.append(f"ACC   : {hit.get('account')}:{hit.get('password')}")
    L.append(f"UID   : {hit.get('uid')}")
    L.append(f"TÊN   : {hit.get('nickname') or hit.get('aov_name') or '-'}")
    L.append(f"LEVEL : {hit.get('aov_level')}")
    L.append(f"RANK  : {hit.get('aov_rank')}")
    L.append(f"SERVER: {hit.get('aov_server')}")
    L.append(f"TRẬN  : {hit.get('aov_matches')}   TỶ LỆ THẮNG: {hit.get('aov_win_rate')}%")
    L.append(f"UY TÍN: {hit.get('aov_reputation')}")
    L.append(f"MAIL  : {hit.get('masked_email') or ('Yes' if hit.get('email_verified') else 'No')}")
    L.append(f"SĐT   : {hit.get('aov_prefill_mobile') or hit.get('masked_phone') or 'No'}")
    L.append(f"FB    : {hit.get('fb_linked') or 'No'}")
    L.append(f"REG   : {hit.get('aov_reg_time')}")
    L.append(f"SKIN  : {sk.get('total_skins')} (SSS={sk.get('sss')} SS={sk.get('ss')} "
             f"S+={sk.get('s_plus')} Anime={sk.get('anime')})")
    for key, label in (("sss_list", "SSS"), ("ss_list", "SS"), ("s_plus_list", "S+"), ("anime_list", "ANIME")):
        names = sk.get(key) or []
        if names:
            L.append(f"{label:<5} : {', '.join(map(str, names))}")
    return "\n".join(L)


if __name__ == "__main__":
    import sys
    import json
    data = json.load(open(sys.argv[1], encoding="utf-8")) if len(sys.argv) > 1 else {}
    open(sys.argv[2] if len(sys.argv) > 2 else "card.jpg", "wb").write(render_card(data))
    print("ok")
