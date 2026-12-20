"""Generator mockup aset RouteEase (ilustrasi flat) - PNG.

Jalankan:  python tools/make_assets.py
Hasil di folder assets/:
  - map_bg.png            peta latar ilustrasi 1400x1000
  - icon_*.png            medallion ilustrasi 256x256 (transparan)
  - asset_sheet.png       lembar pratinjau semua aset

Semua digambar vektor-sederhana dengan pygame lalu di-supersample (digambar
besar, diperkecil) supaya tepinya halus. Tim desain boleh mengganti file PNG
dengan nama yang sama; main.py memuat berdasarkan nama file.
"""
import math
import os
import random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
os.makedirs(OUT, exist_ok=True)

S = 512                     # kanvas kerja ikon (diperkecil ke 256x256)
C = S // 2


# ----------------------------------------------------------------------------
# Utilitas gambar
# ----------------------------------------------------------------------------
def save(surf, name):
    path = os.path.join(OUT, name)
    pygame.image.save(surf, path)
    print("  wrote", path)


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def lighten(c, d):
    return tuple(min(255, v + d) for v in c[:3])


def darken(c, d):
    return tuple(max(0, v - d) for v in c[:3])


def vgrad(surf, top, bottom, y0=0, y1=S):
    for y in range(int(y0), int(y1)):
        t = (y - y0) / max(1, (y1 - y0 - 1))
        pygame.draw.line(surf, lerp(top, bottom, t), (0, y), (S, y))


def circ(s, col, x, y, r, w=0):
    pygame.draw.circle(s, col, (int(round(x)), int(round(y))), int(round(r)), int(w))


def ell(s, col, x, y, w, h, width=0):
    pygame.draw.ellipse(s, col, pygame.Rect(int(round(x)), int(round(y)), int(round(w)), int(round(h))),
                        int(width))


def rr(s, col, x, y, w, h, rad, width=0):
    pygame.draw.rect(s, col, pygame.Rect(int(round(x)), int(round(y)), int(round(w)), int(round(h))),
                     int(width), border_radius=int(rad))


def poly(s, col, pts):
    pygame.draw.polygon(s, col, [(int(round(x)), int(round(y))) for x, y in pts])


def ln(s, col, p1, p2, w=1):
    pygame.draw.line(s, col, (int(round(p1[0])), int(round(p1[1]))),
                     (int(round(p2[0])), int(round(p2[1]))), int(round(w)))


def curve(s, col, pts, w=4):
    if len(pts) >= 2:
        pygame.draw.lines(s, col, False, [(int(round(x)), int(round(y))) for x, y in pts], int(round(w)))
        for p in (pts[0], pts[-1]):
            circ(s, col, p[0], p[1], w / 2)


def wavy(s, col, x0, y0, x1, y1, amp, waves, w=6, steps=40):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t + math.sin(t * math.pi * 2 * waves) * amp
        pts.append((x, y))
    curve(s, col, pts, w)


def cloud(s, col, x, y, k=1.0):
    circ(s, col, x - 34 * k, y + 6 * k, 22 * k)
    circ(s, col, x, y - 8 * k, 30 * k)
    circ(s, col, x + 36 * k, y + 4 * k, 24 * k)
    rr(s, col, x - 52 * k, y, 106 * k, 28 * k, 14 * k)


def star(s, col, cx, cy, r, inner=0.42):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * inner
        pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
    poly(s, col, pts)


def pine(s, col, trunk_col, x, base_y, h):
    rr(s, trunk_col, x - h * 0.05, base_y - h * 0.25, h * 0.10, h * 0.25, 2)
    for i, k in enumerate((0.5, 0.72, 0.95)):
        half = h * (0.30 - i * 0.06)
        top = base_y - h * k
        bot = base_y - h * (k - 0.30)
        poly(s, col, [(x, top), (x - half, bot), (x + half, bot)])


# ----------------------------------------------------------------------------
# Komposisi medallion (ikon 256x256)
# ----------------------------------------------------------------------------
def medallion(scene_fn, rim, rim2=None):
    rim2 = rim2 or lighten(rim, 45)
    scene = pygame.Surface((S, S), pygame.SRCALPHA)
    scene_fn(scene)
    # potong sesuai lingkaran
    mask = pygame.Surface((S, S), pygame.SRCALPHA)
    pygame.draw.circle(mask, (255, 255, 255, 255), (C, C), 226)
    scene.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)

    out = pygame.Surface((S, S), pygame.SRCALPHA)
    pygame.draw.circle(out, (0, 0, 0, 36), (C, C + 9), 244)       # bayangan lembut
    # cincin gradien
    for r in range(242, 225, -1):
        t = (242 - r) / 16.0
        pygame.draw.circle(out, lerp(rim2, rim, t), (C, C), r, 1)
    out.blit(scene, (0, 0))
    # garis dalam tipis (pakai permukaan bantu agar semi-transparan)
    hl = pygame.Surface((S, S), pygame.SRCALPHA)
    pygame.draw.circle(hl, (255, 255, 255, 120), (C, C), 226, 4)
    out.blit(hl, (0, 0))
    return pygame.transform.smoothscale(out, (256, 256))


# ----------------------------------------------------------------------------
# Scene ikon
# ----------------------------------------------------------------------------
def scene_museum(s):
    vgrad(s, (255, 236, 210), (246, 196, 132))
    ell(s, (226, 176, 112), 40, 388, 432, 92)
    # gedung
    rr(s, (250, 236, 208), 152, 252, 208, 134, 6)
    rr(s, (232, 210, 172), 330, 252, 30, 134, 6)
    # pedimen
    poly(s, (196, 98, 68), [(128, 258), (384, 258), (256, 142)])
    poly(s, (247, 222, 176), [(166, 246), (346, 246), (256, 168)])
    circ(s, (196, 98, 68), 256, 220, 17)
    circ(s, (250, 214, 150), 256, 220, 9)
    # tiang
    for i in range(5):
        x = 170 + i * 44
        rr(s, (255, 247, 230), x, 266, 20, 108, 3)
        rr(s, (228, 206, 166), x + 14, 266, 6, 108, 3)
        rr(s, (255, 247, 230), x - 4, 262, 28, 10, 3)
        rr(s, (255, 247, 230), x - 4, 366, 28, 10, 3)
    # pintu masuk di tengah
    rr(s, (136, 86, 56), 240, 320, 32, 54, 14)
    # tangga
    rr(s, (236, 212, 172), 122, 384, 268, 16, 4)
    rr(s, (224, 196, 152), 104, 400, 304, 16, 4)
    rr(s, (208, 176, 130), 86, 416, 340, 16, 4)
    # semak
    for x, r in ((104, 20), (130, 26), (160, 18), (382, 24), (410, 18)):
        circ(s, (112, 178, 104), x, 388, r)
        circ(s, (140, 202, 124), x - 4, 382, r * 0.55)


def scene_park(s):
    vgrad(s, (188, 230, 246), (164, 222, 176))
    circ(s, (255, 228, 124), 386, 128, 48)
    circ(s, (255, 244, 186), 386, 128, 30)
    cloud(s, (255, 255, 255), 150, 120, 0.9)
    # bukit
    ell(s, (124, 200, 140), 40, 282, 452, 290)
    ell(s, (92, 180, 116), 118, 344, 400, 240)
    # jalan setapak
    curve(s, (238, 224, 184), [(256, 512), (246, 450), (214, 412), (240, 372), (286, 340)], 34)
    curve(s, (250, 238, 204), [(256, 512), (246, 450), (214, 412), (240, 372), (286, 340)], 20)
    # pohon besar
    rr(s, (126, 86, 58), 168, 296, 24, 84, 6)
    circ(s, (48, 146, 86), 180, 258, 72)
    circ(s, (66, 172, 102), 138, 286, 46)
    circ(s, (58, 160, 94), 224, 286, 44)
    circ(s, (96, 198, 128), 168, 230, 34)
    circ(s, (96, 198, 128), 132, 268, 20)
    circ(s, (96, 198, 128), 228, 276, 18)
    # pohon kecil
    rr(s, (126, 86, 58), 344, 336, 18, 56, 5)
    circ(s, (54, 156, 92), 353, 312, 46)
    circ(s, (88, 190, 122), 340, 298, 22)
    circ(s, (88, 190, 122), 372, 320, 16)
    # bunga
    for x, y, col in ((250, 442, (255, 255, 255)), (298, 468, (255, 214, 102)),
                      (206, 480, (255, 150, 170)), (330, 430, (255, 255, 255)),
                      (160, 452, (255, 214, 102))):
        circ(s, col, x, y, 7)
        circ(s, (255, 200, 80), x, y, 3)


def scene_mosque(s):
    vgrad(s, (186, 228, 248), (232, 246, 254))
    cloud(s, (255, 255, 255), 132, 112, 0.8)
    ell(s, (242, 232, 208), 46, 388, 420, 84)
    # menara kiri & kanan
    for x in (108, 380):
        rr(s, (232, 244, 250), x, 196, 26, 200, 4)
        rr(s, (208, 230, 242), x + 18, 196, 8, 200, 4)
        rr(s, (64, 160, 196), x - 8, 240, 42, 12, 3)
        rr(s, (64, 160, 196), x - 8, 300, 42, 10, 3)
        ell(s, (64, 160, 196), x - 6, 156, 38, 56)
        ln(s, (240, 200, 90), (x + 13, 158), (x + 13, 134), 6)
        circ(s, (248, 212, 96), x + 13, 132, 8)
    # badan masjid
    rr(s, (240, 248, 252), 140, 284, 232, 118, 6)
    rr(s, (214, 234, 244), 342, 284, 30, 118, 6)
    # kubah
    ell(s, (64, 162, 198), 164, 116, 184, 200)
    ell(s, (96, 188, 220), 188, 136, 70, 96)
    rr(s, (224, 242, 250), 208, 276, 96, 14, 6)
    ln(s, (240, 200, 90), (256, 118), (256, 88), 7)
    circ(s, (248, 212, 96), 256, 84, 12)
    # pintu masuk & jendela
    rr(s, (48, 126, 162), 212, 316, 88, 86, 40)
    rr(s, (86, 166, 200), 228, 332, 56, 70, 26)
    for x in (170, 322):
        rr(s, (64, 160, 196), x, 334, 20, 44, 10)
        rr(s, (150, 206, 228), x + 4, 340, 12, 30, 6)


def scene_market(s):
    vgrad(s, (255, 228, 208), (255, 182, 148))
    ell(s, (226, 150, 118), 50, 404, 412, 76)
    # tiang
    for x in (112, 386):
        rr(s, (138, 90, 60), x, 268, 16, 156, 4)
    # tenda bergaris
    aw = [(96, 268), (416, 268), (392, 196), (120, 196)]
    poly(s, (255, 250, 244), aw)
    stripes = 8
    for i in range(stripes):
        if i % 2 == 0:
            continue
        t0, t1 = i / stripes, (i + 1) / stripes
        poly(s, (232, 92, 78), [
            (120 + 272 * t0, 196), (120 + 272 * t1, 196),
            (96 + 320 * t1, 268), (96 + 320 * t0, 268)])
    # keliman bergelombang
    for i in range(stripes):
        t = (i + 0.5) / stripes
        col = (232, 92, 78) if i % 2 == 0 else (255, 250, 244)
        circ(s, col, 96 + 320 * t, 272, 20)
    # meja
    rr(s, (176, 112, 70), 118, 332, 276, 92, 8)
    rr(s, (214, 152, 100), 108, 320, 296, 20, 6)
    for x in (166, 256, 346):
        ln(s, (150, 94, 58), (x, 340), (x, 424), 4)
    # kotak buah
    def crate(x, y, col, fruit, count=3):
        rr(s, (206, 164, 112), x, y, 66, 44, 6)
        rr(s, (232, 196, 144), x, y, 66, 12, 6)
        for k in range(count):
            circ(s, fruit, x + 14 + k * 19, y - 4, 12)
            circ(s, lighten(fruit, 35), x + 11 + k * 19, y - 8, 5)
    crate(140, 300, 0, (255, 150, 60), 3)
    crate(222, 300, 0, (232, 72, 82), 3)
    crate(304, 300, 0, (112, 190, 96), 3)
    # lampion
    for x, col in ((150, (255, 210, 96)), (362, (255, 210, 96))):
        ln(s, (120, 76, 52), (x, 268), (x, 288), 3)
        ell(s, col, x - 16, 284, 32, 40)
        rr(s, (120, 76, 52), x - 10, 280, 20, 8, 3)
        rr(s, (120, 76, 52), x - 10, 320, 20, 8, 3)
        ln(s, (255, 214, 120), (x, 328), (x, 344), 3)


def scene_beach(s):
    vgrad(s, (160, 222, 248), (255, 236, 196), 0, 300)
    circ(s, (255, 220, 108), 390, 128, 42)
    circ(s, (255, 240, 170), 390, 128, 26)
    # laut
    vgrad(s, (86, 190, 220), (34, 136, 178), 268, S)
    ln(s, (150, 220, 238), (0, 270), (S, 270), 6)
    # bukit pasir
    ell(s, (248, 228, 172), 30, 362, 452, 190)
    ell(s, (238, 214, 152), 70, 386, 372, 150)
    # ombak
    for x, y, w in ((96, 316, 80), (330, 334, 70), (180, 352, 60), (392, 366, 60)):
        wavy(s, (222, 246, 252), x, y, x + w, y, 7, 1.5, 5, 16)
    # pohon kelapa
    trunk = [(164, 424), (154, 380), (160, 338), (178, 300), (200, 268)]
    curve(s, (150, 100, 62), trunk, 24)
    curve(s, (186, 130, 84), [(166, 424), (156, 380), (162, 338), (180, 300), (200, 270)], 10)
    top = (202, 264)
    leaves = [(-1.0, -0.85, 92), (-0.45, -1.0, 98), (0.3, -1.0, 94),
              (0.95, -0.75, 86), (1.1, -0.15, 72), (-1.15, -0.2, 70)]
    for dx, dy, L in leaves:
        tip = (top[0] + dx * L, top[1] + dy * L * 0.62)
        mid = (top[0] + dx * L * 0.55, top[1] + dy * L * 0.22 - 14)
        poly(s, (40, 140, 86), [top, mid, (tip[0], tip[1] + 8), (mid[0], mid[1] + 26)])
        poly(s, (66, 172, 108), [top, (mid[0], mid[1] - 2), tip, (mid[0], mid[1] + 10)])
    for dx in (-14, 14, 0):
        circ(s, (120, 78, 48), top[0] + dx, top[1] + 16, 12)
    # payung pantai
    umb = (374, 328)
    ln(s, (130, 96, 60), (356, 412), (370, 336), 8)
    for i, col in enumerate(((232, 92, 78), (255, 250, 244), (232, 92, 78), (255, 250, 244))):
        a0 = math.pi + i * math.pi / 4
        a1 = a0 + math.pi / 4
        poly(s, col, [umb] + [(umb[0] + math.cos(a0 + (a1 - a0) * k / 4) * 86,
                              umb[1] + math.sin(a0 + (a1 - a0) * k / 4) * 60) for k in range(5)])
    circ(s, (130, 96, 60), umb[0], umb[1], 9)


def scene_food(s):
    vgrad(s, (255, 242, 220), (252, 206, 150))
    ell(s, (226, 172, 116), 70, 392, 372, 72)
    # mangkuk
    ell(s, (214, 76, 62), 108, 300, 296, 190)
    ell(s, (236, 104, 86), 122, 286, 268, 66)
    ell(s, (255, 224, 170), 138, 292, 236, 44)
    # mie
    for i in range(4):
        wavy(s, (232, 178, 76), 158, 306 + i * 6, 356, 306 + i * 6, 5, 3.5, 5, 24)
    # topping
    for cx, cy, r, col in ((188, 306, 20, (255, 250, 240)), (232, 318, 16, (136, 78, 48)),
                           (284, 310, 18, (255, 250, 240)), (320, 318, 14, (112, 178, 96))):
        circ(s, col, cx, cy, r)
    circ(s, (250, 196, 72), 188, 304, 9)
    circ(s, (250, 196, 72), 284, 308, 8)
    for x, y in ((254, 326), (300, 300), (214, 324)):
        circ(s, (104, 176, 92), x, y, 6)
    # kaki mangkuk
    rr(s, (196, 66, 54), 208, 430, 96, 22, 10)
    # sumpit
    ln(s, (126, 82, 52), (330, 176), (430, 320), 10)
    ln(s, (150, 100, 66), (356, 166), (446, 300), 10)
    # uap (dengan garis tepi hangat supaya terbaca di latar terang)
    for x, y, h in ((206, 248, 82), (256, 232, 100), (306, 248, 78)):
        wavy(s, (232, 196, 156), x, y, x, y - h, 10, 1.5, 12, 24)
    for x, y, h in ((206, 248, 82), (256, 232, 100), (306, 248, 78)):
        wavy(s, (255, 252, 246), x, y, x, y - h, 10, 1.5, 7, 24)


def scene_gallery(s):
    vgrad(s, (240, 232, 252), (204, 186, 238), 0, 392)
    rr(s, (196, 176, 228), 0, 392, S, 120, 0)
    ell(s, (178, 156, 214), 70, 404, 372, 64)
    # lukisan 1
    rr(s, (202, 162, 76), 104, 168, 136, 158, 6)
    rr(s, (250, 242, 226), 118, 182, 108, 130, 3)
    rr(s, (188, 226, 248), 118, 182, 108, 84, 3)
    poly(s, (96, 156, 196), [(118, 266), (160, 208), (194, 250), (226, 222), (226, 266)])
    circ(s, (255, 222, 120), 204, 202, 12)
    # lukisan 2
    rr(s, (82, 68, 112), 264, 150, 156, 134, 6)
    rr(s, (255, 232, 192), 278, 164, 128, 106, 3)
    circ(s, (232, 92, 82), 322, 206, 26)
    poly(s, (72, 160, 176), [(352, 250), (380, 194), (406, 250)])
    rr(s, (250, 196, 84), 292, 234, 54, 14, 7)
    # kabel gantung
    for x in (136, 208, 286, 398):
        ln(s, (120, 104, 150), (x, 150), (x, 52), 3)
    # lampu sorot
    for x, tx in ((142, 172), (344, 322)):
        poly(s, (255, 250, 210), [(x - 16, 44), (x + 16, 44), (tx + 44, 250), (tx - 44, 250)])
        rr(s, (110, 90, 140), x - 20, 28, 40, 20, 8)
    # bangku
    rr(s, (150, 108, 72), 196, 430, 120, 14, 6)
    rr(s, (126, 88, 58), 204, 444, 12, 26, 4)
    rr(s, (126, 88, 58), 296, 444, 12, 26, 4)


def scene_pin(s):
    vgrad(s, (222, 234, 255), (164, 190, 244))
    # jalur titik-titik
    for i in range(7):
        t = i / 6
        x = 92 + t * 106
        y = 400 - t * 96 - math.sin(t * math.pi) * 20
        circ(s, (255, 255, 255), x, y, 9)
    # pin
    poly(s, (66, 124, 224), [(186, 262), (326, 262), (256, 424)])
    circ(s, (66, 124, 224), 256, 218, 100)
    circ(s, (124, 170, 244), 256, 218, 100, 0)
    circ(s, (66, 124, 224), 256, 218, 84)
    # sorotan atas
    ell(s, (124, 170, 244), 196, 146, 72, 48)
    circ(s, (255, 255, 255), 256, 218, 38)
    circ(s, (66, 124, 224), 256, 218, 16)
    # kilau
    star(s, (255, 255, 255), 384, 150, 22)
    star(s, (255, 236, 150), 132, 152, 16)
    circ(s, (255, 255, 255), 402, 232, 7)
    circ(s, (255, 255, 255), 118, 244, 6)


def scene_hotel(s):
    vgrad(s, (255, 226, 232), (244, 178, 196))
    ell(s, (212, 140, 160), 56, 404, 400, 80)
    # atap
    poly(s, (186, 74, 100), [(128, 214), (384, 214), (256, 116)])
    poly(s, (214, 96, 122), [(176, 200), (336, 200), (256, 140)])
    # badan
    rr(s, (255, 246, 240), 150, 210, 212, 204, 8)
    rr(s, (240, 222, 216), 334, 210, 28, 204, 8)
    # jendela
    for row in range(3):
        for col in range(3):
            x = 172 + col * 58
            y = 232 + row * 50
            if row == 2 and col == 1:
                continue
            rr(s, (206, 152, 168), x - 4, y - 4, 44, 38, 6)
            rr(s, (255, 214, 122), x, y, 36, 30, 4)
            rr(s, (255, 236, 176), x, y, 16, 30, 4)
            ln(s, (232, 176, 96), (x + 18, y), (x + 18, y + 30), 3)
    # pintu + kanopi
    rr(s, (142, 58, 86), 234, 342, 44, 72, 16)
    rr(s, (255, 220, 130), 248, 366, 16, 10, 4)
    poly(s, (232, 92, 78), [(214, 334), (298, 334), (286, 312), (226, 312)])
    poly(s, (255, 250, 244), [(238, 312), (256, 312), (250, 334), (232, 334)])
    poly(s, (255, 250, 244), [(274, 312), (286, 312), (298, 334), (286, 334)])
    # pot tanaman
    for x in (158, 354):
        rr(s, (176, 110, 90), x - 16, 392, 32, 24, 6)
        circ(s, (72, 156, 96), x, 376, 22)
        circ(s, (100, 186, 122), x - 6, 368, 12)
    # bintang kecil di atas pintu
    star(s, (255, 214, 110), 256, 284, 14)


def scene_cafe(s):
    vgrad(s, (246, 234, 218), (214, 172, 132))
    ell(s, (190, 144, 104), 80, 398, 352, 64)
    # tatakan
    ell(s, (232, 216, 198), 96, 372, 320, 56)
    ell(s, (255, 248, 238), 112, 362, 288, 48)
    # pegangan cangkir
    circ(s, (255, 250, 242), 366, 308, 44, 18)
    circ(s, (224, 188, 152), 366, 308, 26)
    # badan cangkir
    poly(s, (255, 250, 242), [(166, 250), (346, 250), (326, 384), (186, 384)])
    ell(s, (226, 188, 150), 186, 360, 140, 34)
    rr(s, (255, 250, 242), 180, 348, 152, 36, 16)
    # bibir cangkir + kopi
    ell(s, (255, 250, 242), 160, 232, 192, 44)
    ell(s, (118, 72, 42), 174, 240, 164, 26)
    ell(s, (164, 104, 62), 196, 246, 86, 12)
    circ(s, (196, 136, 86), 232, 250, 7)
    # uap
    for x, y, h in ((222, 214, 66), (266, 200, 84), (308, 214, 60)):
        wavy(s, (255, 252, 244), x, y, x, y - h, 9, 1.5, 8, 22)
    # biji kopi
    for x, y, ang in ((140, 424, 0.5), (374, 422, -0.6)):
        ell(s, (110, 66, 40), x - 20, y - 13, 40, 26)
        ln(s, (180, 126, 84), (x - 14 * math.cos(ang), y - 2 - 8 * math.sin(ang)),
           (x + 14 * math.cos(ang), y - 2 + 8 * math.sin(ang)), 3)


def scene_station(s):
    vgrad(s, (220, 236, 250), (150, 184, 220))
    cloud(s, (255, 255, 255), 380, 116, 0.8)
    # rel
    for y in (416, 442):
        ln(s, (96, 104, 118), (40, y), (472, y), 10)
    for x in range(76, 460, 44):
        rr(s, (140, 116, 92), x, 408, 16, 44, 4)
    # kereta
    rr(s, (208, 66, 74), 142, 148, 228, 236, 40)
    rr(s, (232, 92, 96), 142, 148, 228, 50, 40)
    rr(s, (232, 92, 96), 142, 330, 228, 54, 0)
    # kaca depan
    rr(s, (176, 222, 248), 172, 178, 168, 108, 22)
    poly(s, (222, 242, 252), [(190, 286), (246, 178), (282, 178), (226, 286)])
    # pita kuning
    rr(s, (255, 208, 96), 142, 296, 228, 16, 0)
    # lampu
    circ(s, (255, 240, 172), 186, 348, 18)
    circ(s, (255, 255, 255), 186, 348, 9)
    circ(s, (255, 240, 172), 326, 348, 18)
    circ(s, (255, 255, 255), 326, 348, 9)
    # bemper
    rr(s, (66, 78, 96), 132, 372, 248, 26, 12)
    rr(s, (96, 110, 130), 212, 388, 88, 20, 8)
    # cerobong
    rr(s, (160, 52, 60), 316, 116, 30, 44, 8)
    rr(s, (196, 80, 86), 310, 108, 42, 16, 6)


def scene_viewpoint(s):
    vgrad(s, (255, 214, 154), (255, 150, 116), 0, 360)
    circ(s, (255, 232, 140), 256, 250, 96)
    circ(s, (255, 244, 190), 256, 250, 66)
    # burung
    for x, y, k in ((150, 150, 1), (182, 132, 0.8), (364, 172, 0.9)):
        ln(s, (110, 76, 82), (x - 14 * k, y), (x, y + 8 * k), 5)
        ln(s, (110, 76, 82), (x + 14 * k, y), (x, y + 8 * k), 5)
    # gunung belakang
    poly(s, (146, 130, 190), [(52, 420), (216, 196), (372, 420)])
    poly(s, (255, 250, 244), [(182, 242), (216, 196), (252, 242), (230, 236), (216, 250), (200, 236)])
    # gunung depan
    poly(s, (104, 88, 158), [(186, 420), (346, 256), (470, 420)])
    poly(s, (255, 250, 244), [(314, 296), (346, 256), (380, 296), (358, 290), (346, 304), (332, 290)])
    # bukit depan
    ell(s, (72, 60, 122), 30, 380, 460, 180)
    # pohon pinus
    pine(s, (48, 42, 92), (36, 30, 70), 132, 446, 120)
    pine(s, (48, 42, 92), (36, 30, 70), 386, 452, 100)
    # tiang bendera di puncak bukit
    ln(s, (255, 250, 244), (256, 404), (256, 330), 7)
    poly(s, (232, 92, 78), [(256, 332), (308, 348), (256, 366)])
    circ(s, (255, 250, 244), 256, 326, 9)


def scene_mall(s):
    vgrad(s, (226, 238, 255), (168, 198, 244))
    ell(s, (132, 160, 214), 48, 404, 416, 80)
    # gedung
    rr(s, (250, 250, 255), 120, 190, 272, 224, 12)
    rr(s, (220, 228, 246), 360, 190, 32, 224, 12)
    # atap / papan nama
    rr(s, (64, 104, 196), 104, 168, 304, 44, 14)
    rr(s, (96, 140, 228), 104, 168, 304, 16, 14)
    # kaca
    rr(s, (176, 220, 248), 146, 232, 220, 150, 8)
    poly(s, (222, 242, 252), [(166, 382), (230, 232), (272, 232), (208, 382)])
    for x in (228, 290, 352):
        ln(s, (150, 190, 228), (x, 232), (x, 382), 5)
    ln(s, (150, 190, 228), (146, 306), (366, 306), 5)
    # pintu
    rr(s, (48, 84, 160), 226, 322, 60, 92, 10)
    rr(s, (120, 170, 232), 234, 330, 22, 76, 6)
    rr(s, (120, 170, 232), 258, 330, 22, 76, 6)
    # kantong belanja
    rr(s, (232, 92, 78), 104, 420, 66, 62, 10)
    circ(s, (232, 92, 78), 137, 422, 26, 8)
    rr(s, (250, 196, 72), 330, 424, 62, 58, 10)
    circ(s, (250, 196, 72), 361, 426, 24, 8)


ICONS = [
    ("icon_museum.png", scene_museum, (152, 96, 48)),
    ("icon_park.png", scene_park, (44, 132, 76)),
    ("icon_mosque.png", scene_mosque, (40, 116, 152)),
    ("icon_market.png", scene_market, (196, 80, 64)),
    ("icon_beach.png", scene_beach, (214, 142, 44)),
    ("icon_food.png", scene_food, (204, 84, 62)),
    ("icon_gallery.png", scene_gallery, (116, 84, 176)),
    ("icon_pin.png", scene_pin, (60, 100, 196)),
    ("icon_hotel.png", scene_hotel, (178, 68, 100)),
    ("icon_cafe.png", scene_cafe, (126, 80, 50)),
    ("icon_station.png", scene_station, (176, 56, 64)),
    ("icon_viewpoint.png", scene_viewpoint, (112, 82, 164)),
    ("icon_mall.png", scene_mall, (56, 96, 184)),
]


# ----------------------------------------------------------------------------
# Peta latar ilustrasi (1400 x 1000, digambar 2x lalu diperkecil)
# ----------------------------------------------------------------------------
def make_map():
    W, H = 2800, 2000
    s = pygame.Surface((W, H))
    # tanah dasar gradasi
    for y in range(H):
        t = y / H
        pygame.draw.line(s, lerp((226, 235, 206), (210, 224, 192), t), (0, y), (W, y))

    rng = random.Random(7)

    # ladang / blok hijau besar (paling bawah)
    for _ in range(34):
        x, y = rng.randint(0, W), rng.randint(0, H)
        rw, rh = rng.randint(140, 380), rng.randint(110, 300)
        col = rng.choice([(200, 222, 178), (192, 216, 172), (208, 226, 186)])
        pygame.draw.ellipse(s, col, (x - rw // 2, y - rh // 2, rw, rh))

    # sungai (melebar di muara ke arah kanan bawah)
    top_pts, bot_pts = [], []
    for i in range(15):
        x = -100 + i * (W + 200) // 14
        cy = 1250 + int(math.sin(i * 0.75) * 190) + (i % 3) * 30
        half = 52 + i * 4
        top_pts.append((x, cy - half))
        bot_pts.append((x, cy + half))
    pygame.draw.polygon(s, (150, 202, 232), top_pts + bot_pts[::-1])
    # pantulan cahaya di sungai
    for i in range(0, 15, 2):
        px = top_pts[i][0] + 40
        py = top_pts[i][1] + 50
        pygame.draw.line(s, (188, 224, 244), (px, py), (px + 90, py + 8), 10)

    # jembatan
    for bx in (700, 1750, 2380):
        by = None
        for i in range(14):
            if top_pts[i][0] <= bx <= top_pts[i + 1][0]:
                t = (bx - top_pts[i][0]) / max(1, top_pts[i + 1][0] - top_pts[i][0])
                by = top_pts[i][1] + (top_pts[i + 1][1] - top_pts[i][1]) * t
                by2 = bot_pts[i][1] + (bot_pts[i + 1][1] - bot_pts[i][1]) * t
                break
        if by is None:
            continue
        pygame.draw.rect(s, (226, 220, 208), (bx - 40, by - 26, 80, by2 - by + 52), border_radius=10)
        pygame.draw.rect(s, (248, 246, 238), (bx - 26, by - 18, 52, by2 - by + 36), border_radius=6)

    # blok bangunan (pastel, rendah kontras) di dalam grid jalan
    def block_color():
        return rng.choice([(228, 216, 200), (222, 210, 196), (232, 222, 208), (224, 208, 200),
                           (214, 222, 208), (234, 220, 204)])
    for _ in range(90):
        x, y = rng.randint(0, W), rng.randint(0, H)
        bw, bh = rng.randint(36, 92), rng.randint(30, 70)
        pygame.draw.rect(s, block_color(), (x, y, bw, bh), border_radius=8)
        pygame.draw.rect(s, (206, 194, 178), (x, y + bh - 10, bw, 10), border_radius=6)
        # atap sederhana
        pygame.draw.polygon(s, rng.choice([(204, 170, 152), (190, 164, 148), (196, 180, 160)]),
                            [(x, y), (x + bw // 2, y - bh // 2), (x + bw, y)])

    # jalan utama (krem) & jalan sekunder
    def road(pts, width, edge=True):
        if edge:
            pygame.draw.lines(s, (194, 188, 174), False, pts, width + 14)
        pygame.draw.lines(s, (250, 248, 242), False, pts, width)
        pygame.draw.lines(s, (255, 255, 252), False, pts, max(4, width // 4))

    for gx in range(1, 8):
        x = gx * W // 8
        road([(x, 0), (x + 120, 700), (x + 40, 1400), (x + 160, H)], 34)
    for gy in range(1, 5):
        y = gy * H // 5
        road([(0, y), (900, y - 90), (1900, y + 60), (W, y - 40)], 30)
    for _ in range(26):
        x, y = rng.randint(0, W), rng.randint(0, H)
        dx, dy = rng.choice([(320, 0), (0, 220), (240, 140), (-240, 140)])
        road([(x, y), (x + dx, y + dy)], 16, edge=False)

    # taman + pepohonan
    for _ in range(30):
        x, y = rng.randint(0, W), rng.randint(0, H)
        pad = rng.randint(90, 190)
        pygame.draw.ellipse(s, (176, 212, 158), (x - pad, y - pad // 2, pad * 2, pad))
        for _ in range(rng.randint(3, 7)):
            tx = x + rng.randint(-pad + 30, pad - 30)
            ty = y + rng.randint(-pad // 2 + 20, pad // 2 - 20)
            r = rng.randint(16, 28)
            pygame.draw.circle(s, (130, 184, 122), (tx, ty), r)
            pygame.draw.circle(s, (158, 202, 144), (tx - 5, ty - 6), max(6, r // 2))

    # landmark halus (menara, stadion, kincir) supaya peta terasa kota wisata
    pygame.draw.circle(s, (206, 190, 170), (560, 520), 70)
    pygame.draw.circle(s, (226, 214, 196), (560, 520), 46)
    pygame.draw.circle(s, (196, 176, 156), (560, 520), 22)
    for k in range(8):
        a = k * math.pi / 4
        pygame.draw.line(s, (206, 190, 170), (560 + math.cos(a) * 24, 520 + math.sin(a) * 24),
                         (560 + math.cos(a) * 46, 520 + math.sin(a) * 46), 6)

    # tekstur titik halus
    for _ in range(900):
        x, y = rng.randint(0, W), rng.randint(0, H)
        pygame.draw.circle(s, (216, 226, 204), (x, y), 3)

    # bingkai dalam & vignette lembut
    edge = pygame.Surface((W, H), pygame.SRCALPHA)
    pygame.draw.rect(edge, (70, 96, 80, 36), (0, 0, W, H), 40)
    s.blit(edge, (0, 0))

    out = pygame.transform.smoothscale(s, (1400, 1000))
    save(out, "map_bg.png")


# ----------------------------------------------------------------------------
# Lembar pratinjau
# ----------------------------------------------------------------------------
def make_preview():
    pygame.display.set_mode((1, 1))
    icons = sorted(x for x in os.listdir(OUT) if x.startswith("icon_"))
    cols = 5
    rows = (len(icons) + cols - 1) // cols
    grid_top = 56
    cell_h = 164
    map_y = grid_top + rows * cell_h + 14
    sheet_h = map_y + 44 + 310
    out = pygame.Surface((1200, sheet_h))
    out.fill((26, 30, 40))
    f_title = pygame.font.SysFont("segoeui,arial", 20, bold=True)
    f_label = pygame.font.SysFont("segoeui,arial", 15, bold=True)
    f_small = pygame.font.SysFont("segoeui,arial", 12)
    out.blit(f_title.render("RouteEase - Illustrasi Aset (mockup)", True, (232, 236, 243)), (20, 12))
    out.blit(f_small.render("Ganti file PNG di folder assets/ dengan nama yang sama; "
                            "ikon tampil 46px di peta utama, 34px di perbandingan.",
                            True, (152, 162, 178)), (360, 19))
    for i, name in enumerate(icons):
        img = pygame.image.load(os.path.join(OUT, name)).convert_alpha()
        x = 20 + (i % cols) * 234
        y = grid_top + (i // cols) * cell_h
        big = pygame.transform.smoothscale(img, (104, 104))
        out.blit(big, (x, y))
        out.blit(f_label.render(name, True, (232, 236, 243)), (x, y + 108))
        sm = pygame.transform.smoothscale(img, (46, 46))
        out.blit(sm, (x + 116, y + 14))
        xs = pygame.transform.smoothscale(img, (34, 34))
        out.blit(xs, (x + 136, y + 68))
        out.blit(f_small.render("46 px", True, (152, 162, 178)), (x + 168, y + 26))
        out.blit(f_small.render("34 px", True, (152, 162, 178)), (x + 174, y + 74))
    bg = pygame.image.load(os.path.join(OUT, "map_bg.png")).convert_alpha()
    out.blit(f_label.render("map_bg.png  (1400x1000, rasio 14:10)", True, (232, 236, 243)),
             (20, map_y))
    out.blit(pygame.transform.smoothscale(bg, (420, 300)), (20, map_y + 26))
    out.blit(pygame.transform.smoothscale(bg, (280, 200)), (470, map_y + 76))
    out.blit(f_small.render("tampilan peta utama (780x580)", True, (152, 162, 178)),
             (20, map_y + 330))
    out.blit(f_small.render("dipakai di peta utama & mini map perbandingan",
                            True, (152, 162, 178)), (470, map_y + 284))
    save(out, "asset_sheet.png")


def main():
    pygame.init()
    print("Membuat ilustrasi...")
    for fname, fn, rim in ICONS:
        save(medallion(fn, rim), fname)
    make_map()
    make_preview()
    print("Selesai. Aset ada di", OUT)


if __name__ == "__main__":
    main()
