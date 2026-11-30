import sys
import tkinter as tk
from .theme import (
    ACCENT_BLUE,
    AimpIconButton,
    AudioVisualizerWidget,
    BG_HEADER,
    TEXT_MAIN,
    make_button,
)


class MiniPlayerMixin:
    """Миксин мини-плеера в стиле AIMP с перетаскиванием и примагничиванием к 4 углам экрана."""

    def _init_mini_player(self):
        self.mini_win = None
        self.mini_play_btn = None
        self.mini_title_lbl = None
        self.mini_viz = None
        self._mini_corner = "bottom-left"
        self._mini_drag_offset = (0, 0)

    def _get_work_area(self):
        if sys.platform == "win32":
            try:
                import ctypes
                from ctypes import wintypes
                rect = wintypes.RECT()
                ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(rect), 0)
                return rect.left, rect.top, rect.right, rect.bottom
            except Exception:
                pass
        return 0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight() - self.s(48)

    def _get_corner_coords(self, corner, w, h):
        left, top, right, bottom = self._get_work_area()
        pad = self.s(8)
        coords = {
            "top-left":     (left + pad, top + pad),
            "top-right":    (right - w - pad, top + pad),
            "bottom-left":  (left + pad, bottom - h - pad),
            "bottom-right": (right - w - pad, bottom - h - pad),
        }
        return coords.get(corner, coords["bottom-left"])

    def _on_mini_drag_start(self, event):
        if self.mini_win:
            self._mini_drag_offset = (
                event.x_root - self.mini_win.winfo_x(),
                event.y_root - self.mini_win.winfo_y(),
            )

    def _on_mini_drag_motion(self, event):
        if self.mini_win:
            nx = event.x_root - self._mini_drag_offset[0]
            ny = event.y_root - self._mini_drag_offset[1]
            self.mini_win.geometry(f"+{nx}+{ny}")

    def _on_mini_drag_release(self, _event):
        if not self.mini_win:
            return
        w, h = self.mini_win.winfo_width(), self.mini_win.winfo_height()
        cx = self.mini_win.winfo_x() + w / 2
        cy = self.mini_win.winfo_y() + h / 2

        left, top, right, bottom = self._get_work_area()
        mid_x = (left + right) / 2
        mid_y = (top + bottom) / 2

        vert = "top" if cy < mid_y else "bottom"
        horiz = "left" if cx < mid_x else "right"
        self._mini_corner = f"{vert}-{horiz}"

        tx, ty = self._get_corner_coords(self._mini_corner, w, h)
        self.mini_win.geometry(f"+{tx}+{ty}")

    def _on_minimize(self, event):
        if event.widget is self.root and self.root.state() == "iconic":
            self.root.withdraw()
            self._show_mini_player()

    def _show_mini_player(self):
        if self.mini_win and self.mini_win.winfo_exists():
            return

        self.mini_win = tk.Toplevel(self.root)
        self.mini_win.overrideredirect(True)
        self.mini_win.attributes("-topmost", True)
        self.mini_win.configure(bg=BG_HEADER, highlightbackground=ACCENT_BLUE, highlightthickness=1)

        w, h = self.s(380), self.s(42)
        x, y = self._get_corner_coords(self._mini_corner, w, h)
        self.mini_win.geometry(f"{w}x{h}+{x}+{y}")

        player = self.player_panel.player

        btn_prev = AimpIconButton(self.mini_win, "prev", player.prev_track, self.s, size=28, bg=BG_HEADER)
        btn_prev.pack(side=tk.LEFT, padx=(self.s(6), self.s(2)), pady=self.s(7))

        self.mini_play_btn = AimpIconButton(self.mini_win, "play", player.toggle_pause, self.s, size=32, bg=BG_HEADER)
        self.mini_play_btn.set_playing(player.is_playing and not player.is_paused)
        self.mini_play_btn.pack(side=tk.LEFT, padx=self.s(2), pady=self.s(5))

        btn_next = AimpIconButton(self.mini_win, "next", player.next_track, self.s, size=28, bg=BG_HEADER)
        btn_next.pack(side=tk.LEFT, padx=(self.s(2), self.s(6)), pady=self.s(7))

        restore_btn = make_button(self.mini_win, "🗖", self._restore_from_mini, self.s, accent=True)
        restore_btn.configure(padx=self.s(7), pady=self.s(2))
        restore_btn.pack(side=tk.RIGHT, padx=(self.s(4), self.s(6)), pady=self.s(6))

        self.mini_viz = AudioVisualizerWidget(
            self.mini_win, self.s, bars=11, width=56, height=24, bg=BG_HEADER
        )
        self.mini_viz.pack(side=tk.RIGHT, padx=(self.s(4), self.s(4)), pady=self.s(9))

        self.mini_title_lbl = tk.Label(
            self.mini_win, text=self._get_mini_track_title(),
            bg=BG_HEADER, fg=TEXT_MAIN, font=("Segoe UI", 9), anchor="w", cursor="fleur"
        )
        self.mini_title_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=self.s(4))
        self.mini_title_lbl.bind("<Double-1>", lambda _e: self._restore_from_mini())

        for widget in (self.mini_win, self.mini_title_lbl, self.mini_viz):
            widget.bind("<ButtonPress-1>", self._on_mini_drag_start)
            widget.bind("<B1-Motion>", self._on_mini_drag_motion)
            widget.bind("<ButtonRelease-1>", self._on_mini_drag_release)

    def _restore_from_mini(self):
        if self.mini_win and self.mini_win.winfo_exists():
            self.mini_win.destroy()
        self.mini_win = None
        self.mini_play_btn = None
        self.mini_title_lbl = None
        self.mini_viz = None
        self.root.deiconify()
        self.root.state("normal")
        self.root.lift()

    def _get_mini_track_title(self):
        track = self._get_active_track()
        if isinstance(track, dict):
            title = (track.get("title") or "").strip()
            if title:
                return title
        return "MuzHunt"

    def _sync_mini_player(self):
        if not (self.mini_win and self.mini_win.winfo_exists()):
            return
        if self.mini_title_lbl:
            new_title = self._get_mini_track_title()
            if self.mini_title_lbl.cget("text") != new_title:
                self.mini_title_lbl.config(text=new_title)
        if self.mini_play_btn:
            self.mini_viz.update_from_player(self.player_panel.player)
            player = self.player_panel.player
            is_actually_playing = bool(player.is_playing and not player.is_paused)
            if self.mini_play_btn.is_playing != is_actually_playing:
                self.mini_play_btn.set_playing(is_actually_playing)
