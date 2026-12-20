"""Uji antarmuka pygame tanpa jendela (event sintetis).

    python test_ui.py
Menguji alur Menu -> Visualisasi -> Perbandingan -> Editor -> kembali, termasuk
klik tombol (hotspot), keyboard, tambah/seret/hapus destinasi, prasyarat, dan
skenario kosong.
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

import pygame  # noqa: E402
import main  # noqa: E402


def run():
    app = main.App(headless=True)

    def frame(n=1, dt=0.0):
        for _ in range(n):
            app.step_frame(dt)

    def click(pos):
        app.mouse = pos
        app._dispatch(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1))
        app._dispatch(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=pos, button=1))

    def key(k):
        app._dispatch(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode='', scancode=0))

    def find_hot(pred):
        for r, cb in app.hot:
            if pred(r, cb):
                return r.center
        return None

    # Menu -> klik kartu pertama -> visualisasi
    frame()
    assert app.current_key == "menu"
    assert len(app.hot) >= 6 * 4
    click((350, 170))
    frame()
    assert app.current_key == "viz" and app.current.scenario.name == "Kota Lama Santai"

    # Kontrol keyboard visualisasi
    v = app.current
    assert v.idx == 0 and not v.done
    key(pygame.K_RIGHT)
    frame()
    assert v.idx == 1 and v.paused
    key(pygame.K_SPACE)
    frame()
    assert not v.paused
    s0 = v.speed
    key(pygame.K_UP)
    assert v.speed == s0 * 2
    key(pygame.K_DOWN)
    assert v.speed == s0
    frame(1, 1.0)
    assert v.idx > 1
    key(pygame.K_END)
    assert v.done and v.idx == len(v.trace) and v.best_path == v.result.order
    key(pygame.K_r)
    assert v.idx == 0 and not v.done

    # Ganti objektif lewat tombol top bar
    frame()
    tog = find_hot(lambda r, cb: r.y == 10 and r.x == main.W - 512)
    assert tog, "tombol objektif tidak ditemukan"
    click(tog)
    frame()
    assert v.objective == "distance" and v.result.objective == "distance"

    # Perbandingan
    cmp_btn = find_hot(lambda r, cb: r.y == 10 and r.x == main.W - 314)
    click(cmp_btn)
    frame()
    assert app.current_key == "compare"
    c = app.current
    assert c.rt is not None and c.rd is not None and c.bt is not None and c.bd is not None
    frame()
    vis = find_hot(lambda r, cb: r.y == 64 + 642 - 46)
    assert vis, "tombol Lihat Visualisasi tidak ditemukan"
    click(vis)
    frame()
    assert app.current_key == "viz"
    key(pygame.K_ESCAPE)
    frame()
    assert app.current_key == "menu"

    # Menu -> Editor lewat tombol hijau
    frame()
    ed_btn = find_hot(lambda r, cb: r.x == main.W - 220 and r.y == 30)
    assert ed_btn
    click(ed_btn)
    frame()
    assert app.current_key == "editor"
    ed = app.current
    n0 = len(ed.dests)

    # pilih destinasi #2 dari daftar
    frame()
    list_btns = [r for r, cb in app.hot if r.x >= 812 and r.height == 26 and r.width > 100]
    assert len(list_btns) == n0
    click(list_btns[1].center)
    frame()
    assert ed.selected == 1

    # tombol + jam buka (urutan stepper: depart -, depart +, open -, open +, ...)
    frame()
    steppers = [r for r, cb in app.hot if r.x >= 812 and r.width == 28 and r.height == 26]
    assert len(steppers) == 8
    old_open = ed.dests[ed.selected].open
    click(steppers[3].center)
    frame()
    assert ed.dests[ed.selected].open == old_open + ed.STEP

    # toggle prasyarat
    frame()
    pre_btns = [r for r, cb in app.hot if r.x >= 812 and r.height == 23]
    assert len(pre_btns) == n0 - 1
    click(pre_btns[0].center)
    frame()
    assert len(ed.dests[ed.selected].prereq) == 1
    click(pre_btns[0].center)
    frame()
    assert ed.dests[ed.selected].prereq == ()

    # klik peta kosong -> tambah destinasi, lalu seret, lalu hapus lewat tombol
    click((100, 130))
    frame()
    assert len(ed.dests) == n0 + 1 and ed.selected == n0 and ed.drag is None
    new_px, new_py = ed.mv.to_px(ed.dests[n0].x, ed.dests[n0].y)
    ed.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(new_px, new_py), button=1))
    assert ed.drag == n0
    ed.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(150, 180), button=1,
                                       buttons=(1, 0, 0)))
    ed.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=(150, 180), button=1))
    assert ed.drag is None
    frame()
    dels = [r for r, cb in app.hot if r.x == 812 + 16 and r.height == 30 and r.width == 160]
    assert dels
    click(dels[0].center)
    frame()
    assert len(ed.dests) == n0

    # prasyarat ikut bersih saat destinasi prasyarat dihapus
    click((100, 130))            # tambah
    frame()
    new_idx = ed.selected
    new_name = ed.dests[new_idx].name
    ed.selected = 0
    ed._toggle_prereq(0, new_name)
    ed.selected = new_idx
    ed._delete_selected()
    assert all(new_name not in d.prereq for d in ed.dests)

    # jalankan visualisasi dari editor
    frame()
    run_btn = find_hot(lambda r, cb: r.y == 10 and r.x == main.W - 370)
    click(run_btn)
    frame()
    assert app.current_key == "viz" and app.current.scenario.name == "Skenario Kustom"

    # kembali, kosongkan editor, jalankan skenario kosong
    key(pygame.K_ESCAPE)
    frame()
    ed_btn = find_hot(lambda r, cb: r.x == main.W - 220 and r.y == 30)
    click(ed_btn)
    frame()
    ed = app.current
    frame()
    clear = find_hot(lambda r, cb: r.x == main.CTRL_RECT.right - 208)
    click(clear)
    frame()
    assert len(ed.dests) == 0
    run_btn = find_hot(lambda r, cb: r.y == 10 and r.x == main.W - 370)
    click(run_btn)
    frame()
    frame()
    assert app.current_key == "viz"
    assert app.current.result.feasible and app.current.done
    assert app.current.result.finish == app.current.scenario.problem.depart

    # editor kosong -> perbandingan
    key(pygame.K_ESCAPE)
    frame()
    ed_btn = find_hot(lambda r, cb: r.x == main.W - 220 and r.y == 30)
    click(ed_btn)
    frame()
    ed = app.current
    frame()
    cmp_btn = find_hot(lambda r, cb: r.y == 10 and r.x == main.W - 242)
    click(cmp_btn)
    frame()
    frame()
    assert app.current_key == "compare"
    assert app.current.rt.feasible and app.current.rd.feasible
    print("UI TEST LULUS")


if __name__ == "__main__":
    run()
