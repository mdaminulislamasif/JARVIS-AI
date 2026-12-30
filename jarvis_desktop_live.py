#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JARVIS LIVE DESKTOP ENGINE (Rainmeter-Style, 100% Safe for Windows 11 24H2/25H2)
================================================================================
Avoids broken Win11 Build 26100/26300 WorkerW SetParent hacks!
Instead:
  1. Applies a clean 1080p dark obsidian-gold studio wallpaper natively via Win32
     (desktop icons, left-click, right-click & refresh remain 100% native!).
  2. Pins TWO compact, click-through (WS_EX_TRANSPARENT), bottom-Z-order
     (HWND_BOTTOM) live desktop widgets right on the desktop:
       - Center Widget: Blinking Yellow Masked JARVIS Face + glowing golden/cyan
         rings + floating embers (transparent corners via -transparentcolor!)
       - Top-Right Widget: Live Digital Clock, Date, Live CPU %, Live RAM %
         + animated cyberpunk equalizer bars!
"""

import ctypes
import math
import os
import random
import sys
import time
import tkinter as tk
import winreg
from ctypes import wintypes

import psutil
from PIL import Image, ImageDraw, ImageFilter, ImageTk

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PID_FILE = os.path.join(BASE_DIR, "live_wallpaper.pid")
BACKDROP_JPG = os.path.join(BASE_DIR, "jarvis_live_backdrop.jpg")
KEY_COLOR = "#010203"  # Exact transparent chroma key


# ---------------------------------------------------------------------------
# 64-bit Win32 helpers: Bottom-Z-Order + 100% Click-Through (Rainmeter style)
# ---------------------------------------------------------------------------
def _setup_user32():
    u32 = ctypes.windll.user32
    LONG_PTR = ctypes.c_ssize_t
    u32.GetParent.argtypes = [wintypes.HWND]
    u32.GetParent.restype = wintypes.HWND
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
    return u32


def pin_to_desktop_bottom(tk_win):
    """Make window 100% click-through & stay strictly behind all normal apps (never hides desktop icons!)."""
    if sys.platform != "win32":
        return 0
    u32 = _setup_user32()
    tk_win.update_idletasks()
    hwnd = u32.GetParent(tk_win.winfo_id()) or tk_win.winfo_id()

    GWL_EXSTYLE = -20
    WS_EX_LAYERED = 0x00080000
    WS_EX_TRANSPARENT = 0x00000020
    WS_EX_TOOLWINDOW = 0x00000080
    WS_EX_NOACTIVATE = 0x08000000

    if hasattr(u32, "GetWindowLongPtrW"):
        ex = u32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
        u32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, ctypes.c_ssize_t(ex | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE).value)
    else:
        ex = u32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        u32.SetWindowLongW(hwnd, GWL_EXSTYLE, ctypes.c_long(ex | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE).value)

    # HWND_BOTTOM = 1 -> stays strictly beneath all user apps!
    SWP_NOSIZE = 0x0001
    SWP_NOMOVE = 0x0002
    SWP_NOACTIVATE = 0x0010
    u32.SetWindowPos(hwnd, 1, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
    return hwnd


def keep_bottom(u32, hwnd):
    if hwnd and sys.platform == "win32":
        u32.SetWindowPos(hwnd, 1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)


def apply_clean_studio_backdrop():
    """Generate & set dark obsidian-gold radial wallpaper natively (zero icon issues)."""
    W, H = 1920, 1080
    bg = Image.new("RGB", (W // 4, H // 4), (6, 7, 11))
    dr = ImageDraw.Draw(bg)
    cx, cy = W // 8, H // 8
    for rad, col in [(int(H * 0.16), (26, 20, 6)), (int(H * 0.12), (52, 36, 8)), (int(H * 0.085), (86, 62, 10))]:
        dr.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=col)
    bg = bg.filter(ImageFilter.GaussianBlur(radius=22)).resize((W, H), Image.Resampling.BILINEAR)
    bg.save(BACKDROP_JPG, format="JPEG", quality=96)

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "Wallpaper", 0, winreg.REG_SZ, BACKDROP_JPG)
            winreg.SetValueEx(key, "WallpaperStyle", 0, winreg.REG_SZ, "10")
            winreg.SetValueEx(key, "TileWallpaper", 0, winreg.REG_SZ, "0")
        ctypes.windll.user32.SystemParametersInfoW(20, 0, BACKDROP_JPG, 3)
    except Exception:
        pass


class JarvisLiveDesktop:
    def __init__(self):
        try:
            with open(PID_FILE, "w", encoding="utf-8") as f:
                f.write(str(os.getpid()))
        except Exception:
            pass

        apply_clean_studio_backdrop()

        self.u32 = _setup_user32() if sys.platform == "win32" else None
        self.root = tk.Tk()
        self.root.title("JARVIS_LIVE_CENTER")
        self.root.overrideredirect(True)
        self.root.configure(bg=KEY_COLOR)
        self.root.wm_attributes("-transparentcolor", KEY_COLOR)

        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()

        # --- WIDGET 1: Center Blinking Yellow Masked Face (compact, transparent corners!) ---
        self.w_size = int(min(sw, sh) * 0.62)
        self.face_size = int(self.w_size * 0.78)
        cx_win = (sw - self.w_size) // 2
        cy_win = (sh - self.w_size) // 2
        self.root.geometry(f"{self.w_size}x{self.w_size}+{cx_win}+{cy_win}")

        self.c_face = tk.Canvas(self.root, width=self.w_size, height=self.w_size, bg=KEY_COLOR, highlightthickness=0)
        self.c_face.pack(fill="both", expand=True)

        self.frames = self._load_face_frames(self.face_size)
        mid = self.w_size // 2
        r_in = self.face_size // 2 + 8
        r_out = self.face_size // 2 + 20

        # Steady golden ring + animated rotating cyan arcs around the yellow face
        self.c_face.create_oval(mid - r_in, mid - r_in, mid + r_in, mid + r_in, outline="#FABF01", width=3)
        self.arc1 = self.c_face.create_arc(mid - r_out, mid - r_out, mid + r_out, mid + r_out, start=0, extent=75, style="arc", outline="#00F3FF", width=3)
        self.arc2 = self.c_face.create_arc(mid - r_out, mid - r_out, mid + r_out, mid + r_out, start=180, extent=75, style="arc", outline="#00F3FF", width=3)

        self.cur_frame = "open"
        self.face_item = self.c_face.create_image(mid, mid, image=self.frames.get("open"))

        # Orbiting glowing sparks on the ring
        self.sparks = []
        for i in range(8):
            col = "#FABF01" if i % 2 == 0 else "#00F3FF"
            sid = self.c_face.create_oval(0, 0, 0, 0, fill=col, outline="")
            self.sparks.append((sid, i * (math.tau / 8.0), r_out + 10))

        self.c_face.create_text(mid, mid + r_out + 24, text="⟁  J A R V I S   L I V E  ⟁", fill="#FABF01", font=("Consolas", 11, "bold"))

        # --- WIDGET 2: Top-Right Live Clock + CPU % + RAM % + Equalizer ---
        self.hud = tk.Toplevel(self.root)
        self.hud.title("JARVIS_LIVE_TELEMETRY")
        self.hud.overrideredirect(True)
        self.hud.configure(bg=KEY_COLOR)
        self.hud.wm_attributes("-transparentcolor", KEY_COLOR)

        hw, hh = 340, 175
        self.hud.geometry(f"{hw}x{hh}+{sw - hw - 26}+22")
        self.c_hud = tk.Canvas(self.hud, width=hw, height=hh, bg=KEY_COLOR, highlightthickness=0)
        self.c_hud.pack(fill="both", expand=True)

        # Cyber HUD telemetry elements
        rx = hw - 10
        self.txt_clock = self.c_hud.create_text(rx, 28, text="00:00:00", anchor="e", fill="#FABF01", font=("Consolas", 30, "bold"))
        self.txt_date = self.c_hud.create_text(rx, 58, text="JARVIS OS", anchor="e", fill="#00F3FF", font=("Consolas", 10, "bold"))

        # CPU bar + text
        self.txt_cpu = self.c_hud.create_text(rx, 84, text="CPU: 0.0%", anchor="e", fill="#FFE680", font=("Consolas", 10, "bold"))
        self.c_hud.create_rectangle(30, 94, rx, 102, fill="#181C24", outline="#2E3646")
        self.bar_cpu = self.c_hud.create_rectangle(30, 94, 30, 102, fill="#FABF01", outline="")

        # RAM bar + text
        self.txt_ram = self.c_hud.create_text(rx, 118, text="RAM: 0.0%", anchor="e", fill="#88F6FF", font=("Consolas", 10, "bold"))
        self.c_hud.create_rectangle(30, 128, rx, 136, fill="#181C24", outline="#2E3646")
        self.bar_ram = self.c_hud.create_rectangle(30, 128, 30, 136, fill="#00F3FF", outline="")

        # Live animated equalizer bars at bottom of telemetry HUD
        self.eq_bars = []
        for i in range(18):
            bx = rx - i * 10
            col = "#FABF01" if i % 2 == 0 else "#00F3FF"
            bid = self.c_hud.create_line(bx, 166, bx, 166, fill=col, width=4)
            self.eq_bars.append((bid, bx))

        # Pin both widgets to desktop bottom & 100% click-through!
        self.hwnd_face = pin_to_desktop_bottom(self.root)
        self.hwnd_hud = pin_to_desktop_bottom(self.hud)

        self._blink_started_at = 0.0
        self._next_blink_at = time.time() + 2.0
        self.phase = 0.0
        self.last_sys = 0.0
        self.last_z = 0.0
        self._tick()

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
            self._next_blink_at = now + (0.32 if random.random() < 0.15 else random.uniform(2.4, 4.8))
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
        self.phase += 0.06
        mid = self.w_size // 2

        # 1. Smooth 3-frame eye blinking on Yellow Masked Face
        bkey = self._current_blink_key(now)
        if bkey != self.cur_frame and bkey in self.frames:
            self.cur_frame = bkey
            self.c_face.itemconfigure(self.face_item, image=self.frames[bkey])

        # 2. Smooth rotating cyan arcs & orbiting sparks (constant radius, zero face bounce!)
        deg = (self.phase * 42.0) % 360.0
        self.c_face.itemconfigure(self.arc1, start=deg)
        self.c_face.itemconfigure(self.arc2, start=(deg + 180.0) % 360.0)
        for sid, a0, rad in self.sparks:
            ang = a0 + self.phase * 0.65
            sx = mid + rad * math.cos(ang)
            sy = mid + rad * math.sin(ang)
            self.c_face.coords(sid, sx - 3, sy - 3, sx + 3, sy + 3)

        # 3. Animated equalizer bars
        for i, (bid, bx) in enumerate(self.eq_bars):
            amp = 4 + 16 * (0.5 + 0.5 * math.sin(self.phase * 2.5 + i * 0.55))
            self.c_hud.coords(bid, bx, 168 - amp, bx, 168)

        # 4. Live Clock, Date, CPU % & RAM % every 0.8s
        if now - self.last_sys >= 0.8:
            self.last_sys = now
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            self.c_hud.itemconfigure(self.txt_clock, text=time.strftime("%H:%M:%S"))
            self.c_hud.itemconfigure(self.txt_date, text=time.strftime("%A  //  %d %b %Y").upper())
            self.c_hud.itemconfigure(self.txt_cpu, text=f"⟁ CPU LOAD:  {cpu:5.1f}%")
            self.c_hud.itemconfigure(self.txt_ram, text=f"⌬ RAM LOAD:  {ram:5.1f}%")
            max_w = 300.0
            self.c_hud.coords(self.bar_cpu, 30, 94, 30 + max_w * (cpu / 100.0), 102)
            self.c_hud.coords(self.bar_ram, 30, 128, 30 + max_w * (ram / 100.0), 136)

        # Keep strictly at HWND_BOTTOM every 1.5s so normal windows always stay above
        if now - self.last_z >= 1.5:
            self.last_z = now
            keep_bottom(self.u32, self.hwnd_face)
            keep_bottom(self.u32, self.hwnd_hud)

        self.root.after(33, self._tick)

    def run(self):
        self.root.mainloop()


def main():
    os.chdir(BASE_DIR)
    app = JarvisLiveDesktop()
    app.run()


if __name__ == "__main__":
    main()
