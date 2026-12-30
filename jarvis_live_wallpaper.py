#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JARVIS CYBERPUNK WINDOWS LIVE WALLPAPER
=======================================
Renders your cyberpunk-anime artwork (jarvis_banner.png) directly BEHIND
Windows desktop icons using the native Win32 WorkerW layer (same technique
as Lively Wallpaper & Wallpaper Engine) with live animations:
  - Drifting crimson-red & electric-cyan cyber embers / data particles
  - Subtle holographic scanline sweep & monitor circuit pulse
  - Live minimal cyberpunk clock, date & CPU/RAM telemetry badge
  - Smooth low-CPU rendering (no external game engine required)

To stop: Run STOP_LIVE_WALLPAPER.bat or press Ctrl+Shift+Q when focused.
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
from PIL import Image, ImageEnhance, ImageTk

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BANNER_PATH = os.path.join(BASE_DIR, "jarvis_banner.png")
PID_FILE = os.path.join(BASE_DIR, "live_wallpaper.pid")


# ---------------------------------------------------------------------------
# Win32 WorkerW Desktop Embedding (Windows 10 + Windows 11 24H2/25H2 build 26100+)
# ---------------------------------------------------------------------------
LOG_FILE = os.path.join(BASE_DIR, "live_wallpaper.log")


def _log(msg: str):
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")
    except Exception:
        pass


def attach_to_windows_desktop(hwnd: int, sw: int, sh: int) -> bool:
    """Embed hwnd directly BEHIND Windows desktop icons on both Win10 and Win11 24H2/25H2."""
    if sys.platform != "win32":
        return False
    try:
        user32 = ctypes.windll.user32
        progman = user32.FindWindowW("Progman", None)
        if not progman:
            _log("Progman not found")
            return False

        # Trigger Windows to spawn/ensure WorkerW layer
        result = ctypes.c_ulong(0)
        user32.SendMessageTimeoutW(
            progman,
            0x052C,
            0x0000000D,
            0x00000001,
            0x0000,
            1000,
            ctypes.byref(result),
        )

        # Strip WS_POPUP (0x80000000) before setting WS_CHILD (0x40000000)!
        # Having both WS_POPUP and WS_CHILD makes Win32 hide the window inside WorkerW.
        GWL_STYLE = -16
        GWL_EXSTYLE = -20
        WS_POPUP = 0x80000000
        WS_CHILD = 0x40000000
        WS_VISIBLE = 0x10000000
        WS_CLIPSIBLINGS = 0x04000000
        WS_EX_NOACTIVATE = 0x08000000
        WS_EX_TOOLWINDOW = 0x00000080
        SWP_NOACTIVATE = 0x0010
        SWP_SHOWWINDOW = 0x0040
        SWP_NOZORDER = 0x0004
        SW_SHOW = 5

        style = user32.GetWindowLongW(hwnd, GWL_STYLE)
        new_style = (style & ~WS_POPUP) | WS_CHILD | WS_VISIBLE | WS_CLIPSIBLINGS
        user32.SetWindowLongW(hwnd, GWL_STYLE, new_style)

        exstyle = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, exstyle | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)

        # Check Windows 11 24H2/25H2 (build 26100/26300+) layout FIRST:
        # SHELLDLL_DefView is a direct child of Progman!
        defview_in_progman = user32.FindWindowExW(progman, 0, "SHELLDLL_DefView", None)
        if defview_in_progman:
            user32.SetParent(hwnd, progman)
            # Place hwnd directly BEHIND SHELLDLL_DefView (icons) and ABOVE static WorkerW!
            user32.SetWindowPos(hwnd, defview_in_progman, 0, 0, sw, sh, SWP_NOACTIVATE | SWP_SHOWWINDOW)
            user32.ShowWindow(hwnd, SW_SHOW)
            _log(f"Attached Win11-24H2+ mode: parent=Progman({hex(progman)}), behind=DefView({hex(defview_in_progman)})")
            return True

        # Classic Windows 10 / Win11 23H2 layout: SHELLDLL_DefView inside top-level WorkerW
        workerw_holder = [0]
        WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def enum_cb(top_hwnd, lparam):
            shell_view = user32.FindWindowExW(top_hwnd, 0, "SHELLDLL_DefView", None)
            if shell_view:
                workerw = user32.FindWindowExW(0, top_hwnd, "WorkerW", None)
                if workerw:
                    workerw_holder[0] = workerw
            return True

        user32.EnumWindows(WNDENUMPROC(enum_cb), 0)
        target_parent = workerw_holder[0] or progman
        user32.SetParent(hwnd, target_parent)
        user32.SetWindowPos(hwnd, 0, 0, 0, sw, sh, SWP_NOZORDER | SWP_NOACTIVATE | SWP_SHOWWINDOW)
        user32.ShowWindow(hwnd, SW_SHOW)
        _log(f"Attached Classic mode: parent={hex(target_parent)}")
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


class LiveWallpaperApp:
    def __init__(self):
        # Save PID for clean one-click STOP_LIVE_WALLPAPER.bat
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
        self.root.configure(bg="#02050A")

        self.canvas = tk.Canvas(
            self.root,
            width=self.sw,
            height=self.sh,
            bg="#02050A",
            highlightthickness=0,
        )
        self.canvas.pack(fill="both", expand=True)

        # Load & cover-fit jarvis_banner.png cleanly to screen aspect ratio
        self.bg_photo = self._load_background()
        if self.bg_photo:
            self.canvas.create_image(self.sw // 2, self.sh // 2, image=self.bg_photo, tags="bg")

        # Cyber embers / floating neon particles
        self.particles = []
        colors = ["#00F3FF", "#FF2A55", "#00FFB4", "#FF6B6B", "#7BE8FF"]
        for _ in range(52):
            self.particles.append({
                "x": random.uniform(0, self.sw),
                "y": random.uniform(0, self.sh),
                "vx": random.uniform(-0.45, 0.45),
                "vy": random.uniform(-1.35, -0.35),
                "r": random.uniform(1.5, 3.8),
                "col": random.choice(colors),
                "phase": random.uniform(0, math.tau),
                "id": None,
            })

        # Create persistent canvas items (fast updates, low CPU!)
        for p in self.particles:
            p["id"] = self.canvas.create_oval(
                p["x"] - p["r"], p["y"] - p["r"],
                p["x"] + p["r"], p["y"] + p["r"],
                fill=p["col"], outline="",
            )

        # Subtle holographic horizontal scanline
        self.scan_y = 0.0
        self.scan_line = self.canvas.create_line(0, 0, self.sw, 0, fill="#00F3FF", width=1, dash=(6, 10))

        # Sleek minimal cyberpunk clock & telemetry overlay (top-right corner)
        rx = self.sw - 38
        self.txt_clock = self.canvas.create_text(
            rx, 46, text="00:00:00", anchor="e",
            fill="#00F3FF", font=("Consolas", 34, "bold"),
        )
        self.txt_date = self.canvas.create_text(
            rx, 80, text="JARVIS CYBER OS", anchor="e",
            fill="#FF2A55", font=("Consolas", 11, "bold"),
        )
        self.txt_sys = self.canvas.create_text(
            rx, 102, text="CPU 0%  |  RAM 0%", anchor="e",
            fill="#88D8E6", font=("Consolas", 10, "bold"),
        )

        # Animated subtle cyber pulse bars under clock
        self.eq_bars = []
        bar_n = 16
        start_x = rx - (bar_n * 8)
        for i in range(bar_n):
            bx = start_x + i * 8
            col = "#00F3FF" if i % 2 == 0 else "#FF2A55"
            bid = self.canvas.create_line(bx, 126, bx, 126, fill=col, width=4)
            self.eq_bars.append((bid, bx))

        # Attach behind Windows desktop icons once window handle is realized
        self.root.update()
        hwnd = self.root.winfo_id()
        try:
            parent_hwnd = ctypes.windll.user32.GetParent(hwnd) or hwnd
        except Exception:
            parent_hwnd = hwnd
        attached = attach_to_windows_desktop(parent_hwnd, self.sw, self.sh)
        _log(f"Started ({self.sw}x{self.sh}), hwnd={hex(parent_hwnd)}, attached={attached}")

        self.phase = 0.0
        self.last_sys_poll = 0.0
        self.root.bind("<Control-Shift-Q>", lambda e: self.close())
        self._tick()

    def _load_background(self):
        if not os.path.exists(BANNER_PATH):
            return None
        im = Image.open(BANNER_PATH).convert("RGB")
        iw, ih = im.size
        # Cover-fit to exact screen dimensions (no distortion, no black bars)
        scale = max(self.sw / iw, self.sh / ih)
        nw, nh = int(iw * scale), int(ih * scale)
        im = im.resize((nw, nh), Image.Resampling.LANCZOS)
        left = (nw - self.sw) // 2
        top = (nh - self.sh) // 2
        im = im.crop((left, top, left + self.sw, top + self.sh))
        # Slight vivid polish
        im = ImageEnhance.Contrast(im).enhance(1.06)
        im = ImageEnhance.Color(im).enhance(1.08)
        return ImageTk.PhotoImage(im)

    def _tick(self):
        now = time.time()
        self.phase += 0.05

        # 1. Move floating cyber embers smoothly
        for p in self.particles:
            p["x"] += p["vx"] + 0.35 * math.sin(self.phase + p["phase"])
            p["y"] += p["vy"]
            if p["y"] < -10:
                p["y"] = self.sh + 10
                p["x"] = random.uniform(0, self.sw)
            if p["x"] < -10:
                p["x"] = self.sw + 10
            elif p["x"] > self.sw + 10:
                p["x"] = -10
            r = p["r"] * (0.75 + 0.35 * math.sin(self.phase * 2.2 + p["phase"]))
            self.canvas.coords(p["id"], p["x"] - r, p["y"] - r, p["x"] + r, p["y"] + r)

        # 2. Smooth holographic scanline sweep
        self.scan_y = (self.scan_y + 1.8) % self.sh
        self.canvas.coords(self.scan_line, 0, self.scan_y, self.sw, self.scan_y)

        # 3. Animated cyber equalizer pulse under clock
        for idx, (bid, bx) in enumerate(self.eq_bars):
            amp = 4 + 14 * (0.5 + 0.5 * math.sin(self.phase * 2.4 + idx * 0.55))
            self.canvas.coords(bid, bx, 134 - amp, bx, 134)

        # 4. Update clock & live CPU/RAM once per second
        if now - self.last_sys_poll >= 1.0:
            self.last_sys_poll = now
            self.canvas.itemconfigure(self.txt_clock, text=time.strftime("%H:%M:%S"))
            self.canvas.itemconfigure(self.txt_date, text=time.strftime("%A  //  %d %b %Y").upper())
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            self.canvas.itemconfigure(self.txt_sys, text=f"⟁ CPU {cpu:4.1f}%   |   ⌬ RAM {ram:4.1f}%")

        self.root.after(33, self._tick)

    def close(self):
        try:
            if os.path.exists(PID_FILE):
                os.remove(PID_FILE)
        except Exception:
            pass
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def main():
    os.chdir(BASE_DIR)
    app = LiveWallpaperApp()
    app.run()


if __name__ == "__main__":
    main()
