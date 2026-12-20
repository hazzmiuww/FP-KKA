"""RouteEase - aplikasi visualisasi CSP (TSPTW / SOP) dengan pygame.

Jalankan:
    python main.py              -> buka aplikasi
    python main.py --selftest   -> uji otomatis semua layar (tanpa jendela) + screenshot

Layar:
    Menu       : pilih skenario contoh atau buka editor
    Editor     : susun destinasi, jam buka-tutup, durasi, dan prasyarat di peta
    Visualisasi: animasi langkah-langkah Backtracking + EDF + FC + B&B
    Bandingkan : objektif waktu selesai vs jarak, plus CSP vs brute force

Semua logika ada di logic.py; file ini murni tampilan & interaksi.
"""
from __future__ import annotations

import math
import os
import sys
from typing import Callable, List, Optional, Tuple

import pygame

from logic import (Destination, Problem, Scenario, SolveResult, brute_force_solve,
                   compare_objectives, fmt, fmt_duration, load_scenarios, solve, to_min)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
DATA_PATH = os.path.join(BASE_DIR, "data", "sample_scenarios.json")

W, H = 1280, 720
TOP_H = 52
MAP_RECT = pygame.Rect(16, 64, 780, 580)
CTRL_RECT = pygame.Rect(16, 654, 780, 52)
PANEL_RECT = pygame.Rect(812, 64, 452, 642)

# ---- palet warna -----------------------------------------------------------
BG = (22, 26, 34)
PANEL = (33, 39, 51)
PANEL_LINE = (54, 63, 80)
PANEL_LIGHT = (46, 55, 72)
TEXT = (232, 236, 243)
MUTED = (152, 162, 178)
ACCENT = (84, 156, 255)
GREEN = (88, 196, 128)
RED = (236, 96, 96)
AMBER = (244, 178, 76)
PURPLE = (176, 136, 244)
ORANGE = (244, 146, 74)
WHITE = (255, 255, 255)

ICON_RULES = [
    ("museum", "icon_museum.png"),
    ("taman", "icon_park.png"), ("kebun", "icon_park.png"),
    ("masjid", "icon_mosque.png"),
    ("pasar", "icon_market.png"), ("toko", "icon_market.png"),
    ("pantai", "icon_beach.png"),
    ("makan", "icon_food.png"), ("kuliner", "icon_food.png"),
    ("kopi", "icon_cafe.png"), ("kafe", "icon_cafe.png"), ("cafe", "icon_cafe.png"),
    ("galeri", "icon_gallery.png"),
    ("stasiun", "icon_station.png"),
    ("mall", "icon_mall.png"), ("belanja", "icon_mall.png"),
    ("bukit", "icon_viewpoint.png"), ("puncak", "icon_viewpoint.png"),
    ("viewpoint", "icon_viewpoint.png"),
]


def icon_for(name: str, start: bool = False) -> str:
    if start:
        return "icon_hotel.png"
    low = name.lower()
    for kw, fname in ICON_RULES:
        if kw in low:
            return fname
    return "icon_pin.png"


# ============================================================================
# Utilitas gambar
# ============================================================================
def lighten(c, d):
    return tuple(min(255, v + d) for v in c[:3])


def darken(c, d):
    return tuple(max(0, v - d) for v in c[:3])


def blit_text(surf, text, font, color, pos, anchor="topleft"):
    img = font.render(str(text), True, color)
    rect = img.get_rect(**{anchor: pos})
    surf.blit(img, rect)
    return rect


def wrap_lines(font, text, max_w):
    words = str(text).split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if font.size(trial)[0] <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(surf, text, font, color, x, y, max_w, line_h=None, max_lines=None):
    line_h = line_h or font.get_linesize()
    lines = wrap_lines(font, text, max_w)
    if max_lines is not None and len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][:-1] + "…"
    for i, ln in enumerate(lines):
        blit_text(surf, ln, font, color, (x, y + i * line_h))
    return y + len(lines) * line_h


def panel(surf, rect, color=PANEL, radius=14, border=PANEL_LINE, width=1):
    pygame.draw.rect(surf, color, rect, border_radius=radius)
    if border and width:
        pygame.draw.rect(surf, border, rect, width, border_radius=radius)


def button(app, surf, rect, label, cb=None, color=ACCENT, fg=WHITE, size=15,
           enabled=True, outline=False, radius=10):
    rect = pygame.Rect(rect)
    hover = enabled and rect.collidepoint(app.mouse)
    if not enabled:
        bg = (62, 68, 82)
    elif outline:
        bg = lighten(PANEL, 25) if hover else PANEL_LIGHT
    else:
        bg = lighten(color, 28) if hover else color
    if outline:
        pygame.draw.rect(surf, bg, rect, border_radius=radius)
        pygame.draw.rect(surf, color if enabled else (90, 97, 112), rect, 2, border_radius=radius)
        txt_col = fg if enabled else MUTED
    else:
        pygame.draw.rect(surf, bg, rect, border_radius=radius)
        txt_col = fg if enabled else (26, 30, 38)
    blit_text(surf, label, app.font(size, True), txt_col, rect.center, "center")
    if enabled and cb is not None:
        app.reg(rect, cb)
    return rect


def draw_polyline(surf, pts, color, width=4):
    if len(pts) >= 2:
        pygame.draw.lines(surf, color, False, [(int(p[0]), int(p[1])) for p in pts], width)


def dashed_line(surf, color, p1, p2, width=3, dash=9, gap=7):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    length = math.hypot(dx, dy)
    if length <= 0:
        return
    ux, uy = dx / length, dy / length
    d = 0.0
    while d < length:
        e = min(d + dash, length)
        pygame.draw.line(surf, color, (p1[0] + ux * d, p1[1] + uy * d),
                         (p1[0] + ux * e, p1[1] + uy * e), width)
        d = e + gap


def draw_tooltip(app, surf, pos, lines):
    f = app.font(13)
    w = max(f.size(t)[0] for t in lines) + 20
    h = len(lines) * 18 + 14
    x = min(pos[0] + 16, W - w - 8)
    y = min(pos[1] + 16, H - h - 8)
    r = pygame.Rect(x, y, w, h)
    panel(surf, r, (16, 20, 28), 8, (90, 102, 124))
    for i, t in enumerate(lines):
        blit_text(surf, t, f, TEXT, (x + 10, y + 7 + i * 18))


def draw_marker(app, surf, px, py, icon_name, size=44, ring=None, number=None):
    if ring is not None:
        pygame.draw.circle(surf, ring, (int(px), int(py)), size // 2 + 9, 4)
    icon = app.get_icon(icon_name, size)
    surf.blit(icon, icon.get_rect(center=(int(px), int(py))))
    if number is not None:
        cx, cy = int(px + size * 0.32), int(py - size * 0.32)
        pygame.draw.circle(surf, (16, 20, 28), (cx, cy), 11)
        pygame.draw.circle(surf, ACCENT, (cx, cy), 10)
        blit_text(surf, str(number), app.font(12, True), WHITE, (cx, cy), "center")


class MapView:
    """Pemetaan koordinat dunia (km) <-> piksel di dalam sebuah rect."""

    def __init__(self, app, rect, world):
        self.rect = pygame.Rect(rect)
        self.world = (world[0], world[1])
        scale = min(self.rect.w / world[0], self.rect.h / world[1])
        self.scale = scale
        self.fit = pygame.Rect(0, 0, int(world[0] * scale), int(world[1] * scale))
        self.fit.center = self.rect.center
        self.bg = app.get_map_bg(self.fit.w, self.fit.h)

    def to_px(self, x, y):
        return (self.fit.x + x * self.scale, self.fit.y + y * self.scale)

    def to_world(self, px, py):
        return ((px - self.fit.x) / self.scale, (py - self.fit.y) / self.scale)

    def inside_world(self, x, y):
        return 0 <= x <= self.world[0] and 0 <= y <= self.world[1]

    def draw_bg(self, surf):
        surf.blit(self.bg, self.fit.topleft)
        pygame.draw.rect(surf, (18, 22, 28), self.fit, 2, border_radius=4)


# ============================================================================
# App
# ============================================================================
class App:
    def __init__(self, headless=False):
        if headless:
            os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        pygame.init()
        pygame.font.init()
        self.headless = headless
        self.surf = pygame.display.set_mode((W, H))
        pygame.display.set_caption("RouteEase - Visualisasi CSP TSPTW")
        self.clock = pygame.time.Clock()
        self.running = True
        self.scenarios = load_scenarios(DATA_PATH)
        self.fonts = {}
        self.raw_assets = {}
        self.scaled = {}
        self.mouse = (0, 0)
        self.hot: List[Tuple[pygame.Rect, Callable]] = []
        self.screens = {
            "menu": MenuScreen(self),
            "viz": VizScreen(self),
            "editor": EditorScreen(self),
            "compare": CompareScreen(self),
        }
        self.current_key = "menu"
        self.current = self.screens["menu"]
        self.current.on_enter()

    # -- resource -----------------------------------------------------------
    def font(self, size, bold=False):
        key = (size, bold)
        if key not in self.fonts:
            self.fonts[key] = pygame.font.SysFont("segoeui,arial", size, bold=bold)
        return self.fonts[key]

    def _asset(self, name):
        if name not in self.raw_assets:
            path = os.path.join(ASSETS_DIR, name)
            try:
                self.raw_assets[name] = pygame.image.load(path).convert_alpha()
            except Exception:
                self.raw_assets[name] = None
        return self.raw_assets[name]

    def get_icon(self, name, size):
        key = (name, size)
        if key not in self.scaled:
            raw = self._asset(name)
            if raw is None:
                s = pygame.Surface((size, size), pygame.SRCALPHA)
                pygame.draw.circle(s, ACCENT, (size // 2, size // 2), size // 2 - 4)
                self.scaled[key] = s
            else:
                self.scaled[key] = pygame.transform.smoothscale(raw, (size, size))
        return self.scaled[key]

    def get_map_bg(self, w, h):
        key = ("map", w, h)
        if key not in self.scaled:
            raw = self._asset("map_bg.png")
            if raw is None:
                s = pygame.Surface((max(1, w), max(1, h)))
                s.fill((214, 228, 202))
                self.scaled[key] = s
            else:
                self.scaled[key] = pygame.transform.smoothscale(raw, (max(1, w), max(1, h)))
        return self.scaled[key]

    # -- navigasi -----------------------------------------------------------
    def go(self, name, **kwargs):
        self.current_key = name
        self.current = self.screens[name]
        self.hot = []
        self.current.on_enter(**kwargs)

    def reg(self, rect, cb):
        self.hot.append((pygame.Rect(rect), cb))

    def hot_click(self, pos):
        for rect, cb in reversed(self.hot):
            if rect.collidepoint(pos):
                cb()
                return True
        return False

    # -- loop ---------------------------------------------------------------
    def step_frame(self, dt):
        self.mouse = pygame.mouse.get_pos()
        self.current.update(dt)
        self.hot = []
        self.surf.fill(BG)
        self.current.draw(self.surf)

    def run(self):
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            for e in pygame.event.get():
                self._dispatch(e)
            self.step_frame(dt)
            pygame.display.flip()
        pygame.quit()

    def _dispatch(self, e):
        if e.type == pygame.QUIT:
            self.running = False
            return
        if e.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP,
                      pygame.MOUSEWHEEL):
            if hasattr(e, "pos"):
                self.mouse = e.pos
        screen = self.current
        if screen.handle_event(e):
            return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.hot_click(e.pos):
                return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            if self.current_key != "menu":
                self.go("menu")


# ============================================================================
# Layar Menu
# ============================================================================
class MenuScreen:
    def __init__(self, app: App):
        self.app = app

    def on_enter(self, **kw):
        pass

    def handle_event(self, e):
        return False

    def update(self, dt):
        pass

    def draw(self, surf):
        app = self.app
        # judul
        blit_text(surf, "RouteEase", app.font(38, True), WHITE, (32, 24))
        blit_text(surf, "Visualisasi CSP untuk rute wisata dengan jendela waktu & urutan wajib (TSPTW / SOP)",
                  app.font(16), MUTED, (36, 74))
        button(app, surf, (W - 220, 30, 188, 42), "Buat Skenario Sendiri", self._open_editor,
               color=GREEN, size=16)

        # kartu skenario
        cards = app.scenarios
        cols = 2
        cw, ch = 606, 164
        x0, y0 = 32, 106
        gap = 16
        for i, sc in enumerate(cards):
            r, c = divmod(i, cols)
            rect = pygame.Rect(x0 + c * (cw + gap), y0 + r * (ch + gap), cw, ch)
            hover = rect.collidepoint(app.mouse)
            panel(surf, rect, lighten(PANEL, 10) if hover else PANEL, 14,
                  ACCENT if hover else PANEL_LINE, 2 if hover else 1)
            blit_text(surf, sc.name, app.font(20, True), WHITE, (rect.x + 18, rect.y + 14))
            p = sc.problem
            n_pre = sum(len(d.prereq) for d in p.destinations)
            badges = [f"{len(p.destinations)} destinasi",
                      f"berangkat {fmt(p.depart)}"]
            if n_pre:
                badges.append(f"{n_pre} urutan wajib")
            if sc.name.startswith("Mustahil"):
                badges.append("tidak ada solusi")
            bx = rect.x + 18
            for b in badges:
                f = app.font(12, True)
                bw = f.size(b)[0] + 16
                br = pygame.Rect(bx, rect.y + 46, bw, 22)
                tcol = RED if b == "tidak ada solusi" else ACCENT
                pygame.draw.rect(surf, darken(PANEL, 8), br, border_radius=11)
                pygame.draw.rect(surf, tcol, br, 1, border_radius=11)
                blit_text(surf, b, f, tcol, br.center, "center")
                bx += bw + 8
            draw_wrapped(surf, sc.description, app.font(13), MUTED,
                         rect.x + 18, rect.y + 78, cw - 36, max_lines=2)
            # tombol aksi
            btn_y = rect.y + ch - 42
            button(app, surf, (rect.x + 18, btn_y, 150, 30), "Visualisasi",
                   lambda s=sc: app.go("viz", scenario=_clone_scenario(s), objective="time"),
                   color=ACCENT, size=14)
            button(app, surf, (rect.x + 178, btn_y, 130, 30), "Bandingkan",
                   lambda s=sc: app.go("compare", scenario=_clone_scenario(s)),
                   color=ORANGE, size=14)
            button(app, surf, (rect.x + 318, btn_y, 120, 30), "Edit",
                   lambda s=sc: app.go("editor", scenario=_clone_scenario(s)),
                   color=PANEL_LIGHT, size=14, outline=True)
            # klik area kartu juga membuka visualisasi (tombol di atas tetap diprioritaskan)
            app.reg(rect, lambda s=sc: app.go("viz", scenario=_clone_scenario(s), objective="time"))

        blit_text(surf, "Klik kartu skenario untuk melihat animasi pencarian. Tekan Esc untuk kembali.",
                  app.font(13), MUTED, (34, H - 26))

    def _open_editor(self):
        self.app.go("editor", scenario=_clone_scenario(self.app.scenarios[0]))


def _clone_scenario(sc: Scenario) -> Scenario:
    p = sc.problem
    dests = [Destination(d.name, d.x, d.y, d.open, d.close, d.duration, tuple(d.prereq))
             for d in p.destinations]
    prob = Problem(p.start_name, p.start_x, p.start_y, p.depart, dests, p.speed_kmh, p.road_factor)
    return Scenario(sc.name, tuple(sc.world), prob, sc.description)


# ============================================================================
# Layar Visualisasi
# ============================================================================
STAT_KEYS = ("expand", "bb", "fc", "precedence", "violate", "solution")


class VizScreen:
    def __init__(self, app: App):
        self.app = app

    # -- siklus hidup -------------------------------------------------------
    def on_enter(self, scenario=None, objective=None, **kw):
        if scenario is not None:
            self.scenario = scenario
            self.objective = objective or "time"
        if not hasattr(self, "scenario"):
            self.scenario = self.app.scenarios[0]
            self.objective = "time"
        if objective is not None:
            self.objective = objective
        self._run()

    def _run(self):
        self.problem = self.scenario.problem
        self.result = solve(self.problem, objective=self.objective)
        self.trace = self.result.trace
        self.idx = 0
        self.acc = 0.0
        self.speed = 8.0
        self.paused = False
        self.done = len(self.trace) == 0
        self.cur_path: List[int] = []
        self.best_path: List[int] = []
        self.best_text = ""
        self.mark = None
        self.counts = {k: 0 for k in STAT_KEYS}
        self.log: List[str] = []
        self.flash = 0.0
        self.mv = MapView(self.app, MAP_RECT, self.scenario.world)
        if self.done:
            self._finalize()

    # -- kejadian trace -----------------------------------------------------
    def _apply(self, ev):
        kind, path, node, extra = ev
        D = self.problem.destinations
        self.counts[kind] = self.counts.get(kind, 0) + 1
        self.flash = 0.22
        if kind == "expand":
            self.cur_path = list(path)
            self.mark = ("expand", node, None)
            self.log.append(f"Kunjungi {D[node].name} -> selesai {fmt(extra)}")
        elif kind == "violate":
            self.cur_path = list(path)
            self.mark = ("violate", node, None)
            self.log.append(f"{D[node].name} ditolak: lewat jam tutup {fmt(D[node].close)}")
        elif kind == "precedence":
            self.cur_path = list(path)
            self.mark = ("precedence", node, None)
            self.log.append(f"{D[node].name} ditolak: prasyarat belum dikunjungi")
        elif kind == "fc":
            self.cur_path = list(path)
            self.mark = ("fc", node, extra)
            self.log.append(f"Coba {D[extra].name}: FC gagal - {D[node].name} tak akan sempat "
                            f"sebelum {fmt(D[node].close)}")
        elif kind == "bb":
            self.cur_path = list(path)
            self.mark = ("bb", None, None)
            self.log.append("Branch & Bound: batas bawah >= solusi terbaik -> pangkas cabang")
        elif kind == "solution":
            self.best_path = list(path)
            if self.objective == "distance":
                self.best_text = f"jarak {extra:.1f} km"
                self.log.append(f"Solusi lengkap baru: jarak {extra:.1f} km")
            else:
                self.best_text = f"selesai {fmt(extra)}"
                self.log.append(f"Solusi lengkap baru: selesai {fmt(extra)}")
            self.mark = ("solution", None, None)
        if len(self.log) > 60:
            self.log = self.log[-60:]

    def _finalize(self):
        """Selesai membaca trace (termasuk kasus trace terpotong)."""
        if self.result.feasible and not self.best_path and self.result.order:
            self.best_path = list(self.result.order)
        if self.result.feasible and not self.best_text:
            if self.objective == "distance":
                self.best_text = f"jarak {self.result.total_distance:.1f} km"
            else:
                self.best_text = f"selesai {fmt(self.result.finish)}"
        self.done = True
        self.mark = None
        self.cur_path = []

    def _advance(self, n):
        n = min(n, 6000)
        while n > 0 and self.idx < len(self.trace):
            self._apply(self.trace[self.idx])
            self.idx += 1
            n -= 1
        if self.idx >= len(self.trace):
            self._finalize()

    def _jump_end(self):
        while self.idx < len(self.trace):
            kind, path, node, extra = self.trace[self.idx]
            self.counts[kind] = self.counts.get(kind, 0) + 1
            if kind == "solution":
                self.best_path = list(path)
                if self.objective == "distance":
                    self.best_text = f"jarak {extra:.1f} km"
                else:
                    self.best_text = f"selesai {fmt(extra)}"
            self.idx += 1
        self._finalize()

    # -- input --------------------------------------------------------------
    def handle_event(self, e):
        if e.type != pygame.KEYDOWN:
            return False
        if e.key == pygame.K_SPACE:
            if self.done:
                self._run()
            else:
                self.paused = not self.paused
        elif e.key == pygame.K_RIGHT:
            if not self.done:
                self.paused = True
                self._advance(1)
        elif e.key == pygame.K_UP:
            self.speed = min(4096.0, self.speed * 2)
        elif e.key == pygame.K_DOWN:
            self.speed = max(0.5, self.speed / 2)
        elif e.key == pygame.K_END:
            self._jump_end()
        elif e.key == pygame.K_r:
            self._run()
        return False

    def update(self, dt):
        if self.flash > 0:
            self.flash = max(0.0, self.flash - dt)
        if self.paused or self.done:
            return
        self.acc += dt * self.speed
        n = int(self.acc)
        if n > 0:
            self.acc -= n
            self._advance(n)

    # -- gambar -------------------------------------------------------------
    def draw(self, surf):
        app = self.app
        self.mv = MapView(app, MAP_RECT, self.scenario.world)
        self._draw_topbar(surf)
        self._draw_map(surf)
        self._draw_ctrl(surf)
        self._draw_panel(surf)

    def _draw_topbar(self, surf):
        app = self.app
        pygame.draw.rect(surf, PANEL, (0, 0, W, TOP_H))
        pygame.draw.line(surf, PANEL_LINE, (0, TOP_H), (W, TOP_H))
        blit_text(surf, "Visualisasi CSP", app.font(20, True), WHITE, (18, 26), "midleft")
        blit_text(surf, self.scenario.name, app.font(15), MUTED, (182, 27), "midleft")
        # tombol kanan
        obj_label = "Objektif: Waktu Selesai" if self.objective == "time" else "Objektif: Jarak Tempuh"
        button(app, surf, (W - 512, 10, 190, 32), obj_label, self._toggle_objective,
               color=ACCENT if self.objective == "time" else ORANGE, size=13)
        button(app, surf, (W - 314, 10, 104, 32), "Bandingkan",
               lambda: app.go("compare", scenario=self.scenario), color=ORANGE, size=13)
        button(app, surf, (W - 202, 10, 88, 32), "Editor",
               lambda: app.go("editor", scenario=_clone_scenario(self.scenario)),
               color=PANEL_LIGHT, size=13, outline=True)
        button(app, surf, (W - 106, 10, 88, 32), "Menu",
               lambda: app.go("menu"), color=PANEL_LIGHT, size=13, outline=True)

    def _toggle_objective(self):
        self.objective = "distance" if self.objective == "time" else "time"
        self._run()

    def _draw_ctrl(self, surf):
        app = self.app
        panel(surf, CTRL_RECT, PANEL, 12)
        x, y = CTRL_RECT.x + 10, CTRL_RECT.y + 9
        toggle_label = "Lanjut" if not self.paused else "Jeda"
        if self.done:
            toggle_label = "Ulangi"
        button(app, surf, (x, y, 92, 34), toggle_label, self._toggle_pause, color=GREEN, size=14)
        button(app, surf, (x + 100, y, 86, 34), "Langkah", self._step,
               color=PANEL_LIGHT, size=14, outline=True, enabled=not self.done)
        button(app, surf, (x + 194, y, 44, 34), "x2", self._faster, color=PANEL_LIGHT,
               size=14, outline=True)
        button(app, surf, (x + 244, y, 44, 34), "/2", self._slower, color=PANEL_LIGHT,
               size=14, outline=True)
        blit_text(surf, f"{self.speed:g} langkah/dtk", app.font(13), MUTED, (x + 300, y + 17), "midleft")
        button(app, surf, (CTRL_RECT.right - 116, y, 106, 34), "Ke Akhir", self._jump_end,
               color=ACCENT, size=14, enabled=not self.done)

    def _draw_map(self, surf):
        app = self.app
        mv = self.mv
        mv.draw_bg(surf)
        p = self.problem
        D = p.destinations
        start_px = mv.to_px(p.start_x, p.start_y)

        # rute solusi terbaik (hijau)
        if self.best_path:
            pts = [start_px] + [mv.to_px(D[i].x, D[i].y) for i in self.best_path]
            draw_polyline(surf, pts, (52, 128, 84), 7)
            draw_polyline(surf, pts, GREEN, 3)

        # rute eksplorasi saat ini (biru)
        if self.cur_path:
            pts = [start_px] + [mv.to_px(D[i].x, D[i].y) for i in self.cur_path]
            draw_polyline(surf, pts, ACCENT, 4)

        # sorotan langkah terakhir
        ring = None
        ring2 = None
        if self.mark:
            kind, node, attempted = self.mark
            col = {"expand": ACCENT, "violate": RED, "precedence": PURPLE,
                   "fc": AMBER, "bb": (150, 160, 175)}.get(kind)
            if kind in ("violate", "precedence"):
                if self.cur_path:
                    last = mv.to_px(D[self.cur_path[-1]].x, D[self.cur_path[-1]].y)
                else:
                    last = start_px
                att = mv.to_px(D[node].x, D[node].y)
                dashed_line(surf, col, last, att, 3)
                ring = (node, col)
            elif kind == "fc":
                if self.cur_path:
                    last = mv.to_px(D[self.cur_path[-1]].x, D[self.cur_path[-1]].y)
                else:
                    last = start_px
                att = mv.to_px(D[attempted].x, D[attempted].y)
                dashed_line(surf, AMBER, last, att, 3)
                ring = (node, AMBER)          # culprit
                ring2 = (attempted, AMBER)    # yang dicoba
            elif kind == "expand":
                ring = (node, ACCENT)
            elif kind == "bb":
                if self.cur_path:
                    ring = (self.cur_path[-1], (150, 160, 175))
        # marker destinasi
        hover_dest = None
        for i, d in enumerate(D):
            px, py = mv.to_px(d.x, d.y)
            number = self.cur_path.index(i) + 1 if i in self.cur_path else None
            rcol = None
            if ring and ring[0] == i:
                rcol = ring[1]
            elif ring2 and ring2[0] == i:
                rcol = ring2[1]
            draw_marker(app, surf, px, py, icon_for(d.name), 46, ring=rcol, number=number)
            if math.hypot(app.mouse[0] - px, app.mouse[1] - py) <= 26:
                hover_dest = i
        # marker start
        draw_marker(app, surf, start_px[0], start_px[1], icon_for(p.start_name, start=True), 50,
                    ring=None)
        blit_text(surf, p.start_name, app.font(12, True), WHITE,
                  (start_px[0] + 26, start_px[1] + 20), "midleft")

        # legenda kecil
        lr = pygame.Rect(mv.fit.x + 8, mv.fit.bottom - 54, 226, 46)
        panel(surf, lr, (18, 22, 30), 8, (70, 80, 98))
        f = app.font(12)
        pygame.draw.line(surf, ACCENT, (lr.x + 10, lr.y + 14), (lr.x + 32, lr.y + 14), 4)
        blit_text(surf, "rute eksplorasi", f, TEXT, (lr.x + 38, lr.y + 7))
        pygame.draw.line(surf, GREEN, (lr.x + 10, lr.y + 32), (lr.x + 32, lr.y + 32), 4)
        blit_text(surf, "solusi terbaik", f, TEXT, (lr.x + 38, lr.y + 25))
        blit_text(surf, f"berangkat {fmt(p.depart)}", f, MUTED, (lr.right - 10, lr.y + 23), "midright")

        # tooltip
        if hover_dest is not None:
            d = D[hover_dest]
            lines = [f"{d.name}  ({fmt(d.open)}-{fmt(d.close)}, {fmt_duration(d.duration)})"]
            if d.prereq:
                lines.append("Setelah: " + ", ".join(d.prereq))
            else:
                lines.append("Tanpa prasyarat")
            draw_tooltip(app, surf, app.mouse, lines)

    def _draw_panel(self, surf):
        app = self.app
        r = PANEL_RECT
        panel(surf, r, PANEL, 14)
        x = r.x + 16
        inner_w = r.w - 32
        y = r.y + 12

        blit_text(surf, "Statistik Pencarian", app.font(17, True), ACCENT, (x, y))
        status = "selesai" if self.done else ("jeda" if self.paused else "berjalan")
        scol = GREEN if self.done else (AMBER if self.paused else ACCENT)
        blit_text(surf, status, app.font(12, True), scol, (r.right - 16, y + 4), "topright")
        y += 28

        # progress bar
        total = max(1, len(self.trace))
        frac = 0.0 if not self.trace else (1.0 if self.done else self.idx / total)
        bar = pygame.Rect(x, y, inner_w, 8)
        pygame.draw.rect(surf, PANEL_LIGHT, bar, border_radius=4)
        if frac > 0:
            pygame.draw.rect(surf, ACCENT, (bar.x, bar.y, int(bar.w * frac), bar.h), border_radius=4)
        y += 12
        blit_text(surf, f"langkah {self.idx}/{len(self.trace)}"
                        + (" (trace terpotong)" if self.result.trace_truncated else ""),
                  app.font(11), MUTED, (x, y))
        y += 20

        rows = [
            ("Simpul dikunjungi", self.counts["expand"], ACCENT),
            ("Pangkas B&B", self.counts["bb"], (170, 180, 195)),
            ("Pangkas Forward Checking", self.counts["fc"], AMBER),
            ("Pangkas prasyarat", self.counts["precedence"], PURPLE),
            ("Pelanggaran jam tutup", self.counts["violate"], RED),
            ("Solusi lengkap ditemukan", self.counts["solution"], GREEN),
        ]
        for label, val, col in rows:
            blit_text(surf, label, app.font(14), TEXT, (x, y))
            blit_text(surf, str(val), app.font(14, True), col, (r.right - 18, y), "topright")
            y += 23
        y += 8

        # solusi terbaik sejauh ini
        pygame.draw.line(surf, PANEL_LINE, (x, y), (r.right - 16, y))
        y += 8
        blit_text(surf, "Solusi Terbaik Sejauh Ini", app.font(14, True), GREEN, (x, y))
        y += 22
        if self.best_path:
            names = " -> ".join(self.problem.destinations[i].name for i in self.best_path)
            y = draw_wrapped(surf, names, app.font(12), TEXT, x, y, inner_w, 16, max_lines=2)
            blit_text(surf, self.best_text, app.font(13, True), GREEN, (x, y + 1))
            y += 20
        else:
            blit_text(surf, "belum ada", app.font(12), MUTED, (x, y))
            y += 20

        pygame.draw.line(surf, PANEL_LINE, (x, y), (r.right - 16, y))
        y += 8

        # bawah: log saat berjalan, hasil akhir saat selesai
        if not self.done:
            blit_text(surf, "Log Langkah", app.font(14, True), ACCENT, (x, y))
            y += 22
            recent = []
            for line in self.log[-4:]:
                recent.extend(wrap_lines(app.font(12), line, inner_w))
            for ln in recent[-4:]:
                blit_text(surf, ln, app.font(12), TEXT, (x, y))
                y += 17
            return

        res: SolveResult = self.result
        if res.timed_out:
            blit_text(surf, "Batas waktu tercapai - hasil mungkin belum optimal.",
                      app.font(12, True), AMBER, (x, y))
            y += 20
        if res.feasible:
            blit_text(surf, "Rute Akhir", app.font(14, True), GREEN, (x, y))
            y += 22
            f = app.font(12)
            cols_x = [x, x + 26, x + 168, x + 232, x + 300]
            for cx, htxt in zip(cols_x, ["#", "Destinasi", "Tiba", "Selesai", "Tunggu"]):
                blit_text(surf, htxt, app.font(11, True), MUTED, (cx, y))
            y += 18
            max_rows = 9
            for k, s in enumerate(res.stops[:max_rows], 1):
                blit_text(surf, str(k), f, MUTED, (cols_x[0], y))
                blit_text(surf, _fit(f, s.name, 136), f, TEXT, (cols_x[1], y))
                blit_text(surf, fmt(s.arrive), f, TEXT, (cols_x[2], y))
                blit_text(surf, fmt(s.finish), f, GREEN if k == len(res.stops) else TEXT,
                          (cols_x[3], y))
                blit_text(surf, f"{s.wait}m" if s.wait else "-", f, MUTED, (cols_x[4], y))
                y += 19
            if len(res.stops) > max_rows:
                blit_text(surf, f"... dan {len(res.stops) - max_rows} lagi", f, MUTED, (x, y))
                y += 19
            y += 4
            summary = (f"Selesai {fmt(res.finish)} | total {fmt_duration(res.total_time)} | "
                       f"jarak {res.total_distance:.1f} km")
            draw_wrapped(surf, summary, app.font(12, True), WHITE, x, y, inner_w, 16)
            y += 20
            blit_text(surf, f"DFS total: {res.nodes} simpul | waktu {res.elapsed * 1000:.1f} ms",
                      app.font(11), MUTED, (x, y))
        else:
            blit_text(surf, "TIDAK ADA RUTE VALID", app.font(16, True), RED, (x, y))
            y += 26
            for nm, why in res.failures[:4]:
                y = draw_wrapped(surf, f"- {nm}: {why}", app.font(12), TEXT, x, y, inner_w, 16)
                y += 4
            if len(res.failures) > 4:
                blit_text(surf, f"(+{len(res.failures) - 4} penyebab lain)", app.font(11), MUTED,
                          (x, y))
                y += 16
            blit_text(surf, f"DFS total: {res.nodes} simpul | waktu {res.elapsed * 1000:.1f} ms",
                      app.font(11), MUTED, (x, y))

    # -- aksi tombol --------------------------------------------------------
    def _toggle_pause(self):
        if self.done:
            self._run()
        else:
            self.paused = not self.paused

    def _step(self):
        if not self.done:
            self.paused = True
            self._advance(1)

    def _faster(self):
        self.speed = min(4096.0, self.speed * 2)

    def _slower(self):
        self.speed = max(0.5, self.speed / 2)


def _fit(font, text, max_w):
    if font.size(text)[0] <= max_w:
        return text
    while text and font.size(text + "…")[0] > max_w:
        text = text[:-1]
    return text + "…"


# ============================================================================
# Layar Editor
# ============================================================================
class EditorScreen:
    MAX_DEST = 10
    STEP = 15

    def __init__(self, app: App):
        self.app = app
        self.scenario: Optional[Scenario] = None
        self.world = (28, 20)
        self.start_name = "Hotel"
        self.start_x, self.start_y = 14.0, 10.0
        self.depart = 8 * 60
        self.speed = 30.0
        self.road_factor = 1.3
        self.dests: List[Destination] = []
        self.selected: Optional[int] = None
        self.drag = None
        self.message = ""
        self.mv: Optional[MapView] = None

    def on_enter(self, scenario=None, **kw):
        if scenario is not None:
            self._load(scenario)
        elif not self.dests:
            self._load(self.app.scenarios[0])

    def _load(self, sc: Scenario):
        sc = _clone_scenario(sc)
        self.scenario = sc
        self.world = tuple(sc.world)
        p = sc.problem
        self.start_name = p.start_name
        self.start_x, self.start_y = p.start_x, p.start_y
        self.depart = p.depart
        self.speed = p.speed_kmh
        self.road_factor = p.road_factor
        self.dests = p.destinations
        self.selected = 0 if self.dests else None
        self.drag = None
        self.message = ""
        self.mv = MapView(self.app, MAP_RECT, self.world)

    # -- model helpers ------------------------------------------------------
    def _build_problem(self) -> Problem:
        dests = [Destination(d.name, d.x, d.y, d.open, d.close, d.duration, tuple(d.prereq))
                 for d in self.dests]
        return Problem(self.start_name, self.start_x, self.start_y, self.depart, dests,
                       self.speed, self.road_factor)

    def _build_scenario(self) -> Scenario:
        return Scenario("Skenario Kustom", tuple(self.world), self._build_problem(),
                        "Skenario buatan pengguna dari editor.")

    def _unique_name(self):
        names = {d.name for d in self.dests}
        k = 1
        while f"Dest {k}" in names:
            k += 1
        return f"Dest {k}"

    def _add_dest(self, wx, wy):
        if len(self.dests) >= self.MAX_DEST:
            self.message = f"Maksimal {self.MAX_DEST} destinasi."
            return
        d = Destination(self._unique_name(), round(wx, 1), round(wy, 1), 8 * 60, 16 * 60, 60, ())
        self.dests.append(d)
        self.selected = len(self.dests) - 1
        self.message = ""

    def _delete_selected(self):
        if self.selected is None or not (0 <= self.selected < len(self.dests)):
            return
        gone = self.dests[self.selected].name
        self.drag = None
        self.dests.pop(self.selected)
        for d in self.dests:
            if gone in d.prereq:
                d.prereq = tuple(p for p in d.prereq if p != gone)
        self.selected = min(self.selected, len(self.dests) - 1) if self.dests else None
        self.message = f"'{gone}' dihapus."

    def _toggle_prereq(self, owner_idx, prereq_name):
        d = self.dests[owner_idx]
        pr = set(d.prereq)
        if prereq_name in pr:
            pr.remove(prereq_name)
        else:
            pr.add(prereq_name)
        d.prereq = tuple(sorted(pr))

    def _run_viz(self):
        prob = self._build_problem()
        errs = prob.validate()
        if errs:
            self.message = errs[0]
            return
        self.app.go("viz", scenario=self._build_scenario(), objective="time")

    def _run_compare(self):
        prob = self._build_problem()
        errs = prob.validate()
        if errs:
            self.message = errs[0]
            return
        self.app.go("compare", scenario=self._build_scenario())

    # -- input --------------------------------------------------------------
    def handle_event(self, e):
        if self.mv is None:
            return False
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_DELETE:
                self._delete_selected()
                return True
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if not MAP_RECT.collidepoint(e.pos):
                return False
            # cari marker terdekat
            best = None
            best_d = 24.0
            spx = self.mv.to_px(self.start_x, self.start_y)
            d0 = math.hypot(e.pos[0] - spx[0], e.pos[1] - spx[1])
            if d0 < best_d:
                best, best_d = "start", d0
            for i, d in enumerate(self.dests):
                px, py = self.mv.to_px(d.x, d.y)
                di = math.hypot(e.pos[0] - px, e.pos[1] - py)
                if di < best_d:
                    best, best_d = i, di
            if best is None:
                wx, wy = self.mv.to_world(e.pos[0], e.pos[1])
                if self.mv.inside_world(wx, wy):
                    self._add_dest(wx, wy)
                    self.drag = self.selected
                return True
            if best == "start":
                self.drag = "start"
            else:
                self.selected = best
                self.drag = best
            return True
        if e.type == pygame.MOUSEMOTION and self.drag is not None:
            wx, wy = self.mv.to_world(e.pos[0], e.pos[1])
            wx = min(max(wx, 0.0), self.world[0])
            wy = min(max(wy, 0.0), self.world[1])
            if self.drag == "start":
                self.start_x, self.start_y = round(wx, 1), round(wy, 1)
            elif isinstance(self.drag, int) and 0 <= self.drag < len(self.dests):
                d = self.dests[self.drag]
                d.x, d.y = round(wx, 1), round(wy, 1)
            return True
        if e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            if self.drag is not None:
                self.drag = None
                return True
        return False

    def update(self, dt):
        pass

    # -- gambar -------------------------------------------------------------
    def draw(self, surf):
        app = self.app
        self.mv = MapView(app, MAP_RECT, self.world)
        self._draw_topbar(surf)
        self._draw_map(surf)
        self._draw_ctrl(surf)
        self._draw_panel(surf)

    def _draw_topbar(self, surf):
        app = self.app
        pygame.draw.rect(surf, PANEL, (0, 0, W, TOP_H))
        pygame.draw.line(surf, PANEL_LINE, (0, TOP_H), (W, TOP_H))
        blit_text(surf, "Editor Skenario", app.font(20, True), WHITE, (18, 26), "midleft")
        blit_text(surf, "susun destinasi, jendela waktu, dan prasyarat", app.font(14), MUTED,
                  (190, 27), "midleft")
        button(app, surf, (W - 370, 10, 120, 32), "Visualisasi", self._run_viz,
               color=GREEN, size=13)
        button(app, surf, (W - 242, 10, 112, 32), "Bandingkan", self._run_compare,
               color=ORANGE, size=13)
        button(app, surf, (W - 122, 10, 104, 32), "Menu", lambda: app.go("menu"),
               color=PANEL_LIGHT, size=13, outline=True)

    def _draw_map(self, surf):
        app = self.app
        mv = self.mv
        mv.draw_bg(surf)
        spx = mv.to_px(self.start_x, self.start_y)
        # garis prasyarat untuk destinasi terpilih
        if self.selected is not None and 0 <= self.selected < len(self.dests):
            sel = self.dests[self.selected]
            tpx = mv.to_px(sel.x, sel.y)
            for pn in sel.prereq:
                for d in self.dests:
                    if d.name == pn:
                        ppx = mv.to_px(d.x, d.y)
                        dashed_line(surf, PURPLE, ppx, tpx, 3)
                        break
        # marker start
        draw_marker(app, surf, spx[0], spx[1], icon_for(self.start_name, start=True), 48)
        blit_text(surf, f"{self.start_name} {fmt(self.depart)}", app.font(12, True), WHITE,
                  (spx[0], spx[1] + 30), "midtop")
        # marker destinasi
        hover_dest = None
        for i, d in enumerate(self.dests):
            px, py = mv.to_px(d.x, d.y)
            ring = ACCENT if i == self.selected else None
            draw_marker(app, surf, px, py, icon_for(d.name), 46, ring=ring, number=i + 1)
            if math.hypot(app.mouse[0] - px, app.mouse[1] - py) <= 24:
                hover_dest = i
        if hover_dest is not None and hover_dest != self.selected:
            d = self.dests[hover_dest]
            draw_tooltip(app, surf, app.mouse, [f"{d.name}: {fmt(d.open)}-{fmt(d.close)}",
                                                f"durasi {fmt_duration(d.duration)}"])

    def _draw_ctrl(self, surf):
        app = self.app
        panel(surf, CTRL_RECT, PANEL, 12)
        blit_text(surf, "Klik peta = tambah destinasi  |  Seret ikon = pindah  |  Del = hapus  |  "
                        "Esc = menu", app.font(13), MUTED, (CTRL_RECT.x + 16, CTRL_RECT.y + 17), "midleft")
        button(app, surf, (CTRL_RECT.right - 208, CTRL_RECT.y + 9, 96, 34), "Kosongkan",
               self._clear, color=PANEL_LIGHT, size=13, outline=True)
        button(app, surf, (CTRL_RECT.right - 104, CTRL_RECT.y + 9, 94, 34), "Muat Contoh",
               self._load_sample, color=ACCENT, size=13)

    def _clear(self):
        self.dests = []
        self.selected = None
        self.drag = None
        self.message = "Peta dikosongkan."

    def _load_sample(self):
        self._load(self.app.scenarios[0])
        self.message = "Contoh dimuat."

    def _step_field(self, owner, field, delta):
        if owner == "start":
            self.depart = max(0, min(23 * 60 + 45, self.depart + delta))
            return
        d = self.dests[owner]
        if field == "open":
            d.open = max(0, min(d.close, d.open + delta))
        elif field == "close":
            d.close = min(24 * 60, max(d.open, d.close + delta))
        elif field == "duration":
            d.duration = max(15, d.duration + delta)

    def _draw_panel(self, surf):
        app = self.app
        r = PANEL_RECT
        panel(surf, r, PANEL, 14)
        x = r.x + 16
        iw = r.w - 32
        y = r.y + 12

        # --- titik awal
        blit_text(surf, "Titik Awal", app.font(14, True), ACCENT, (x, y))
        y += 22
        blit_text(surf, f"{self.start_name} ({self.start_x:.1f}, {self.start_y:.1f}) km",
                  app.font(13), TEXT, (x, y))
        blit_text(surf, "Berangkat", app.font(13), MUTED, (x, y + 22))
        self._time_stepper(surf, x + 76, y + 17, "start", "depart", self.depart)
        y += 52

        pygame.draw.line(surf, PANEL_LINE, (x, y), (r.right - 16, y))
        y += 8

        # --- daftar destinasi
        blit_text(surf, f"Destinasi ({len(self.dests)}/{self.MAX_DEST})", app.font(14, True),
                  ACCENT, (x, y))
        y += 22
        bw = (iw - 8) // 2
        for i, d in enumerate(self.dests[:self.MAX_DEST]):
            c, row = i % 2, i // 2
            brect = pygame.Rect(x + c * (bw + 8), y + row * 30, bw, 26)
            sel = i == self.selected
            bg = ACCENT if sel else PANEL_LIGHT
            hover = brect.collidepoint(app.mouse)
            if hover and not sel:
                bg = lighten(PANEL_LIGHT, 22)
            pygame.draw.rect(surf, bg, brect, border_radius=8)
            blit_text(surf, _fit(app.font(12, sel), f"{i + 1}. {d.name}", bw - 16),
                      app.font(12, sel), WHITE if sel else TEXT,
                      (brect.x + 8, brect.centery), "midleft")
            app.reg(brect, lambda idx=i: self._select(idx))
        rows = max(1, (len(self.dests) + 1) // 2)
        y += rows * 30 + 6

        pygame.draw.line(surf, PANEL_LINE, (x, y), (r.right - 16, y))
        y += 8

        # --- inspector destinasi terpilih
        if self.selected is not None and 0 <= self.selected < len(self.dests):
            d = self.dests[self.selected]
            blit_text(surf, d.name, app.font(16, True), WHITE, (x, y))
            blit_text(surf, f"#{self.selected + 1}", app.font(13), MUTED, (r.right - 16, y + 2),
                      "topright")
            y += 26
            blit_text(surf, "Jam Buka", app.font(13), MUTED, (x, y + 4))
            self._time_stepper(surf, x + 100, y, self.selected, "open", d.open)
            y += 32
            blit_text(surf, "Jam Tutup", app.font(13), MUTED, (x, y + 4))
            self._time_stepper(surf, x + 100, y, self.selected, "close", d.close)
            y += 32
            blit_text(surf, "Durasi", app.font(13), MUTED, (x, y + 4))
            self._dur_stepper(surf, x + 100, y, self.selected, d.duration)
            y += 36
            blit_text(surf, "Prasyarat (harus dikunjungi lebih dulu):", app.font(12, True), PURPLE,
                      (x, y))
            y += 20
            others = [o for o in self.dests if o.name != d.name]
            if not others:
                blit_text(surf, "(belum ada destinasi lain)", app.font(12), MUTED, (x, y))
                y += 26
            else:
                tw = (iw - 12) // 3
                for k, o in enumerate(others):
                    c, row = k % 3, k // 3
                    trect = pygame.Rect(x + c * (tw + 6), y + row * 27, tw, 23)
                    on = o.name in d.prereq
                    hover = trect.collidepoint(app.mouse)
                    bg = PURPLE if on else (lighten(PANEL_LIGHT, 20) if hover else PANEL_LIGHT)
                    pygame.draw.rect(surf, bg, trect, border_radius=7)
                    if on:
                        pygame.draw.rect(surf, lighten(PURPLE, 30), trect, 1, border_radius=7)
                    blit_text(surf, _fit(app.font(11, on), o.name, tw - 10), app.font(11, on),
                              WHITE if on else TEXT, trect.center, "center")
                    app.reg(trect, lambda owner=self.selected, pn=o.name: self._toggle_prereq(owner, pn))
                trows = (len(others) + 2) // 3
                y += trows * 27 + 4
            y += 4
            button(app, surf, (x, y, 160, 30), "Hapus Destinasi", self._delete_selected,
                   color=RED, size=13)
            y += 38
        else:
            blit_text(surf, "Klik peta untuk menambah destinasi,", app.font(13), MUTED, (x, y))
            blit_text(surf, "atau pilih destinasi di daftar.", app.font(13), MUTED, (x, y + 18))
            y += 48

        # --- validasi / pesan
        errs = self._build_problem().validate()
        if errs:
            for e in errs[:2]:
                y = draw_wrapped(surf, "! " + e, app.font(12, True), RED, x, y, iw, 15, max_lines=2)
                y += 2
        elif self.message:
            draw_wrapped(surf, self.message, app.font(12), AMBER, x, y, iw, 15, max_lines=2)

    def _select(self, idx):
        self.selected = idx
        self.message = ""

    def _time_stepper(self, surf, x, y, owner, field, value):
        app = self.app
        button(app, surf, (x, y, 28, 26), "-", lambda o=owner, f=field: self._step_field(o, f, -self.STEP),
               color=PANEL_LIGHT, size=16, outline=True)
        blit_text(surf, fmt(value), app.font(15, True), WHITE, (x + 68, y + 13), "center")
        button(app, surf, (x + 108, y, 28, 26), "+", lambda o=owner, f=field: self._step_field(o, f, self.STEP),
               color=PANEL_LIGHT, size=16, outline=True)

    def _dur_stepper(self, surf, x, y, owner, value):
        app = self.app
        button(app, surf, (x, y, 28, 26), "-",
               lambda o=owner: self._step_field(o, "duration", -self.STEP),
               color=PANEL_LIGHT, size=16, outline=True)
        blit_text(surf, fmt_duration(value), app.font(15, True), WHITE, (x + 68, y + 13), "center")
        button(app, surf, (x + 108, y, 28, 26), "+",
               lambda o=owner: self._step_field(o, "duration", self.STEP),
               color=PANEL_LIGHT, size=16, outline=True)


# ============================================================================
# Layar Perbandingan
# ============================================================================
class CompareScreen:
    def __init__(self, app: App):
        self.app = app
        self.scenario: Optional[Scenario] = None
        self.rt = self.rd = None
        self.bt = self.bd = None
        self.bf_err = None

    def on_enter(self, scenario=None, **kw):
        if scenario is not None:
            self.scenario = scenario
        if self.scenario is None:
            self.scenario = _clone_scenario(self.app.scenarios[0])
        p = self.scenario.problem
        self.rt, self.rd = compare_objectives(p, time_limit=10.0)
        self.bt = self.bd = None
        self.bf_err = None
        if len(p.destinations) <= 8 and not p.validate():
            try:
                self.bt = brute_force_solve(p, objective="time")
                self.bd = brute_force_solve(p, objective="distance")
            except ValueError as ex:
                self.bf_err = str(ex)
        else:
            self.bf_err = "brute force tidak dihitung (n > 8 atau model tidak valid)"

    def handle_event(self, e):
        return False

    def update(self, dt):
        pass

    def draw(self, surf):
        app = self.app
        pygame.draw.rect(surf, PANEL, (0, 0, W, TOP_H))
        pygame.draw.line(surf, PANEL_LINE, (0, TOP_H), (W, TOP_H))
        blit_text(surf, "Perbandingan", app.font(20, True), WHITE, (18, 26), "midleft")
        blit_text(surf, self.scenario.name, app.font(15), MUTED, (160, 27), "midleft")
        button(app, surf, (W - 122, 10, 104, 32), "Menu", lambda: app.go("menu"),
               color=PANEL_LIGHT, size=13, outline=True)

        same = (self.rt.feasible and self.rd.feasible and self.rt.order == self.rd.order)
        if self.rt.feasible and self.rd.feasible:
            note = "Rute kedua objektif SAMA" if same else "Rute kedua objektif BERBEDA"
            ncol = GREEN if same else AMBER
            blit_text(surf, note, app.font(14, True), ncol, (W // 2 - 100, 26), "midright")

        col_w = 616
        self._draw_column(surf, pygame.Rect(16, 64, col_w, 642), "Waktu Selesai", "min finish",
                          self.rt, self.bt, ACCENT, "time")
        self._draw_column(surf, pygame.Rect(16 + col_w + 16, 64, col_w, 642), "Jarak Tempuh",
                          "min jarak", self.rd, self.bd, ORANGE, "distance")

    def _draw_column(self, surf, r, title, subtitle, res: SolveResult, bres: Optional[SolveResult],
                     col, objective):
        app = self.app
        panel(surf, r, PANEL, 14)
        x = r.x + 12
        iw = r.w - 24
        y = r.y + 10

        pygame.draw.rect(surf, darken(col, 120), (x, y, iw, 34), border_radius=9)
        blit_text(surf, title, app.font(16, True), col, (x + 12, y + 17), "midleft")
        blit_text(surf, subtitle, app.font(12), MUTED, (x + iw - 12, y + 17), "midright")
        y += 42

        # mini map
        map_rect = pygame.Rect(x, y, iw, 300)
        mv = MapView(app, map_rect, self.scenario.world)
        mv.draw_bg(surf)
        p = self.scenario.problem
        D = p.destinations
        spx = mv.to_px(p.start_x, p.start_y)
        if res.feasible and res.order:
            pts = [spx] + [mv.to_px(D[i].x, D[i].y) for i in res.order]
            draw_polyline(surf, pts, col, 4)
        draw_marker(app, surf, spx[0], spx[1], icon_for(p.start_name, start=True), 36)
        hover = None
        for i, d in enumerate(D):
            px, py = mv.to_px(d.x, d.y)
            num = None
            if res.feasible and i in res.order:
                num = res.order.index(i) + 1
            draw_marker(app, surf, px, py, icon_for(d.name), 34, number=num)
            if math.hypot(app.mouse[0] - px, app.mouse[1] - py) <= 22:
                hover = i
        if hover is not None:
            d = D[hover]
            draw_tooltip(app, surf, app.mouse,
                         [f"{d.name} ({fmt(d.open)}-{fmt(d.close)}, {fmt_duration(d.duration)})"])
        y += 308

        f13 = app.font(13)
        f13b = app.font(13, True)
        if res.feasible:
            route = " -> ".join(D[i].name for i in res.order) if res.order else "(rute kosong)"
            blit_text(surf, "Rute:", app.font(12, True), MUTED, (x, y))
            y += 16
            y = draw_wrapped(surf, route, f13, TEXT, x, y, iw, 16, max_lines=3)
            y += 4
            items = [
                ("Selesai", fmt(res.finish)),
                ("Total waktu", fmt_duration(res.total_time)),
                ("Total jarak", f"{res.total_distance:.1f} km"),
                ("CSP", f"{res.nodes} simpul | B&B {res.pruned_bb} | FC {res.pruned_fc} | "
                        f"prasyarat {res.pruned_precedence} | pelanggaran {res.pruned_violation}"),
            ]
            for label, val in items:
                blit_text(surf, label, app.font(12), MUTED, (x, y))
                blit_text(surf, val, f13b, WHITE, (x + 86, y - 1))
                y += 20
            if res.timed_out:
                blit_text(surf, "batas waktu tercapai", app.font(11, True), AMBER, (x, y))
                y += 16
        else:
            blit_text(surf, "Tidak ada rute valid.", f13b, RED, (x, y))
            y += 20
            for nm, why in res.failures[:2]:
                y = draw_wrapped(surf, f"- {nm}: {why}", app.font(11), TEXT, x, y, iw, 14, max_lines=2)
                y += 2
        # brute force
        if bres is not None:
            info = (f"Brute force: {bres.nodes} permutasi, {bres.elapsed * 1000:.1f} ms"
                    + (f" | CSP {res.elapsed * 1000:.1f} ms" if res.feasible == bres.feasible else ""))
            blit_text(surf, info, app.font(11), MUTED, (x, y))
        elif self.bf_err:
            blit_text(surf, self.bf_err, app.font(11), MUTED, (x, y))
        # tombol visualisasi
        button(app, surf, (x, r.bottom - 46, 210, 34),
               "Lihat Visualisasi", lambda o=objective: app.go(
                   "viz", scenario=_clone_scenario(self.scenario), objective=o),
               color=col, size=14)


# ============================================================================
# Selftest (tanpa jendela)
# ============================================================================
def selftest(save_dir=None):
    # aset lengkap: semua aturan ikon + peta + ikon hotel harus ada
    for kw, fname in ICON_RULES:
        assert os.path.exists(os.path.join(ASSETS_DIR, fname)), f"aset hilang: {fname}"
        assert icon_for(f"Kota {kw}") == fname
    assert os.path.exists(os.path.join(ASSETS_DIR, "icon_hotel.png"))
    assert os.path.exists(os.path.join(ASSETS_DIR, "icon_pin.png"))
    assert os.path.exists(os.path.join(ASSETS_DIR, "map_bg.png"))
    app = App(headless=True)
    if save_dir:
        os.makedirs(save_dir, exist_ok=True)

    def render(tag=None, seconds=0.0, frames=1):
        for _ in range(frames):
            app.step_frame(seconds / max(1, frames))
        if save_dir and tag:
            pygame.image.save(app.surf, os.path.join(save_dir, tag))

    # menu
    render("menu.png", frames=2)
    # viz setiap skenario, selesai cepat
    for i, sc in enumerate(app.scenarios):
        app.go("viz", scenario=_clone_scenario(sc), objective="time")
        render(f"viz_{i}_start.png", frames=2)
        app.current.update(0.5)            # beberapa langkah animasi
        render(f"viz_{i}_mid.png", frames=1)
        app.current._jump_end()
        render(f"viz_{i}_end.png")
    # viz objektif jarak pada skenario yang rutenya berbeda
    idx_diff = next(i for i, s in enumerate(app.scenarios) if "Jarak vs Waktu" in s.name)
    app.go("viz", scenario=_clone_scenario(app.scenarios[idx_diff]), objective="distance")
    app.current._jump_end()
    render("viz_distance_end.png")
    # editor: tambah, geser, pilih, prasyarat, hapus
    app.go("editor", scenario=_clone_scenario(app.scenarios[0]))
    render("editor.png", frames=2)
    ed = app.current
    n0 = len(ed.dests)
    ev = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(380, 400), button=1)
    ed.handle_event(ev)
    assert len(ed.dests) == n0 + 1, "klik peta seharusnya menambah destinasi"
    ed.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(420, 430), button=1,
                                       buttons=(1, 0, 0)))
    ed.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=(420, 430), button=1))
    assert ed.drag is None
    ed._toggle_prereq(ed.selected, ed.dests[0].name)
    assert ed.dests[0].name in ed.dests[ed.selected].prereq
    ed._delete_selected()
    assert len(ed.dests) == n0
    # prasyarat yang menunjuk destinasi terhapus ikut dibersihkan
    ed._add_dest(5, 5)
    ed._toggle_prereq(ed.selected, ed.dests[0].name)
    victim = ed.dests[ed.selected].name
    ed._toggle_prereq(0, victim)
    ed._delete_selected()
    assert all(victim not in dd.prereq for dd in ed.dests)
    render("editor_after.png")
    # compare untuk semua skenario (brute force hanya <= 8)
    for i, sc in enumerate(app.scenarios):
        app.go("compare", scenario=_clone_scenario(sc))
        render(f"compare_{i}.png", frames=2)
    print("selftest OK:", len(app.scenarios), "skenario, semua layar render tanpa error")


def main():
    if "--selftest" in sys.argv:
        save_dir = None
        if "--save" in sys.argv:
            save_dir = os.path.join(BASE_DIR, "screenshots")
        selftest(save_dir)
        return
    app = App()
    app.run()


if __name__ == "__main__":
    main()
