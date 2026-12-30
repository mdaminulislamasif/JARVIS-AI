#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JARVIS YELLOW MASKED FACE - WINDOWS LIVE WALLPAPER (Safe Win10 & Win11 24H2/25H2)
=================================================================================
Renders JARVIS's clean yellow masked 2D face (with smooth 3-frame eye blinking)
strictly BEHIND Windows desktop icons using proper 64-bit Win32 ctypes signatures.

Safety Guarantees:
  - Uses explicit 64-bit ctypes argtypes (zero OverflowError)
  - Sets WS_DISABLED + WS_EX_TRANSPARENT + WS_EX_NOACTIVATE (100% click-through)
  - Attaches strictly to WorkerW behind SHELLDLL_DefView (icons, right-click,
    refresh, selection, and all apps remain 100% normal & responsive)
  - FAIL-SAFE: If desktop WorkerW attachment ever fails, exits cleanly instead
    of leaving a fullscreen window on top of the desktop!
"""

import ctypes
import math
import os
import random
import sys
import time
import tkinter as tk
from ctypes import wintypes

import psutil
from PIL import Image, ImageDraw, ImageFilter, ImageTk

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PID_FILE = os.path.join(BASE_DIR, "live_wallpaper.pid")
LOG_FILE = os.path.join(BASE_DIR, "live_wallpaper.log")


def _log(msg: str):
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Proper 64-bit Win32 API setup (prevents OverflowError!)
# ---------------------------------------------------------------------------
def _setup_user32():
    u32 = ctypes.windll.user32
    LONG_PTR = ctypes.c_ssize_t

    u32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    u32.FindWindowW.restype = wintypes.HWND

    u32.FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
    u32.FindWindowExW.restype = wintypes.HWND

    u32.GetParent.argtypes = [wintypes.HWND]
    u32.GetParent.restype = wintypes.HWND

    u32.SetParent.argtypes = [wintypes.HWND, wintypes.HWND]
    u32.SetParent.restype = wintypes.HWND

    u32.SendMessageTimeoutW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
        wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t),
    ]
    u32.SendMessageTimeoutW.restype = LONG_PTR

    # Use SetWindowLongPtrW / GetWindowLongPtrW on 64-bit Windows
    if hasattr(u32, "GetWindowLongPtrW"):
        u32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
        u32.GetWindowLongPtrW.restype = LONG_PTR
        u32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, LONG_PTR]
        u32.SetWindowLongPtrW.restype = LONG_PTR
    else:
        u32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        u32.GetWindowLongW.restype = ctypes.c_long
        u32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
        u32.SetWindowLongW.restype = ctypes.c_long

    u32.SetWindowPos.argtypes = [
        wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, wintypes.UINT,
    ]
    u32.SetWindowPos.restype = wintypes.BOOL

    u32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    u32.ShowWindow.restype = wintypes.BOOL
    return u32


def _get_win_long(u32, hwnd, idx):
    return u32.GetWindowLongPtrW(hwnd, idx) if hasattr(u32, "GetWindowLongPtrW") else u32.GetWindowLongW(hwnd, idx)


def _set_win_long(u32, hwnd, idx, val):
    if hasattr(u32, "SetWindowLongPtrW"):
        return u32.SetWindowLongPtrW(hwnd, idx, ctypes.c_ssize_t(val).value)
    return u32.SetWindowLongW(hwnd, idx, ctypes.c_long(val).value)


def attach_to_windows_desktop(hwnd: int, sw: int, sh: int) -> bool:
    """Attach hwnd strictly BEHIND desktop icons (WorkerW) so desktop clicks/refresh work 100%."""
    if sys.platform != "win32":
        return False
    try:
        u32 = _setup_user32()
        progman = u32.FindWindowW("Progman", None)
        if not progman:
            _log("Progman not found")
            return False

        # Spawn/ensure WorkerW layer behind desktop icons
        res = ctypes.c_size_t(0)
        u32.SendMessageTimeoutW(progman, 0x052C, 0x0000000D, 0x00000001, 0x0000, 1000, ctypes.byref(res))

        # Locate WorkerW cleanly:
        # Case A (Win11 24H2/25H2 build 26100+): WorkerW is a direct child of Progman behind SHELLDLL_DefView
        workerw = u32.FindWindowExW(progman, 0, "WorkerW", None)
        mode = "Win11-24H2-ChildWorkerW"

        # Case B (Win10 / Win11 23H2): WorkerW is a top-level sibling after the WorkerW containing SHELLDLL_DefView
        if not workerw:
            holder = [0]
            WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

            def enum_cb(top_hwnd, lparam):
                if u32.FindWindowExW(top_hwnd, 0, "SHELLDLL_DefView", None):
                    w = u32.FindWindowExW(0, top_hwnd, "WorkerW", None)
                    if w:
                        holder[0] = w
                return True

            u32.EnumWindows(WNDENUMPROC(enum_cb), 0)
            workerw = holder[0]
            mode = "Classic-SiblingWorkerW"

        if not workerw:
            _log("FAIL-SAFE: WorkerW not found — refusing to cover desktop!")
            return False

        # Configure window as 100% click-through child of WorkerW
        GWL_STYLE = -16
        GWL_EXSTYLE = -20
        WS_POPUP = 0x80000000
        WS_CHILD = 0x40000000
        WS_VISIBLE = 0x10000000
        WS_DISABLED = 0x08000000
        WS_CLIPSIBLINGS = 0x04000000
        WS_EX_TRANSPARENT = 0x00000020
        WS_EX_TOOLWINDOW = 0x00000080
        WS_EX_NOACTIVATE = 0x08000000
        SWP_NOACTIVATE = 0x0010
        SWP_SHOWWINDOW = 0x0040
        SWP_NOZORDER = 0x0004
        SW_SHOWNOACTIVATE = 4

        style = _get_win_long(u32, hwnd, GWL_STYLE)
        new_style = (style & ~WS_POPUP) | WS_CHILD | WS_VISIBLE | WS_DISABLED | WS_CLIPSIBLINGS
        _set_win_long(u32, hwnd, GWL_STYLE, new_style)

        exstyle = _get_win_long(u32, hwnd, GWL_EXSTYLE)
        new_ex = exstyle | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
        _set_win_long(u32, hwnd, GWL_EXSTYLE, new_ex)

        u32.SetParent(hwnd, workerw)
        u32.SetWindowPos(hwnd, 0, 0, 0, sw, sh, SWP_NOZORDER | SWP_NOACTIVATE | SWP_SHOWWINDOW)
        u32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
        _log(f"SUCCESS ({mode}): hwnd={hex(hwnd)} -> WorkerW={hex(workerw)} ({sw}x{sh})")
        return True
    except Exception as e:
        _log(f"WorkerW attach error: {e}")
        return False


def get_screen_size():
    if sys.platform == "win32":
        try:
            ctypes.windll.user32.SetProcessDPIAware()
            w = ctypes.windll.user32.GetSystemMetrics(0)
            h = ctypes.windll.user32.GetSystemMetrics(1)
            if w > 0 and h > 0:
                return w, h
        except Exception:
            pass
    return 1920, 1080


class YellowFaceLiveWallpaper:
    def __init__(self):
        try:
            with open(PID_FILE, "w", encoding="utf-8") as f:
                f.write(str(os.getpid()))
        except Exception:
            pass

        self.sw, self.sh = get_screen_size()
        self.root = tk.Tk()
        self.root.title("JARVIS_LIVE_WALLPAPER")
        self.root.overrideredirect(True)
        self.root.geometry(f"{self.sw}x{self.sh}+0+0")
        self.root.configure(bg="#06070B")

        # Attach to WorkerW FIRST before drawing — FAIL-SAFE exit if attach fails!
        self.root.update()
        hwnd = self.root.winfo_id()
        try:
            u32 = _setup_user32()
            parent_hwnd = u32.GetParent(hwnd) or hwnd
        except Exception:
            parent_hwnd = hwnd

        if not attach_to_windows_desktop(parent_hwnd, self.sw, self.sh):
            _log("Exiting cleanly due to fail-safe (desktop remains untouched).")
            self.root.destroy()
            sys.exit(0)

        self.canvas = tk.Canvas(
            self.root,
            width=self.sw,
            height=self.sh,
            bg="#06070B",
            highlightthickness=0,
        )
        self.canvas.pack(fill="both", expand=True)

        # 1. Dark studio backdrop with warm golden halo
        self.bg_photo = self._build_studio_backdrop()
        self.canvas.create_image(self.sw // 2, self.sh // 2, image=self.bg_photo)

        # 2. Clean yellow masked face blink frames
        self.face_size = int(min(self.sw, self.sh) * 0.56)
        self.face_frames = self._load_face_frames(self.face_size)

        cx, cy = self.sw // 2, self.sh // 2
        r_inner = self.face_size // 2 + 12
        r_outer = self.face_size // 2 + 28
        self.canvas.create_oval(cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner, outline="#FABF01", width=3)
        self.canvas.create_oval(cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer, outline="#00F3FF", width=1, dash=(6, 8))

        self.current_frame_key = "open"
        self.face_item = self.canvas.create_image(cx, cy, image=self.face_frames.get("open"))

        # Subtle floating golden & cyan particles
        self.particles = []
        p_colors = ["#FABF01", "#FFD84D", "#00F3FF", "#FF8C00", "#FFE680"]
        for _ in range(40):
            self.particles.append({
                "x": random.uniform(0, self.sw),
                "y": random.uniform(0, self.sh),
                "vx": random.uniform(-0.35, 0.35),
                "vy": random.uniform(-1.05, -0.3),
                "r": random.uniform(1.5, 3.4),
                "col": random.choice(p_colors),
                "phase": random.uniform(0, math.tau),
                "id": None,
            })
        for p in self.particles:
            p["id"] = self.canvas.create_oval(
                p["x"] - p["r"], p["y"] - p["r"],
                p["x"] + p["r"], p["y"] + p["r"],
                fill=p["col"], outline="",
            )

        self.canvas.create_text(
            cx, cy + r_outer + 32,
            text="⟁  J A R V I S   P R I M E  ⟁",
            fill="#FABF01",
            font=("Consolas", 14, "bold"),
        )

        rx = self.sw - 38
        self.txt_clock = self.canvas.create_text(rx, 46, text="00:00:00", anchor="e", fill="#FABF01", font=("Consolas", 34, "bold"))
        self.txt_date = self.canvas.create_text(rx, 80, text="JARVIS OS", anchor="e", fill="#00F3FF", font=("Consolas", 11, "bold"))
        self.txt_sys = self.canvas.create_text(rx, 102, text="CPU 0%  |  RAM 0%", anchor="e", fill="#CCCCCC", font=("Consolas", 10, "bold"))

        self._blink_started_at = 0.0
        self._next_blink_at = time.time() + 2.2
        self.phase = 0.0
        self.last_sys_poll = 0.0
        self._tick()

    def _build_studio_backdrop(self):
        w, h = max(320, self.sw // 4), max(180, self.sh // 4)
        bg = Image.new("RGB", (w, h), (6, 7, 11))
        dr = ImageDraw.Draw(bg)
        cx, cy = w // 2, h // 2
        for rad, col in [
            (int(h * 0.62), (24, 18, 6)),
            (int(h * 0.48), (48, 34, 8)),
            (int(h * 0.36), (82, 58, 10)),
        ]:
            dr.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=col)
        bg = bg.filter(ImageFilter.GaussianBlur(radius=24))
        bg = bg.resize((self.sw, self.sh), Image.Resampling.BILINEAR)
        return ImageTk.PhotoImage(bg)

    def _load_face_frames(self, size: int):
        files = {
            "open": os.path.join(BASE_DIR, "jarvis_face_masked_open.png"),
            "half": os.path.join(BASE_DIR, "jarvis_face_masked_half.png"),
            "closed": os.path.join(BASE_DIR, "jarvis_face_masked_closed.png"),
        }
        fallback = os.path.join(BASE_DIR, "jarvis_face.png")
        out = {}
        for k, path in files.items():
            p = path if os.path.exists(path) else fallback
            if os.path.exists(p):
                im = Image.open(p).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
                out[k] = ImageTk.PhotoImage(im)
        return out

    def _current_blink_key(self, now: float) -> str:
        if now >= self._next_blink_at:
            self._blink_started_at = now
            self._next_blink_at = now + (0.32 if random.random() < 0.15 else random.uniform(2.5, 5.0))
        elapsed = now - self._blink_started_at
        if 0.0 <= elapsed < 0.045:
            return "half"
        elif 0.045 <= elapsed < 0.130:
            return "closed"
        elif 0.130 <= elapsed < 0.175:
            return "half"
        return "open"

    def _tick(self):
        now = time.time()
        self.phase += 0.05

        bkey = self._current_blink_key(now)
        if bkey != self.current_frame_key and bkey in self.face_frames:
            self.current_frame_key = bkey
            self.canvas.itemconfigure(self.face_item, image=self.face_frames[bkey])

        for p in self.particles:
            p["x"] += p["vx"] + 0.25 * math.sin(self.phase + p["phase"])
            p["y"] += p["vy"]
            if p["y"] < -10:
                p["y"] = self.sh + 10
                p["x"] = random.uniform(0, self.sw)
            if p["x"] < -10:
                p["x"] = self.sw + 10
            elif p["x"] > self.sw + 10:
                p["x"] = -10
            r = p["r"] * (0.8 + 0.25 * math.sin(self.phase * 2.0 + p["phase"]))
            self.canvas.coords(p["id"], p["x"] - r, p["y"] - r, p["x"] + r, p["y"] + r)

        if now - self.last_sys_poll >= 1.0:
            self.last_sys_poll = now
            self.canvas.itemconfigure(self.txt_clock, text=time.strftime("%H:%M:%S"))
            self.canvas.itemconfigure(self.txt_date, text=time.strftime("%A  //  %d %b %Y").upper())
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            self.canvas.itemconfigure(self.txt_sys, text=f"⟁ CPU {cpu:4.1f}%   |   ⌬ RAM {ram:4.1f}%")

        self.root.after(33, self._tick)

    def run(self):
        self.root.mainloop()


def main():
    os.chdir(BASE_DIR)
    app = YellowFaceLiveWallpaper()
    app.run()


if __name__ == "__main__":
    main()
