#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JARVIS 3D Neural Face Renderer (Panda3D)
========================================
Real-time 60 FPS studio-lit 3D face renderer for JARVIS-AI.
Drives the 7-bone rigged jarvis_face.glb (Head, Jaw, Eye_L, Eye_R, Eyelid_L, Eyelid_R)
based on jarvis_face.state: idle / listening / thinking / speaking.
"""

import math
import os
import random
import sys
import time

# --- 1. SAFE IMPORTS ---
try:
    from panda3d.core import (
        AmbientLight,
        AntialiasAttrib,
        DirectionalLight,
        Filename,
        PointLight,
        Vec3,
        Vec4,
        loadPrcFileData,
    )
    from direct.showbase.ShowBase import ShowBase
    from direct.task import Task
    from direct.actor.Actor import Actor
    import gltf  # noqa: F401 - registers glTF/GLB loader for Panda3D
except ImportError as e:
    print("[!] CRITICAL: Missing libraries. Please run: pip install panda3d panda3d-gltf")
    print(f"Error detail: {e}")
    time.sleep(10)
    sys.exit(1)


def _to_panda_path(win_path: str) -> str:
    """Convert a Windows absolute path to a Panda3D-safe forward-slash path."""
    return Filename.fromOsSpecific(os.path.abspath(win_path)).getFullpath()


# --- 2. WINDOW & RENDER QUALITY CONFIG ---
loadPrcFileData("", "window-title JARVIS 3D Face")
loadPrcFileData("", "win-size 640 640")
loadPrcFileData("", "win-origin -1 -1")
loadPrcFileData("", "undecorated 0")
loadPrcFileData("", "win-transparent 0")
loadPrcFileData("", "framebuffer-multisample 1")
loadPrcFileData("", "multisamples 4")
loadPrcFileData("", "show-frame-rate-meter #f")
loadPrcFileData("", "sync-video 1")


class FaceApp(ShowBase):
    def __init__(self, model_path: str, state_path: str):
        try:
            print("--- JARVIS 3D FACE BOOT ---")
            super().__init__()
            self.disableMouse()
            self.model_path = model_path
            self.state_path = state_path

            # Deep sleek studio dark-blue background
            self.setBackgroundColor(0.04, 0.06, 0.10, 1.0)
            self.render.setAntialias(AntialiasAttrib.MAuto)

            print(f">> Loading 3D face model: {model_path}")
            if not os.path.exists(model_path):
                print(f"[!] ERROR: Model not found at {model_path}")
                return

            panda_path = _to_panda_path(model_path)

            # Bind controllable skeleton joints (preserving exact bind-pose rest positions!)
            self.head_joint = None
            self.jaw_joint = None
            self.eye_l_joint = None
            self.eye_r_joint = None
            self.eyelid_l_joint = None
            self.eyelid_r_joint = None

            self.head_rest = Vec3(0, 0, 0)
            self.jaw_rest = Vec3(0, 0, 0)
            self.eye_l_rest = Vec3(0, 0, 0)
            self.eye_r_rest = Vec3(0, 0, 0)
            self.eyelid_l_rest = Vec3(0, 0, 0)
            self.eyelid_r_rest = Vec3(0, 0, 0)

            try:
                self.face = Actor(panda_path)
                self.head_joint = self._bind_joint("Head")
                self.jaw_joint = self._bind_joint("Jaw")
                self.eye_l_joint = self._bind_joint("Eye_L")
                self.eye_r_joint = self._bind_joint("Eye_R")
                self.eyelid_l_joint = self._bind_joint("Eyelid_L")
                self.eyelid_r_joint = self._bind_joint("Eyelid_R")

                if self.head_joint:
                    self.head_rest = Vec3(self.head_joint.getPos())
                if self.jaw_joint:
                    self.jaw_rest = Vec3(self.jaw_joint.getPos())
                if self.eye_l_joint:
                    self.eye_l_rest = Vec3(self.eye_l_joint.getPos())
                if self.eye_r_joint:
                    self.eye_r_rest = Vec3(self.eye_r_joint.getPos())
                if self.eyelid_l_joint:
                    self.eyelid_l_rest = Vec3(self.eyelid_l_joint.getPos())
                if self.eyelid_r_joint:
                    self.eyelid_r_rest = Vec3(self.eyelid_r_joint.getPos())

                print("[OK] Rigged Actor & 6 facial joints bound successfully.")
            except Exception as actor_err:
                print(f"[!] Actor load fallback ({actor_err}); loading static model...")
                self.face = self.loader.loadModel(panda_path)

            self.face.reparentTo(self.render)
            # Model faces -Y in Panda3D Z-up coordinates -> directly faces camera at (0, 0, 0)
            self.face.setPos(0.0, 3.65, -0.04)
            self.face.setHpr(0.0, 0.0, 0.0)
            self.face.setScale(1.42)

            # Setup 3-Point Studio + Cyan AI Rim Lighting
            self._setup_lights()
            self.render.setShaderAuto()

            # Animation state
            self.current_state = "idle"
            self.last_state_check = 0.0
            self.mouth_val = 0.0
            self.blink_val = 0.0
            self.blink_timer = 2.5
            self.is_blinking = False

            # Lifelike saccadic eye target
            self.eye_target_h = 0.0
            self.eye_target_p = 0.0
            self.eye_curr_h = 0.0
            self.eye_curr_p = 0.0
            self.eye_next_shift = time.time() + 1.5

            print("[ONLINE] JARVIS 3D Face is now Online.")
            self.taskMgr.add(self._update, "update_task")

        except Exception as e:
            print(f"\n[!] STARTUP ERROR: {e}")
            import traceback
            traceback.print_exc()
            time.sleep(15)
            sys.exit(1)

    def _bind_joint(self, name: str):
        try:
            joint = self.face.control_joint(None, "modelRoot", name)
            return joint if joint and not joint.isEmpty() else None
        except Exception:
            return None

    def _setup_lights(self):
        # 1. Soft neutral-warm ambient fill
        al = AmbientLight("ambient_fill")
        al.setColor(Vec4(0.32, 0.32, 0.36, 1.0))
        self.render.setLight(self.render.attachNewNode(al))

        # 2. Warm studio key light (front-top-right)
        kl = DirectionalLight("studio_key")
        kl.setColor(Vec4(1.0, 0.94, 0.88, 1.0))
        klnp = self.render.attachNewNode(kl)
        klnp.setHpr(28, -22, 0)
        self.render.setLight(klnp)

        # 3. Soft cool fill light (front-left)
        fl = DirectionalLight("studio_fill")
        fl.setColor(Vec4(0.38, 0.44, 0.56, 1.0))
        flnp = self.render.attachNewNode(fl)
        flnp.setHpr(-48, -10, 0)
        self.render.setLight(flnp)

        # 4. Subtle electric-cyan JARVIS AI rim light (back-left)
        self.rim_light = DirectionalLight("jarvis_rim")
        self.rim_light.setColor(Vec4(0.0, 0.65, 0.95, 1.0))
        rlnp = self.render.attachNewNode(self.rim_light)
        rlnp.setHpr(155, -18, 0)
        self.render.setLight(rlnp)

        # 5. Subtle camera-mounted eye catchlight
        pl = PointLight("eye_catchlight")
        pl.setColor(Vec4(0.35, 0.34, 0.32, 1.0))
        plnp = self.camera.attachNewNode(pl)
        plnp.setPos(0.4, 0.5, 0.6)
        self.render.setLight(plnp)

    def _poll_state(self, now: float):
        if now - self.last_state_check > 0.08:
            if os.path.exists(self.state_path):
                try:
                    with open(self.state_path, "r", encoding="utf-8") as f:
                        st = f.read().strip().lower()
                        if st:
                            self.current_state = st
                except Exception:
                    pass
            self.last_state_check = now

    def _update_animations(self, now: float, dt: float):
        self._poll_state(now)
        dt = min(dt, 0.05)

        # --- State-responsive cyan rim light ---
        if self.current_state in ("listening", "thinking"):
            pulse = 0.75 + 0.25 * math.sin(now * 5.0)
            self.rim_light.setColor(Vec4(0.0, 0.85 * pulse, 1.0 * pulse, 1.0))
        elif self.current_state in ("speaking", "talking"):
            pulse = 0.70 + 0.20 * math.sin(now * 9.0)
            self.rim_light.setColor(Vec4(0.05, 0.78 * pulse, 1.0 * pulse, 1.0))
        else:
            self.rim_light.setColor(Vec4(0.0, 0.55, 0.85, 1.0))

        # --- Mouth / Jaw lip-sync ---
        if self.current_state in ("talking", "speaking"):
            # Natural multi-syllable speech rhythm
            wave = (
                0.45
                + 0.30 * math.sin(now * 13.5)
                + 0.20 * math.sin(now * 21.0 + 1.2)
                + 0.12 * math.sin(now * 7.3)
            )
            target_mouth = max(0.0, min(1.0, wave))
        else:
            target_mouth = 0.0

        self.mouth_val += (target_mouth - self.mouth_val) * min(1.0, dt * 16.0)

        if self.jaw_joint:
            self.jaw_joint.setPos(
                self.jaw_rest.x,
                self.jaw_rest.y,
                self.jaw_rest.z - self.mouth_val * 0.042,
            )
            self.jaw_joint.setHpr(0.0, -self.mouth_val * 7.5, 0.0)

        # --- Natural blinking ---
        self.blink_timer -= dt
        if self.blink_timer <= 0.0:
            if not self.is_blinking:
                self.is_blinking = True
                self.blink_timer = 0.13
            else:
                self.is_blinking = False
                self.blink_timer = random.uniform(2.6, 5.2)

        target_blink = 1.0 if self.is_blinking else 0.0
        self.blink_val += (target_blink - self.blink_val) * min(1.0, dt * 28.0)

        if self.eyelid_l_joint:
            self.eyelid_l_joint.setPos(
                self.eyelid_l_rest.x,
                self.eyelid_l_rest.y,
                self.eyelid_l_rest.z - self.blink_val * 0.036,
            )
        if self.eyelid_r_joint:
            self.eyelid_r_joint.setPos(
                self.eyelid_r_rest.x,
                self.eyelid_r_rest.y,
                self.eyelid_r_rest.z - self.blink_val * 0.036,
            )

        # --- Lifelike saccadic eye gaze ---
        if now >= self.eye_next_shift:
            if self.current_state in ("listening", "speaking", "talking"):
                # Attentive eye contact with subtle micro-glances
                self.eye_target_h = random.uniform(-3.5, 3.5)
                self.eye_target_p = random.uniform(-2.0, 2.0)
                self.eye_next_shift = now + random.uniform(1.2, 2.8)
            elif self.current_state == "thinking":
                # Slight thoughtful upward/sideways glance
                self.eye_target_h = random.uniform(-9.0, 9.0)
                self.eye_target_p = random.uniform(2.0, 6.0)
                self.eye_next_shift = now + random.uniform(0.9, 1.8)
            else:
                self.eye_target_h = random.uniform(-6.5, 6.5)
                self.eye_target_p = random.uniform(-3.0, 3.0)
                self.eye_next_shift = now + random.uniform(1.6, 3.8)

        eye_lerp = min(1.0, dt * 10.0)
        self.eye_curr_h += (self.eye_target_h - self.eye_curr_h) * eye_lerp
        self.eye_curr_p += (self.eye_target_p - self.eye_curr_p) * eye_lerp

        if self.eye_l_joint and self.eye_r_joint:
            self.eye_l_joint.setHpr(self.eye_curr_h, self.eye_curr_p, 0.0)
            self.eye_r_joint.setHpr(self.eye_curr_h, self.eye_curr_p, 0.0)

        # --- Natural head sway & state posture ---
        if self.current_state == "listening":
            h = math.sin(now * 0.7) * 2.5
            p = 2.0 + math.cos(now * 0.5) * 1.5
            r = 2.5 + math.sin(now * 0.4) * 1.0  # slight attentive head tilt
        elif self.current_state == "thinking":
            h = math.sin(now * 0.5) * 4.5
            p = 3.0 + math.sin(now * 0.8) * 2.0
            r = -2.0 + math.cos(now * 0.6) * 1.5
        elif self.current_state in ("speaking", "talking"):
            h = math.sin(now * 1.1) * 3.5
            p = math.cos(now * 1.6) * 2.2
            r = math.sin(now * 0.9) * 1.8
        else:
            h = math.sin(now * 0.45) * 2.8
            p = math.cos(now * 0.35) * 1.6
            r = math.sin(now * 0.65) * 1.0

        if self.head_joint:
            self.head_joint.setPos(self.head_rest)
            self.head_joint.setHpr(h, p, r)
        else:
            self.face.setHpr(h, p, r)

    def _update(self, task):
        try:
            now = time.time()
            dt = self.clock.getDt()
            self._update_animations(now, dt)
        except Exception as e:
            print(f"[FACE3D] Update loop error: {e}")
        return Task.cont


def main():
    _project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    model_path = os.path.join(_project_dir, "jarvis_face.glb")
    state_path = os.path.join(_project_dir, "jarvis_face.state")

    app = FaceApp(model_path, state_path)
    app.run()


if __name__ == "__main__":
    main()
