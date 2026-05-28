import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import json
import os
import math
import winsound
import threading

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

# ── Warm light palette ──────────────────────────────────────────────────────
BG        = "#F7F2EC"   # 背景
PANEL     = "#EAE3DB"   # 辅助/面板
PANEL_LT  = "#F1E8E0"   # 浅辅助
DIVIDER   = "#E5E0DA"   # 分割线/轨道
MUTED     = "#D9D2CC"   # 弱化/禁用
TEXT      = "#6F655E"   # 文本
TEXT_MUTED = "#B0A89E"  # 次要文本

SETTINGS_FILE = os.path.join(os.path.dirname(__file__), "pomodoro_settings.json")

DEFAULT_SETTINGS = {
    "pomodoro": 25,
    "short_break": 5,
    "long_break": 15,
    "long_break_interval": 4,
    "auto_start_breaks": False,
    "auto_start_pomodoros": False,
}

MODES = {
    "pomodoro":    {"label": "专注",   "color": "#C65A4A", "hover": "#A94A3C"},
    "short_break": {"label": "短休息", "color": "#8FA88A", "hover": "#788F73"},
    "long_break":  {"label": "长休息", "color": "#7A9BAD", "hover": "#648394"},
}


def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {**DEFAULT_SETTINGS, **data}
        except Exception:
            pass
    return DEFAULT_SETTINGS.copy()


def save_settings(settings):
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)


def play_beep(times=3):
    def _beep():
        for _ in range(times):
            winsound.Beep(880, 300)
            import time; time.sleep(0.15)
    threading.Thread(target=_beep, daemon=True).start()


class CircularProgressCanvas(tk.Canvas):
    def __init__(self, parent, size=280, **kwargs):
        super().__init__(parent, width=size, height=size,
                         bg=BG, highlightthickness=0, **kwargs)
        self.size = size
        self.progress = 1.0
        self.arc_color = MODES["pomodoro"]["color"]
        self.track_color = DIVIDER
        self.time_text = "25:00"
        self.hint_text = "专注时间"
        self.hint_color = MODES["pomodoro"]["color"]
        self._draw()

    def set_progress(self, value, color=None):
        self.progress = max(0.0, min(1.0, value))
        if color:
            self.arc_color = color
        self._draw()

    def set_texts(self, time_text, hint_text=None, hint_color=None):
        self.time_text = time_text
        if hint_text is not None:
            self.hint_text = hint_text
        if hint_color is not None:
            self.hint_color = hint_color
        self._draw()

    def _draw(self):
        self.delete("all")
        cx, cy = self.size / 2, self.size / 2
        r = self.size / 2 - 20

        # soft shadow ring
        self.create_oval(cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2,
                         outline=PANEL, width=16)
        # track
        self.create_oval(cx - r, cy - r, cx + r, cy + r,
                         outline=self.track_color, width=12)
        # progress arc
        if self.progress > 0:
            extent = -self.progress * 360
            self.create_arc(cx - r, cy - r, cx + r, cy + r,
                            start=90, extent=extent,
                            outline=self.arc_color, width=12,
                            style="arc")
        # tip dot
        if self.progress > 0:
            angle_rad = math.radians(90 - self.progress * 360)
            tx = cx + r * math.cos(angle_rad)
            ty = cy - r * math.sin(angle_rad)
            self.create_oval(tx - 7, ty - 7, tx + 7, ty + 7,
                             fill=self.arc_color, outline=BG, width=2)

        # time digits — drawn directly on canvas, no background box
        self.create_text(cx, cy - 14,
                         text=self.time_text,
                         font=("Segoe UI", 46, "bold"),
                         fill=TEXT, anchor="center")
        # mode hint label
        self.create_text(cx, cy + 26,
                         text=self.hint_text,
                         font=("Microsoft YaHei UI", 10),
                         fill=self.hint_color, anchor="center")


class SettingsDialog(ctk.CTkToplevel):
    def __init__(self, parent, settings, on_save):
        super().__init__(parent)
        self.title("设置")
        self.geometry("380x440")
        self.resizable(False, False)
        self.configure(fg_color=BG)
        self.grab_set()
        self.settings = settings.copy()
        self.on_save = on_save

        pad = {"padx": 24, "pady": 6}

        ctk.CTkLabel(self, text="时间设置（分钟）",
                     font=ctk.CTkFont(size=15, weight="bold"),
                     text_color=TEXT).pack(pady=(24, 8))

        fields = [
            ("专注时长", "pomodoro"),
            ("短休息时长", "short_break"),
            ("长休息时长", "long_break"),
            ("长休息间隔（番茄数）", "long_break_interval"),
        ]
        self.entries = {}
        for label, key in fields:
            row = ctk.CTkFrame(self, fg_color=PANEL_LT, corner_radius=8)
            row.pack(fill="x", **pad)
            ctk.CTkLabel(row, text=label, anchor="w",
                         text_color=TEXT,
                         font=ctk.CTkFont(size=13)).pack(side="left", padx=12, pady=8)
            var = ctk.StringVar(value=str(self.settings[key]))
            entry = ctk.CTkEntry(row, textvariable=var, width=72,
                                 fg_color=BG, border_color=DIVIDER,
                                 text_color=TEXT)
            entry.pack(side="right", padx=12, pady=8)
            self.entries[key] = var

        ctk.CTkLabel(self, text="自动开始",
                     font=ctk.CTkFont(size=15, weight="bold"),
                     text_color=TEXT).pack(pady=(16, 4))

        self.auto_breaks = ctk.BooleanVar(value=self.settings["auto_start_breaks"])
        self.auto_poms = ctk.BooleanVar(value=self.settings["auto_start_pomodoros"])

        for text, var in [("自动开始休息", self.auto_breaks),
                           ("自动开始下一个番茄", self.auto_poms)]:
            ctk.CTkSwitch(self, text=text, variable=var,
                          text_color=TEXT,
                          button_color=MODES["pomodoro"]["color"],
                          button_hover_color=MODES["pomodoro"]["hover"],
                          progress_color=MODES["pomodoro"]["color"]).pack(**pad, anchor="w")

        ctk.CTkButton(self, text="保存", command=self._save,
                      fg_color=MODES["pomodoro"]["color"],
                      hover_color=MODES["pomodoro"]["hover"],
                      text_color="white",
                      font=ctk.CTkFont(size=14, weight="bold"),
                      height=40, corner_radius=20).pack(pady=20, padx=24, fill="x")

    def _save(self):
        try:
            new = {
                "pomodoro": int(self.entries["pomodoro"].get()),
                "short_break": int(self.entries["short_break"].get()),
                "long_break": int(self.entries["long_break"].get()),
                "long_break_interval": int(self.entries["long_break_interval"].get()),
                "auto_start_breaks": self.auto_breaks.get(),
                "auto_start_pomodoros": self.auto_poms.get(),
            }
            for k, v in new.items():
                if k not in ("auto_start_breaks", "auto_start_pomodoros") and v <= 0:
                    raise ValueError
        except ValueError:
            messagebox.showerror("错误", "请输入有效的正整数", parent=self)
            return
        self.on_save(new)
        self.destroy()


class PomodoroApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("番茄钟")
        self.geometry("420x640")
        self.resizable(False, False)
        self.configure(fg_color=BG)

        self.settings = load_settings()
        self.mode = "pomodoro"
        self.running = False
        self.completed_pomodoros = 0
        self.remaining_seconds = 0
        self.total_seconds = 0
        self._after_id = None

        self._build_ui()
        self._apply_mode("pomodoro")

    def _build_ui(self):
        # ── Header ────────────────────────────────────────────────────────────
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=24, pady=(20, 0))

        ctk.CTkLabel(top, text="番茄钟",
                     font=ctk.CTkFont(size=20, weight="bold"),
                     text_color=TEXT).pack(side="left")

        ctk.CTkButton(top, text="⚙", width=34, height=34,
                      font=ctk.CTkFont(size=16),
                      fg_color=PANEL, hover_color=DIVIDER,
                      text_color=TEXT, corner_radius=17,
                      border_width=0,
                      command=self._open_settings).pack(side="right")

        # ── Mode tabs ─────────────────────────────────────────────────────────
        tab_frame = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=14)
        tab_frame.pack(padx=24, pady=16, fill="x")
        self.mode_btns = {}
        for mode, info in MODES.items():
            btn = ctk.CTkButton(
                tab_frame, text=info["label"], height=36,
                fg_color="transparent",
                hover_color=DIVIDER,
                text_color=TEXT_MUTED,
                font=ctk.CTkFont(size=13),
                corner_radius=10,
                command=lambda m=mode: self._switch_mode(m)
            )
            btn.pack(side="left", expand=True, fill="x", padx=4, pady=4)
            self.mode_btns[mode] = btn

        # ── Canvas ring ───────────────────────────────────────────────────────
        self.canvas = CircularProgressCanvas(self, size=260)
        self.canvas.pack(pady=4)

        # ── Session dots ──────────────────────────────────────────────────────
        dot_frame = ctk.CTkFrame(self, fg_color="transparent")
        dot_frame.pack(pady=6)
        self.dot_label = ctk.CTkLabel(dot_frame, text="",
                                      font=ctk.CTkFont(size=16),
                                      text_color=TEXT)
        self.dot_label.pack()
        self._update_dots()

        # ── Control buttons ───────────────────────────────────────────────────
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(pady=14)

        self.reset_btn = ctk.CTkButton(
            btn_row, text="↺", width=46, height=46,
            font=ctk.CTkFont(size=18),
            fg_color=PANEL, hover_color=DIVIDER,
            text_color=TEXT, corner_radius=23,
            command=self._reset
        )
        self.reset_btn.pack(side="left", padx=10)

        self.start_btn = ctk.CTkButton(
            btn_row, text="开始", width=148, height=46,
            font=ctk.CTkFont(size=17, weight="bold"),
            fg_color=MODES["pomodoro"]["color"],
            hover_color=MODES["pomodoro"]["hover"],
            text_color="white", corner_radius=23,
            command=self._toggle
        )
        self.start_btn.pack(side="left", padx=10)

        self.skip_btn = ctk.CTkButton(
            btn_row, text="⏭", width=46, height=46,
            font=ctk.CTkFont(size=16),
            fg_color=PANEL, hover_color=DIVIDER,
            text_color=TEXT, corner_radius=23,
            command=self._skip
        )
        self.skip_btn.pack(side="left", padx=10)

        # ── Stats bar ─────────────────────────────────────────────────────────
        stats = ctk.CTkFrame(self, fg_color=PANEL_LT, corner_radius=14)
        stats.pack(padx=24, pady=10, fill="x")

        inner = ctk.CTkFrame(stats, fg_color="transparent")
        inner.pack(pady=14, padx=20, fill="x")

        ctk.CTkLabel(inner, text="今日专注",
                     font=ctk.CTkFont(size=12),
                     text_color=TEXT_MUTED).pack(side="left")

        self.session_label = ctk.CTkLabel(
            inner, text="0 个番茄",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=TEXT
        )
        self.session_label.pack(side="right")

    # ── Mode logic ─────────────────────────────────────────────────────────────

    def _apply_mode(self, mode):
        self.mode = mode
        info = MODES[mode]
        color, hover = info["color"], info["hover"]
        minutes = self.settings[mode]
        self.remaining_seconds = minutes * 60
        self.total_seconds = minutes * 60
        self.running = False
        if self._after_id:
            self.after_cancel(self._after_id)
            self._after_id = None

        self.start_btn.configure(text="开始", fg_color=color, hover_color=hover)
        self.canvas.set_texts(
            f"{minutes:02d}:00",
            hint_text=info["label"] + "时间",
            hint_color=color
        )
        self.canvas.set_progress(1.0, color)
        self._refresh_display()

        for m, btn in self.mode_btns.items():
            if m == mode:
                btn.configure(fg_color=BG, text_color=MODES[m]["color"],
                              hover_color=BG,
                              font=ctk.CTkFont(size=13, weight="bold"))
            else:
                btn.configure(fg_color="transparent", text_color=TEXT_MUTED,
                              hover_color=DIVIDER,
                              font=ctk.CTkFont(size=13))

    def _switch_mode(self, mode):
        if self._after_id:
            self.after_cancel(self._after_id)
            self._after_id = None
        self._apply_mode(mode)

    def _toggle(self):
        if self.running:
            self.running = False
            if self._after_id:
                self.after_cancel(self._after_id)
                self._after_id = None
            self.start_btn.configure(text="继续")
        else:
            self.running = True
            self.start_btn.configure(text="暂停")
            self._tick()

    def _tick(self):
        if not self.running:
            return
        if self.remaining_seconds > 0:
            self.remaining_seconds -= 1
            self._refresh_display()
            self._after_id = self.after(1000, self._tick)
        else:
            self._on_complete()

    def _on_complete(self):
        self.running = False
        self._after_id = None
        play_beep(3)

        if self.mode == "pomodoro":
            self.completed_pomodoros += 1
            self._update_dots()
            self.session_label.configure(text=f"{self.completed_pomodoros} 个番茄")
            if self.completed_pomodoros % self.settings["long_break_interval"] == 0:
                next_mode = "long_break"
            else:
                next_mode = "short_break"
            self._apply_mode(next_mode)
            if self.settings["auto_start_breaks"]:
                self._toggle()
        else:
            self._apply_mode("pomodoro")
            if self.settings["auto_start_pomodoros"]:
                self._toggle()

    def _reset(self):
        if self._after_id:
            self.after_cancel(self._after_id)
            self._after_id = None
        self._apply_mode(self.mode)

    def _skip(self):
        if self._after_id:
            self.after_cancel(self._after_id)
            self._after_id = None
        self.remaining_seconds = 0
        self._on_complete()

    def _refresh_display(self):
        mins, secs = divmod(self.remaining_seconds, 60)
        progress = self.remaining_seconds / self.total_seconds if self.total_seconds else 1.0
        self.canvas.set_texts(f"{mins:02d}:{secs:02d}")
        self.canvas.set_progress(progress, MODES[self.mode]["color"])

    def _update_dots(self):
        interval = self.settings.get("long_break_interval", 4)
        pos_in_cycle = self.completed_pomodoros % interval
        color = MODES["pomodoro"]["color"]
        dots = ""
        for i in range(interval):
            dots += "●" if i < pos_in_cycle else "○"
        self.dot_label.configure(text=dots, text_color=color)

    def _open_settings(self):
        def on_save(new_settings):
            self.settings = new_settings
            save_settings(new_settings)
            self._apply_mode(self.mode)
            self._update_dots()
        SettingsDialog(self, self.settings, on_save)


if __name__ == "__main__":
    app = PomodoroApp()
    app.mainloop()
