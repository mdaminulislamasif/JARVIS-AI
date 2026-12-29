#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JARVIS ALIEN-TECH GAME BAR HUD (Windows 10 Game Bar Style)
==========================================================
Multi-widget floating translucent overlay inspired by Windows 10 Game Bar,
alien spacecraft telemetry, and futuristic hacking games.

Every module is an independent draggable floating window with its own rhythm:
  1. Top Master Game Bar   - Toggle widgets, switch Alien themes, opacity, clock
  2. Alien 2D Core Widget  - Animated 2D PNG avatar, alien orbital rings & voice EQ
  3. Telemetry Scanner     - Live CPU, RAM, Disk, Network sparklines (psutil)
  4. Hacking Terminal      - Interactive cyber-game terminal & live hex/packet feed
  5. Alien Bio-Radar       - Rotating radar sweep, blips & dual-phase oscilloscope
  6. Quick Ops Dock        - Launch JARVIS Panel / 3D Face, themes, opacity, layout

Hotkeys:
  - F8 (when focused) / Hide button: Toggle all widgets
  - Drag any widget header to reposition freely on screen
"""

import math
import os
import platform
import random
import subprocess
import sys
import time
import tkinter as tk
from collections import deque

import psutil
from PIL import Image, ImageTk

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(BASE_DIR, "jarvis_face.state")

# Alien-Tech Color Themes
THEMES = {
    "XENO CYAN": {
        "bg": "#030811",
        "panel": "#061120",
        "border": "#00F3FF",
        "accent": "#00F3FF",
        "accent2": "#FF2A55",
        "dim": "#0E3548",
        "text": "#CCF9FF",
        "muted": "#5BA8BA",
        "warn": "#FFB800",
    },
    "PREDATOR RED": {
        "bg": "#0D0306",
        "panel": "#17050B",
        "border": "#FF2A4B",
        "accent": "#FF2A4B",
        "accent2": "#00F3FF",
        "dim": "#4A101D",
        "text": "#FFD6DE",
        "muted": "#B86070",
        "warn": "#FF9D00",
    },
    "BIO MATRIX": {
        "bg": "#020B05",
        "panel": "#05170B",
        "border": "#00FF6A",
        "accent": "#00FF6A",
        "accent2": "#00E5FF",
        "dim": "#0E4222",
        "text": "#CCFFE0",
        "muted": "#52A874",
        "warn": "#D9FF00",
    },
    "VOID VIOLET": {
        "bg": "#070312",
        "panel": "#100724",
        "border": "#B84DFF",
        "accent": "#B84DFF",
        "accent2": "#00F3FF",
        "dim": "#36185E",
        "text": "#EEDBFF",
        "muted": "#956BC2",
        "warn": "#FF4DC4",
    },
}

ALIEN_GLYPHS = ["⟁", "◈", "⌬", "⏣", "◬", "⟐", "⬡", "❖", "⟠", "◰", "◳", "⟊"]


# ---------------------------------------------------------------------------
# Base Draggable Floating Alien Widget (Windows 10 Game Bar Window)
# ---------------------------------------------------------------------------
class AlienFloatingWidget(tk.Toplevel):
    def __init__(self, manager, key: str, title: str, glyph: str, width: int, height: int, x: int, y: int):
        super().__init__(manager.root)
        self.manager = manager
        self.key = key
        self.title_text = title
        self.glyph = glyph
        self.w = width
        self.h = height
        self._drag_x = 0
        self._drag_y = 0

        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", manager.alpha)
        self.geometry(f"{width}x{height}+{x}+{y}")

        t = manager.theme
        self.configure(bg=t["border"])

        # Outer glowing neon 1px frame + inner dark glass container
        self.inner = tk.Frame(self, bg=t["bg"], highlightthickness=0)
        self.inner.pack(fill="both", expand=True, padx=1, pady=1)

        # Header bar (draggable)
        self.header = tk.Frame(self.inner, bg=t["panel"], height=26)
        self.header.pack(fill="x", side="top")
        self.header.pack_propagate(False)

        self.lbl_title = tk.Label(
            self.header,
            text=f" {glyph} {title}",
            bg=t["panel"],
            fg=t["accent"],
            font=("Consolas", 9, "bold"),
            anchor="w",
        )
        self.lbl_title.pack(side="left", padx=4)

        self.btn_close = tk.Label(
            self.header,
            text=" ✕ ",
            bg=t["panel"],
            fg=t["muted"],
            font=("Consolas", 9, "bold"),
            cursor="hand2",
        )
        self.btn_close.pack(side="right", padx=3)
        self.btn_close.bind("<Button-1>", lambda e: self.manager.toggle_widget(self.key, force=False))

        # Subtle alien hex ID on header right
        self.lbl_hex = tk.Label(
            self.header,
            text=f"0x{random.randint(0xA0, 0xFF):02X}",
            bg=t["panel"],
            fg=t["dim"],
            font=("Consolas", 8),
        )
        self.lbl_hex.pack(side="right", padx=4)

        # Content area
        self.body = tk.Frame(self.inner, bg=t["bg"])
        self.body.pack(fill="both", expand=True)

        # Bind drag on header & title
        for w_drag in (self.header, self.lbl_title, self.lbl_hex):
            w_drag.bind("<ButtonPress-1>", self._start_drag)
            w_drag.bind("<B1-Motion>", self._on_drag)

        self.bind("<F8>", lambda e: self.manager.toggle_all_visibility())

    def _start_drag(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def _on_drag(self, event):
        nx = self.winfo_x() + (event.x - self._drag_x)
        ny = self.winfo_y() + (event.y - self._drag_y)
        self.geometry(f"+{nx}+{ny}")

    def apply_theme(self, t: dict):
        self.configure(bg=t["border"])
        self.inner.configure(bg=t["bg"])
        self.header.configure(bg=t["panel"])
        self.lbl_title.configure(bg=t["panel"], fg=t["accent"])
        self.btn_close.configure(bg=t["panel"], fg=t["muted"])
        self.lbl_hex.configure(bg=t["panel"], fg=t["dim"])
        self.body.configure(bg=t["bg"])

    def set_alpha(self, alpha: float):
        try:
            self.attributes("-alpha", alpha)
        except Exception:
            pass

    def tick(self, now: float, phase: float):
        pass


# ---------------------------------------------------------------------------
# Widget 1: Alien 2D Core (2D PNG Avatar + Counter-Rotating Alien Glyphs + EQ)
# ---------------------------------------------------------------------------
class AlienCoreWidget(AlienFloatingWidget):
    def __init__(self, manager, x: int, y: int):
        super().__init__(manager, "core", "XENO-CORE // 2D AVATAR", "◉", 270, 310, x, y)
        self.state = "idle"
        self.last_state_poll = 0.0
        self.tk_sprites = {}
        self._load_sprites()

        t = manager.theme
        self.canvas = tk.Canvas(self.body, width=266, height=244, bg=t["bg"], highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        # Quick state selector pills at bottom
        self.bar = tk.Frame(self.body, bg=t["panel"], height=30)
        self.bar.pack(fill="x", side="bottom")
        self.state_btns = {}
        for st, label in [("idle", "IDLE"), ("listening", "LISTEN"), ("thinking", "THINK"), ("speaking", "SPEAK")]:
            b = tk.Label(
                self.bar,
                text=label,
                bg=t["bg"],
                fg=t["muted"],
                font=("Consolas", 8, "bold"),
                padx=6,
                pady=3,
                cursor="hand2",
            )
            b.pack(side="left", expand=True, fill="x", padx=2, pady=3)
            b.bind("<Button-1>", lambda e, s=st: self.set_manual_state(s))
            self.state_btns[st] = b

    def _load_sprites(self):
        mapping = {
            "open": "jarvis_face_masked_open.png",
            "half": "jarvis_face_masked_half.png",
            "closed": "jarvis_face_masked_closed.png",
        }
        fallback = os.path.join(BASE_DIR, "jarvis_face.png")
        for key, fname in mapping.items():
            p = os.path.join(BASE_DIR, fname)
            if not os.path.exists(p):
                p = fallback
            if os.path.exists(p):
                try:
                    im = Image.open(p).convert("RGBA").resize((162, 162), Image.Resampling.LANCZOS)
                    self.tk_sprites[key] = ImageTk.PhotoImage(im)
                except Exception:
                    pass
        self._blink_started_at = 0.0
        self._next_blink_at = time.time() + 2.2

    def _current_blink_frame(self, now: float) -> str:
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

    def set_manual_state(self, st: str):
        self.state = st
        try:
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                f.write(st)
        except Exception:
            pass

    def apply_theme(self, t: dict):
        super().apply_theme(t)
        self.canvas.configure(bg=t["bg"])
        self.bar.configure(bg=t["panel"])

    def tick(self, now: float, phase: float):
        if now - self.last_state_poll > 0.25:
            self.last_state_poll = now
            if os.path.exists(STATE_FILE):
                try:
                    st = open(STATE_FILE, "r", encoding="utf-8").read().strip().lower()
                    if st in ("idle", "listening", "thinking", "speaking"):
                        self.state = st
                except Exception:
                    pass

        t = self.manager.theme
        c = self.canvas
        c.delete("all")
        cx, cy = 133, 114

        state_col = {
            "idle": t["accent"],
            "listening": "#00FFB4",
            "thinking": t["warn"],
            "speaking": t["accent2"],
        }.get(self.state, t["accent"])

        # Highlight active state pill
        for st, b in self.state_btns.items():
            if st == self.state:
                b.configure(bg=state_col, fg="#02050A")
            else:
                b.configure(bg=t["bg"], fg=t["muted"])

        # Corner alien brackets
        for x0, y0, dx, dy in [(8, 8, 14, 14), (258, 8, -14, 14), (8, 236, 14, -14), (258, 236, -14, -14)]:
            c.create_line(x0, y0, x0 + dx, y0, fill=t["dim"], width=2)
            c.create_line(x0, y0, x0, y0 + dy, fill=t["dim"], width=2)

        # Counter-rotating alien orbital arcs
        r1 = 92 + 3 * math.sin(phase * 2.2)
        r2 = 102 + 2 * math.cos(phase * 1.5)
        a1 = (phase * 48) % 360
        a2 = (-phase * 32) % 360
        c.create_oval(cx - r1, cy - r1, cx + r1, cy + r1, outline=t["dim"], width=1, dash=(3, 5))
        c.create_arc(cx - r2, cy - r2, cx + r2, cy + r2, start=a1, extent=65, style="arc", outline=state_col, width=2)
        c.create_arc(cx - r2, cy - r2, cx + r2, cy + r2, start=a1 + 180, extent=65, style="arc", outline=state_col, width=2)
        c.create_arc(cx - (r1 - 4), cy - (r1 - 4), cx + (r1 - 4), cy + (r1 - 4), start=a2, extent=40, style="arc", outline=t["accent2"], width=2)

        # Orbiting alien glyphs
        for i in range(6):
            ang = phase * 0.55 + i * (math.pi / 3.0)
            gx = cx + 109 * math.cos(ang)
            gy = cy + 109 * math.sin(ang)
            c.create_text(gx, gy, text=ALIEN_GLYPHS[i], fill=state_col if i % 2 == 0 else t["muted"], font=("Consolas", 9))

        # 2D Masked Avatar with smooth 3-frame eye blinking & gentle float
        blink_key = self._current_blink_frame(now)
        sprite = self.tk_sprites.get(blink_key) or self.tk_sprites.get("open")
        float_y = 3.0 * math.sin(phase * 2.4)
        if sprite:
            c.create_image(cx, cy + float_y, image=sprite)

        # Live 2D Audio Equalizer Waveform at bottom
        bars = 15
        bw = 11
        sx = cx - (bars - 1) * bw / 2.0
        by = 224
        for i in range(bars):
            w_mid = 1.0 - abs(i - (bars - 1) / 2.0) / 8.0
            if self.state == "speaking":
                amp = 4 + 18 * w_mid * (0.5 + 0.5 * math.sin(phase * 9.0 + i * 0.8))
            elif self.state == "listening":
                amp = 3 + 11 * w_mid * (0.5 + 0.5 * math.sin(phase * 5.0 + i * 0.6))
            elif self.state == "thinking":
                amp = 3 + 8 * (0.5 + 0.5 * math.sin(phase * 6.5 + i * 1.1))
            else:
                amp = 2 + 4 * w_mid * (0.5 + 0.5 * math.sin(phase * 2.5 + i * 0.5))
            bx = sx + i * bw
            c.create_line(bx, by - amp, bx, by + 3, fill=state_col, width=4)


# ---------------------------------------------------------------------------
# Widget 2: Live Alien Ship System Telemetry (CPU / RAM / Disk / Net Graphs)
# ---------------------------------------------------------------------------
class TelemetryWidget(AlienFloatingWidget):
    def __init__(self, manager, x: int, y: int):
        super().__init__(manager, "telemetry", "BIO-TELEMETRY // SYS", "◈", 290, 235, x, y)
        t = manager.theme
        self.canvas = tk.Canvas(self.body, width=286, height=205, bg=t["bg"], highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        self.cpu_hist = deque([0.0] * 44, maxlen=44)
        self.ram_hist = deque([0.0] * 44, maxlen=44)
        self.last_sample = 0.0
        self.last_net = psutil.net_io_counters()
        self.net_kbps = 0.0
        self.cpu_val = 0.0
        self.ram_val = 0.0
        self.disk_val = 0.0
        self.proc_count = 0

    def apply_theme(self, t: dict):
        super().apply_theme(t)
        self.canvas.configure(bg=t["bg"])

    def _draw_seg_bar(self, c, x, y, w, h, pct, col, dim):
        segs = 18
        gap = 2
        sw = (w - gap * (segs - 1)) / segs
        lit = int(round(pct / 100.0 * segs))
        for i in range(segs):
            sx = x + i * (sw + gap)
            fill = col if i < lit else dim
            c.create_rectangle(sx, y, sx + sw, y + h, fill=fill, outline="")

    def _draw_sparkline(self, c, hist, x, y, w, h, col, dim):
        c.create_rectangle(x, y, x + w, y + h, fill="#02050B", outline=dim, width=1)
        # Grid lines
        c.create_line(x, y + h * 0.5, x + w, y + h * 0.5, fill=dim, dash=(2, 4))
        pts = []
        n = len(hist)
        for i, v in enumerate(hist):
            px = x + (i / max(1, n - 1)) * w
            py = y + h - (min(100.0, max(0.0, v)) / 100.0) * (h - 4) - 2
            pts.extend([px, py])
        if len(pts) >= 4:
            c.create_line(*pts, fill=col, width=2, smooth=True)

    def tick(self, now: float, phase: float):
        if now - self.last_sample >= 0.65:
            self.last_sample = now
            self.cpu_val = psutil.cpu_percent(interval=None)
            self.ram_val = psutil.virtual_memory().percent
            try:
                self.disk_val = psutil.disk_usage("C:\\").percent
            except Exception:
                self.disk_val = 0.0
            cur_net = psutil.net_io_counters()
            delta_bytes = (cur_net.bytes_recv - self.last_net.bytes_recv) + (cur_net.bytes_sent - self.last_net.bytes_sent)
            self.net_kbps = max(0.0, delta_bytes / 1024.0 / 0.65)
            self.last_net = cur_net
            self.proc_count = len(psutil.pids())
            self.cpu_hist.append(self.cpu_val)
            self.ram_hist.append(self.ram_val)

        t = self.manager.theme
        c = self.canvas
        c.delete("all")

        # CPU row
        c.create_text(12, 14, text="⟁ NEURAL CPU", anchor="w", fill=t["accent"], font=("Consolas", 8, "bold"))
        c.create_text(274, 14, text=f"{self.cpu_val:5.1f}%", anchor="e", fill=t["text"], font=("Consolas", 9, "bold"))
        self._draw_seg_bar(c, 12, 24, 262, 10, self.cpu_val, t["accent"], t["dim"])

        # RAM row
        c.create_text(12, 48, text="⌬ SYNAPTIC RAM", anchor="w", fill=t["accent2"], font=("Consolas", 8, "bold"))
        c.create_text(274, 48, text=f"{self.ram_val:5.1f}%", anchor="e", fill=t["text"], font=("Consolas", 9, "bold"))
        self._draw_seg_bar(c, 12, 58, 262, 10, self.ram_val, t["accent2"], t["dim"])

        # Disk + Net + Procs
        c.create_text(12, 82, text=f"⏣ CORE DISK: {self.disk_val:.0f}%", anchor="w", fill=t["muted"], font=("Consolas", 8))
        c.create_text(274, 82, text=f"NET: {self.net_kbps:.1f} KB/s", anchor="e", fill=t["warn"], font=("Consolas", 8, "bold"))

        # Dual live sparklines
        c.create_text(12, 100, text="CPU WAVEFORM", anchor="w", fill=t["muted"], font=("Consolas", 7))
        c.create_text(150, 100, text="RAM WAVEFORM", anchor="w", fill=t["muted"], font=("Consolas", 7))
        self._draw_sparkline(c, self.cpu_hist, 12, 109, 126, 62, t["accent"], t["dim"])
        self._draw_sparkline(c, self.ram_hist, 148, 109, 126, 62, t["accent2"], t["dim"])

        # Bottom alien status strip
        pulse = "●" if int(phase * 3) % 2 == 0 else "○"
        c.create_text(
            12,
            188,
            text=f"{pulse} PROCS: {self.proc_count}  |  NODE: {platform.node()[:10]}",
            anchor="w",
            fill=t["muted"],
            font=("Consolas", 8),
        )


# ---------------------------------------------------------------------------
# Widget 3: Interactive Hacking-Game Terminal & Alien Hex Stream
# ---------------------------------------------------------------------------
class HackerTerminalWidget(AlienFloatingWidget):
    SIM_LOGS = [
        "[XENO-NET] Quantum handshake synced :: 128-qbit lattice",
        "[TRACE] Routing neural packets via sector 0x7F -> OK",
        "[DECRYPT] Alien cipher block #4092 verified (0.4ms)",
        "[FIREWALL] Bio-shield integrity 99.8% // zero breach",
        "[JARVIS] Cognitive core listening on local bus",
        "[SCAN] Port telemetry nominal :: local sandbox locked",
        "[UPLINK] Signal harmonics calibrated :: 432.8 MHz",
        "[MATRIX] Memory sectors defragmented :: 0 errors",
    ]

    def __init__(self, manager, x: int, y: int):
        super().__init__(manager, "terminal", "CYBER TERMINAL // HACK-HUD", "⟁", 340, 245, x, y)
        t = manager.theme
        self.last_log = 0.0
        self.overdrive = False

        # Quick hack-game buttons
        self.btn_row = tk.Frame(self.body, bg=t["panel"])
        self.btn_row.pack(fill="x", padx=4, pady=(4, 2))
        self.quick_btns = []
        for label, cmd in [("SCAN", "scan"), ("DECRYPT", "decrypt"), ("TRACE", "trace"), ("OVERDRIVE", "overdrive")]:
            b = tk.Label(
                self.btn_row,
                text=label,
                bg=t["bg"],
                fg=t["accent"],
                font=("Consolas", 8, "bold"),
                padx=7,
                pady=2,
                cursor="hand2",
            )
            b.pack(side="left", padx=2, pady=2)
            b.bind("<Button-1>", lambda e, c=cmd: self.run_command(c))
            self.quick_btns.append(b)

        # Scrolling terminal output
        self.text = tk.Text(
            self.body,
            bg="#010408",
            fg=t["text"],
            insertbackground=t["accent"],
            font=("Consolas", 8),
            relief="flat",
            borderwidth=0,
            wrap="word",
            height=10,
        )
        self.text.pack(fill="both", expand=True, padx=6, pady=3)
        self.text.configure(state="disabled")

        # Interactive command input
        self.inp_row = tk.Frame(self.body, bg=t["panel"])
        self.inp_row.pack(fill="x", side="bottom", padx=4, pady=4)
        self.prompt_lbl = tk.Label(self.inp_row, text="root@xeno:~$", bg=t["panel"], fg=t["accent"], font=("Consolas", 8, "bold"))
        self.prompt_lbl.pack(side="left", padx=(4, 4))
        self.entry = tk.Entry(
            self.inp_row,
            bg="#010408",
            fg=t["text"],
            insertbackground=t["accent"],
            font=("Consolas", 8),
            relief="flat",
        )
        self.entry.pack(side="left", fill="x", expand=True, padx=(0, 4), pady=2)
        self.entry.bind("<Return>", self._on_enter)

        self.append_line("⟁ XENO-OS HACKING HUD v2.0 INITIALIZED")
        self.append_line("Type 'help', 'scan', 'decrypt', 'trace', 'sys', 'clear'")

    def append_line(self, line: str):
        self.text.configure(state="normal")
        self.text.insert("end", line + "\n")
        # Keep buffer lean
        lines = int(self.text.index("end-1c").split(".")[0])
        if lines > 60:
            self.text.delete("1.0", f"{lines - 45}.0")
        self.text.see("end")
        self.text.configure(state="disabled")

    def _on_enter(self, event=None):
        cmd = self.entry.get().strip()
        self.entry.delete(0, "end")
        if cmd:
            self.run_command(cmd)

    def run_command(self, cmd: str):
        c = cmd.lower().strip()
        self.append_line(f"> {cmd}")
        if c == "help":
            self.append_line("Commands: scan | decrypt | trace | overdrive | sys | clear")
        elif c == "clear":
            self.text.configure(state="normal")
            self.text.delete("1.0", "end")
            self.text.configure(state="disabled")
        elif c == "scan":
            hx = " ".join(f"{random.randint(0, 255):02X}" for _ in range(8))
            self.append_line(f"[SCAN] Bio-grid sweep complete :: {hx}")
        elif c == "decrypt":
            glyphs = "".join(random.choice(ALIEN_GLYPHS) for _ in range(6))
            self.append_line(f"[DECRYPT] Key {glyphs} :: CIPHER UNLOCKED [OK]")
        elif c == "trace":
            self.append_line(f"[TRACE] Hop1 10.0.x.x -> Hop2 XENO-RELAY -> {random.randint(1, 9)}ms")
        elif c == "overdrive":
            self.overdrive = not self.overdrive
            self.append_line(f"[OVERDRIVE] Stream speed: {'HYPER' if self.overdrive else 'NORMAL'}")
        elif c == "sys":
            self.append_line(f"[SYS] CPU {psutil.cpu_percent()}% | RAM {psutil.virtual_memory().percent}% | OS {platform.system()}")
        else:
            self.append_line(f"[XENO] Executed module '{cmd}' -> STATUS OK")

    def apply_theme(self, t: dict):
        super().apply_theme(t)
        self.btn_row.configure(bg=t["panel"])
        for b in self.quick_btns:
            b.configure(bg=t["bg"], fg=t["accent"])
        self.text.configure(fg=t["text"], insertbackground=t["accent"])
        self.inp_row.configure(bg=t["panel"])
        self.prompt_lbl.configure(bg=t["panel"], fg=t["accent"])
        self.entry.configure(fg=t["text"], insertbackground=t["accent"])

    def tick(self, now: float, phase: float):
        interval = 0.55 if self.overdrive else 2.8
        if now - self.last_log >= interval:
            self.last_log = now
            ts = time.strftime("%H:%M:%S")
            msg = random.choice(self.SIM_LOGS)
            hx = f"0x{random.randint(0x1000, 0xFFFF):04X}"
            self.append_line(f"[{ts}] {hx} {msg}")


# ---------------------------------------------------------------------------
# Widget 4: Alien Bio-Radar & Dual-Phase Oscilloscope
# ---------------------------------------------------------------------------
class AlienRadarWidget(AlienFloatingWidget):
    def __init__(self, manager, x: int, y: int):
        super().__init__(manager, "radar", "XENO RADAR // SIGNAL", "◎", 230, 265, x, y)
        t = manager.theme
        self.canvas = tk.Canvas(self.body, width=226, height=235, bg=t["bg"], highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.blips = [
            (random.uniform(0.25, 0.85), random.uniform(0, 2 * math.pi), random.choice(ALIEN_GLYPHS))
            for _ in range(5)
        ]

    def apply_theme(self, t: dict):
        super().apply_theme(t)
        self.canvas.configure(bg=t["bg"])

    def tick(self, now: float, phase: float):
        t = self.manager.theme
        c = self.canvas
        c.delete("all")

        cx, cy = 113, 92
        R = 76

        # Concentric radar rings & crosshairs
        for frac in (0.33, 0.66, 1.0):
            r = R * frac
            c.create_oval(cx - r, cy - r, cx + r, cy + r, outline=t["dim"], width=1)
        c.create_line(cx - R, cy, cx + R, cy, fill=t["dim"], dash=(2, 4))
        c.create_line(cx, cy - R, cx, cy + R, fill=t["dim"], dash=(2, 4))

        # Rotating sweep wedge
        sweep_deg = (phase * 78) % 360
        c.create_arc(cx - R, cy - R, cx + R, cy + R, start=sweep_deg, extent=38, fill=t["dim"], outline="")
        rad = math.radians(-sweep_deg)
        c.create_line(cx, cy, cx + R * math.cos(rad), cy + R * math.sin(rad), fill=t["accent"], width=2)

        # Pulsing alien signal blips
        for dist, ang, gl in self.blips:
            bx = cx + R * dist * math.cos(ang + phase * 0.08)
            by = cy + R * dist * math.sin(ang + phase * 0.08)
            pr = 2.5 + 1.5 * math.sin(phase * 4.0 + dist * 10)
            c.create_oval(bx - pr, by - pr, bx + pr, by + pr, fill=t["accent2"], outline="")
            c.create_text(bx + 10, by - 6, text=gl, fill=t["muted"], font=("Consolas", 7))

        # Dual-phase Alien Oscilloscope at bottom
        oy = 200
        c.create_rectangle(10, 176, 216, 224, fill="#010408", outline=t["dim"])
        pts1, pts2 = [], []
        for i in range(0, 200, 4):
            x = 13 + i
            y1 = oy + 14 * math.sin(phase * 4.5 + i * 0.07) * math.cos(i * 0.02 + phase)
            y2 = oy + 10 * math.cos(phase * 3.2 - i * 0.09)
            pts1.extend([x, y1])
            pts2.extend([x, y2])
        c.create_line(*pts1, fill=t["accent"], width=2, smooth=True)
        c.create_line(*pts2, fill=t["accent2"], width=1, smooth=True)


# ---------------------------------------------------------------------------
# Widget 5: Quick Ops & Theme / Opacity Dock
# ---------------------------------------------------------------------------
class QuickOpsWidget(AlienFloatingWidget):
    def __init__(self, manager, x: int, y: int):
        super().__init__(manager, "ops", "QUICK OPS // CONTROL", "⚡", 230, 235, x, y)
        t = manager.theme
        self.btns = []

        # Launchers
        self._add_btn("▶ LAUNCH JARVIS PANEL", self._launch_panel)
        self._add_btn("◈ LAUNCH 3D FACE", self._launch_3d)
        self._add_btn("⟁ RESET HUD LAYOUT", manager.reset_layout)

        # Theme switcher
        self.lbl_theme = tk.Label(self.body, text="ALIEN THEME MATRIX", bg=t["bg"], fg=t["muted"], font=("Consolas", 8, "bold"))
        self.lbl_theme.pack(pady=(6, 2))
        self.theme_frame = tk.Frame(self.body, bg=t["bg"])
        self.theme_frame.pack(fill="x", padx=8)
        self.theme_btns = []
        for idx, name in enumerate(THEMES.keys()):
            b = tk.Label(
                self.theme_frame,
                text=name.split()[0],
                bg=t["panel"],
                fg=THEMES[name]["accent"],
                font=("Consolas", 8, "bold"),
                padx=6,
                pady=3,
                cursor="hand2",
            )
            b.grid(row=idx // 2, column=idx % 2, sticky="ew", padx=2, pady=2)
            b.bind("<Button-1>", lambda e, n=name: manager.set_theme(n))
            self.theme_btns.append(b)
        self.theme_frame.columnconfigure(0, weight=1)
        self.theme_frame.columnconfigure(1, weight=1)

        # Opacity slider
        self.lbl_alpha = tk.Label(self.body, text="HUD GLASS OPACITY", bg=t["bg"], fg=t["muted"], font=("Consolas", 8, "bold"))
        self.lbl_alpha.pack(pady=(6, 0))
        self.alpha_scale = tk.Scale(
            self.body,
            from_=0.45,
            to=1.0,
            resolution=0.05,
            orient="horizontal",
            bg=t["bg"],
            fg=t["accent"],
            troughcolor=t["panel"],
            highlightthickness=0,
            showvalue=False,
            command=lambda v: manager.set_alpha(float(v)),
        )
        self.alpha_scale.set(manager.alpha)
        self.alpha_scale.pack(fill="x", padx=12, pady=(0, 6))

    def _add_btn(self, text, cmd):
        t = self.manager.theme
        b = tk.Label(
            self.body,
            text=text,
            bg=t["panel"],
            fg=t["text"],
            font=("Consolas", 8, "bold"),
            pady=5,
            cursor="hand2",
        )
        b.pack(fill="x", padx=8, pady=3)
        b.bind("<Button-1>", lambda e: cmd())
        self.btns.append(b)

    def _launch_panel(self):
        script = os.path.join(BASE_DIR, "START_JARVIS.py")
        if os.path.exists(script):
            subprocess.Popen([sys.executable, script], cwd=BASE_DIR)

    def _launch_3d(self):
        subprocess.Popen([sys.executable, "-m", "engine.face3d_run"], cwd=BASE_DIR)

    def apply_theme(self, t: dict):
        super().apply_theme(t)
        for b in self.btns:
            b.configure(bg=t["panel"], fg=t["text"])
        self.lbl_theme.configure(bg=t["bg"], fg=t["muted"])
        self.theme_frame.configure(bg=t["bg"])
        self.lbl_alpha.configure(bg=t["bg"], fg=t["muted"])
        self.alpha_scale.configure(bg=t["bg"], fg=t["accent"], troughcolor=t["panel"])


# ---------------------------------------------------------------------------
# Master Top Windows 10 Game Bar Controller
# ---------------------------------------------------------------------------
class AlienGameBarManager:
    def __init__(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.alpha = 0.90
        self.root.attributes("-alpha", self.alpha)

        self.theme_name = "XENO CYAN"
        self.theme = THEMES[self.theme_name]
        self.widgets_visible = True
        self.phase = 0.0
        self._drag_x = 0
        self._drag_y = 0

        sw = self.root.winfo_screenwidth()
        bar_w, bar_h = 740, 42
        bx = max(20, (sw - bar_w) // 2)
        self.root.geometry(f"{bar_w}x{bar_h}+{bx}+14")
        self.root.configure(bg=self.theme["border"])

        self.bar_inner = tk.Frame(self.root, bg=self.theme["bg"])
        self.bar_inner.pack(fill="both", expand=True, padx=1, pady=1)

        # Left Brand Badge
        self.lbl_brand = tk.Label(
            self.bar_inner,
            text=" ⟁ XENO GAME BAR ",
            bg=self.theme["panel"],
            fg=self.theme["accent"],
            font=("Consolas", 9, "bold"),
        )
        self.lbl_brand.pack(side="left", fill="y", padx=(4, 6), pady=4)
        self.lbl_brand.bind("<ButtonPress-1>", self._start_drag)
        self.lbl_brand.bind("<B1-Motion>", self._on_drag)

        # Module Toggle Pills (like Windows 10 Game Bar!)
        self.toggle_btns = {}
        pills = [
            ("core", "◉ CORE"),
            ("telemetry", "◈ TELEMETRY"),
            ("terminal", "⟁ TERMINAL"),
            ("radar", "◎ RADAR"),
            ("ops", "⚡ OPS"),
        ]
        for key, label in pills:
            b = tk.Label(
                self.bar_inner,
                text=label,
                bg=self.theme["panel"],
                fg=self.theme["accent"],
                font=("Consolas", 8, "bold"),
                padx=8,
                pady=4,
                cursor="hand2",
            )
            b.pack(side="left", padx=3, pady=5)
            b.bind("<Button-1>", lambda e, k=key: self.toggle_widget(k))
            self.toggle_btns[key] = b

        # Right side: Clock + Hide + Exit
        self.btn_exit = tk.Label(
            self.bar_inner,
            text=" ✕ ",
            bg=self.theme["panel"],
            fg=self.theme["accent2"],
            font=("Consolas", 9, "bold"),
            cursor="hand2",
        )
        self.btn_exit.pack(side="right", padx=(2, 6), pady=5)
        self.btn_exit.bind("<Button-1>", lambda e: self.root.destroy())

        self.btn_hide = tk.Label(
            self.bar_inner,
            text=" HIDE ",
            bg=self.theme["panel"],
            fg=self.theme["muted"],
            font=("Consolas", 8, "bold"),
            cursor="hand2",
        )
        self.btn_hide.pack(side="right", padx=3, pady=5)
        self.btn_hide.bind("<Button-1>", lambda e: self.toggle_all_visibility())

        self.lbl_clock = tk.Label(
            self.bar_inner,
            text="00:00:00",
            bg=self.theme["bg"],
            fg=self.theme["text"],
            font=("Consolas", 9, "bold"),
        )
        self.lbl_clock.pack(side="right", padx=8)

        # Spawn all 5 independent floating widgets arranged cleanly around screen edges
        self.widgets = {}
        self.visible_map = {"core": True, "telemetry": True, "terminal": True, "radar": True, "ops": True}
        self._spawn_widgets()
        self._refresh_pill_styles()

        self.root.bind("<F8>", lambda e: self.toggle_all_visibility())
        self.root.bind("<Control-q>", lambda e: self.root.destroy())
        self._tick()

    def _default_positions(self):
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        return {
            "core": (24, 72),
            "telemetry": (sw - 314, 72),
            "terminal": (24, max(395, sh - 295)),
            "radar": (sw - 254, max(325, sh - 315)),
            "ops": (max(380, (sw - 230) // 2), max(380, sh - 285)),
        }

    def _spawn_widgets(self):
        pos = self._default_positions()
        self.widgets["core"] = AlienCoreWidget(self, *pos["core"])
        self.widgets["telemetry"] = TelemetryWidget(self, *pos["telemetry"])
        self.widgets["terminal"] = HackerTerminalWidget(self, *pos["terminal"])
        self.widgets["radar"] = AlienRadarWidget(self, *pos["radar"])
        self.widgets["ops"] = QuickOpsWidget(self, *pos["ops"])

    def reset_layout(self):
        pos = self._default_positions()
        for k, w in self.widgets.items():
            x, y = pos[k]
            w.geometry(f"+{x}+{y}")
            if not self.visible_map[k]:
                self.toggle_widget(k, force=True)

    def _start_drag(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def _on_drag(self, event):
        nx = self.root.winfo_x() + (event.x - self._drag_x)
        ny = self.root.winfo_y() + (event.y - self._drag_y)
        self.root.geometry(f"+{nx}+{ny}")

    def toggle_widget(self, key: str, force=None):
        vis = (not self.visible_map[key]) if force is None else bool(force)
        self.visible_map[key] = vis
        w = self.widgets[key]
        if vis:
            w.deiconify()
            w.attributes("-topmost", True)
        else:
            w.withdraw()
        self._refresh_pill_styles()

    def toggle_all_visibility(self):
        self.widgets_visible = not self.widgets_visible
        for k, w in self.widgets.items():
            if self.widgets_visible and self.visible_map[k]:
                w.deiconify()
            else:
                w.withdraw()
        self.btn_hide.configure(text=" HIDE " if self.widgets_visible else " SHOW ")

    def set_theme(self, name: str):
        if name not in THEMES:
            return
        self.theme_name = name
        self.theme = THEMES[name]
        t = self.theme
        self.root.configure(bg=t["border"])
        self.bar_inner.configure(bg=t["bg"])
        self.lbl_brand.configure(bg=t["panel"], fg=t["accent"])
        self.lbl_clock.configure(bg=t["bg"], fg=t["text"])
        self.btn_hide.configure(bg=t["panel"], fg=t["muted"])
        self.btn_exit.configure(bg=t["panel"], fg=t["accent2"])
        for w in self.widgets.values():
            w.apply_theme(t)
        self._refresh_pill_styles()

    def set_alpha(self, alpha: float):
        self.alpha = max(0.45, min(1.0, alpha))
        self.root.attributes("-alpha", self.alpha)
        for w in self.widgets.values():
            w.set_alpha(self.alpha)

    def _refresh_pill_styles(self):
        t = self.theme
        for k, b in self.toggle_btns.items():
            if self.visible_map[k]:
                b.configure(bg=t["accent"], fg="#02050A")
            else:
                b.configure(bg=t["panel"], fg=t["muted"])

    def _tick(self):
        now = time.time()
        self.phase += 0.06
        self.lbl_clock.configure(text=time.strftime("%H:%M:%S"))
        for k, w in self.widgets.items():
            if self.widgets_visible and self.visible_map[k]:
                try:
                    w.tick(now, self.phase)
                except Exception:
                    pass
        self.root.after(55, self._tick)

    def run(self):
        self.root.mainloop()


def main():
    os.chdir(BASE_DIR)
    app = AlienGameBarManager()
    app.run()


if __name__ == "__main__":
    main()
