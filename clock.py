"""
Minuette — Premium Pastel Floating Desktop Clock
=================================================
Python 3.8+ | tkinter, json, os, time, sys, re, subprocess
Optional: Pillow (PIL) for better image quality — graceful fallback if missing.

PyInstaller build command:
    pyinstaller --onefile --noconsole --add-data "themes;themes" --icon=icon.ico --name="Minuette" clock.py
"""

import tkinter as tk
from tkinter import ttk, colorchooser, messagebox, filedialog
import json, os, time, sys, re, subprocess

# Optional PIL — better image quality; graceful fallback to tk.PhotoImage if absent
try:
    from PIL import Image, ImageTk
    PIL_OK = True
except ImportError:
    PIL_OK = False

# ═══════════════════════════════════════════════════════════════════
#  PATHS  — works both in dev (.py) and inside a PyInstaller .exe
# ═══════════════════════════════════════════════════════════════════
def resource_path(relative):
    """
    Resolve asset paths correctly in both dev and PyInstaller .exe modes.
    PyInstaller extracts bundled data to sys._MEIPASS at runtime.
    """
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), relative)

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
THEMES_DIR  = resource_path("themes")
CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".minuette_config.json")

# ═══════════════════════════════════════════════════════════════════
#  DESIGN PALETTE
# ═══════════════════════════════════════════════════════════════════
P = {
    "bg":        "#FFF8F0",
    "bg2":       "#F0E6D8",
    "border":    "#D4C4B0",
    "fg":        "#3D2B1F",
    "fg2":       "#7A5C48",
    "btn":       "#C0956A",
    "btn_h":     "#A07850",
    "btn_light": "#EDD9C0",
    "red":       "#C0504D",
    "red_h":     "#A03030",
    "pill":      "#FCE4EC",
    "pill_h":    "#FFD1DC",
    "pill_txt":  "#6D4C57",
    "pill_bdr":  "#F3B6C1",
    "white":     "#FFFFFF",
}

# ═══════════════════════════════════════════════════════════════════
#  FONT SYSTEM
# ═══════════════════════════════════════════════════════════════════
PREFERRED_FONTS = [
    # Cute & Bubbly Rounded
    "Nunito", "Quicksand", "Comfortaa", "Varela Round",
    "Fredoka One", "Poppins", "Baloo 2",
    # Cursive & Artistic
    "Brush Script MT", "Segoe Print", "Calibri Light",
    "Corbel", "Consolas", "Courier New",
    # Fun & Playful
    "Comic Sans MS", "Papyrus",
    # Modern & Clean
    "Trebuchet MS", "Segoe UI", "Arial Rounded MT Bold",
    # Fallback
    "Arial",
]

def _available_fonts():
    import tkinter.font as tkf
    try:
        return set(tkf.families())
    except Exception:
        return set()

def pick_font(preferred=None):
    avail = _available_fonts()
    if preferred and preferred in avail:
        return preferred
    for f in PREFERRED_FONTS:
        if f in avail:
            return f
    return "Arial"

def uf(size=11, bold=False):
    avail = _available_fonts()
    ui_fonts = ["Segoe UI", "Trebuchet MS", "Calibri", "Arial", "Consolas"]
    fam = next((f for f in ui_fonts if f in avail), "Arial")
    return (fam, size, "bold" if bold else "normal")

# ═══════════════════════════════════════════════════════════════════
#  DEFAULT CONFIGURATION
# ═══════════════════════════════════════════════════════════════════
DEFAULTS = {
    "x": 200, "y": 150,
    "bg_color":     "#F5ECD7",
    "theme_image":  None,
    "font_family":  "Nunito",
    "font_size":    40,
    "text_color":   "#FFFFFF",
    "opacity":      1.0,
    "show_seconds": True,
    "show_date":    True,
    "use_24h":      False,
    "pro_unlocked": False,
}

THEME_CONFIGS = {
    "theme2": {"text_color": "#8B6F47"},
}

# ═══════════════════════════════════════════════════════════════════
#  PANEL WIDGET HELPERS
# ═══════════════════════════════════════════════════════════════════
def W_label(parent, text, size=11, bold=False, color=None):
    return tk.Label(parent, text=text, bg=P["bg"],
                    fg=color or P["fg"], font=uf(size, bold))

def W_btn(parent, text, cmd, danger=False, muted=False, small=False, width=None):
    bg  = P["red"]   if danger else (P["bg2"] if muted else P["btn"])
    hbg = P["red_h"] if danger else P["btn_h"]
    fg  = P["fg"]    if muted  else P["white"]
    kw  = {"width": width} if width else {}
    b = tk.Button(parent, text=text, command=cmd,
                  bg=bg, fg=fg, relief=tk.FLAT, bd=0, cursor="hand2",
                  font=uf(9 if small else 11, bold=True),
                  padx=14, pady=7,
                  activebackground=hbg, activeforeground=P["white"], **kw)
    b.bind("<Enter>", lambda e: b.config(bg=hbg))
    b.bind("<Leave>", lambda e: b.config(bg=bg))
    return b

def W_sep(parent):
    return tk.Frame(parent, bg=P["border"], height=1)

def W_title(parent, text, size=16):
    tk.Label(parent, text=text, bg=P["bg"], fg=P["fg"],
             font=uf(size, bold=True)).pack(pady=(18, 6))

def W_row(parent, pady=5):
    f = tk.Frame(parent, bg=P["bg"])
    f.pack(fill=tk.X, padx=24, pady=pady)
    return f

def W_panel(master, title_text):
    win = tk.Toplevel(master)
    win.configure(bg=P["bg"])
    win.resizable(False, False)
    win.attributes("-topmost", True)
    W_title(win, title_text)
    W_sep(win).pack(fill=tk.X, padx=20, pady=(0, 8))
    return win


# ═══════════════════════════════════════════════════════════════════
#  MAIN APPLICATION
# ═══════════════════════════════════════════════════════════════════
class FloatingClock:

    def __init__(self):
        # Hidden master Tk — never shown, never appears on taskbar.
        self._master = tk.Tk()
        self._master.withdraw()
        self._master.overrideredirect(True)
        self._master.attributes("-alpha", 0)
        self._master.geometry("1x1+0+0")

        # The real visible widget window
        self.root = tk.Toplevel(self._master)
        self.root.withdraw()

        self._load_config()

        self.FF = pick_font(self.cfg.get("font_family", "Nunito"))
        self.FS = int(self.cfg.get("font_size", 40))
        self.cfg["font_family"] = self.FF
        self.cfg["font_size"]   = self.FS

        self.mode      = "clock"
        self.minimized = False
        self._full_w   = 0
        self._full_h   = 0

        self.pomo_on    = False
        self.pomo_sec   = 0
        self.pomo_label = ""
        self._p_job     = None

        self.sw_on      = False
        self.sw_elapsed = 0.0
        self.sw_t0      = 0.0
        self._s_job     = None

        self._setup_window()
        self.root.resizable(False, False)
        self.root.maxsize(360, 560)
        self._build_canvas()
        self._setup_drag()
        self._create_launcher_silently()

        self.root.deiconify()
        self.root.after(60, self._layout)
        self._clock_loop()
        self._master.mainloop()

    # ── Config ──────────────────────────────────────────────────────
    def _load_config(self):
        self.cfg = dict(DEFAULTS)
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE) as f:
                    self.cfg.update(json.load(f))
            except Exception:
                pass

    def _save_config(self):
        try:
            geo = self.root.geometry()
            m = re.search(r'\+(-?\d+)\+(-?\d+)', geo)
            if m:
                self.cfg["x"] = int(m.group(1))
                self.cfg["y"] = int(m.group(2))
            self.cfg["font_family"] = self.FF
            self.cfg["font_size"]   = self.FS
            with open(CONFIG_FILE, "w") as f:
                json.dump(self.cfg, f, indent=2)
        except Exception:
            pass

    # ── Window setup ────────────────────────────────────────────────
    def _setup_window(self):
        r = self.root
        r.overrideredirect(True)
        try:
            r.attributes("-toolwindow", True)  # Windows: suppress taskbar button
        except Exception:
            pass
        r.attributes("-topmost", True)
        r.geometry(f"+{self.cfg['x']}+{self.cfg['y']}")
        r.configure(bg=self.cfg.get("bg_color", "#F5ECD7"))
        self._apply_alpha()
        self._set_icon()

    def _apply_alpha(self):
        if self.cfg.get("theme_image"):
            self.root.attributes("-alpha", 1.0)
        else:
            self.root.attributes("-alpha",
                                 min(1.0, max(0.2, self.cfg.get("opacity", 1.0))))

    def _set_icon(self):
        for name in ("icon.ico", "icon.png", "icon.PNG"):
            p = resource_path(name)
            if not os.path.exists(p):
                p = os.path.join(BASE_DIR, name)
            if os.path.exists(p):
                try:
                    if name.lower().endswith(".ico"):
                        self.root.iconbitmap(p)
                    else:
                        img = tk.PhotoImage(file=p)
                        self.root.iconphoto(True, img)
                        self._icon_keep = img
                    return
                except Exception:
                    pass

    # ── Pill button helpers ─────────────────────────────────────────
    def _rounded_poly_pts(self, x1, y1, x2, y2, r=20):
        r = max(0, min(r, (x2 - x1) // 2, (y2 - y1) // 2))
        return [
            x1+r, y1,    x2-r, y1,
            x2,   y1,    x2,   y1+r,
            x2,   y2-r,  x2,   y2,
            x2-r, y2,    x1+r, y2,
            x1,   y2,    x1,   y2-r,
            x1,   y1+r,  x1,   y1,
        ]

    def _create_pill(self, label, action):
        c   = self.cv
        pts = self._rounded_poly_pts(0, 0, 1, 1, 0)
        bg_id  = c.create_polygon(*pts, smooth=True,
                                   fill=P["pill"], outline=P["pill_bdr"],
                                   width=1, state="hidden")
        txt_id = c.create_text(0, 0, text=label, anchor="center",
                                font=uf(10, bold=True), fill=P["pill_txt"],
                                state="hidden")

        def on_enter(e, b=bg_id):
            c.itemconfig(b, fill=P["pill_h"]); c.config(cursor="hand2")

        def on_leave(e, b=bg_id):
            c.itemconfig(b, fill=P["pill"]); c.config(cursor="")

        for item in (bg_id, txt_id):
            c.tag_bind(item, "<Button-1>", lambda e, a=action: a())
            c.tag_bind(item, "<Enter>", on_enter)
            c.tag_bind(item, "<Leave>", on_leave)
        return bg_id, txt_id

    def _pill_reposition(self, bg_id, txt_id, cx, cy, hw, hh, r=20):
        x1, y1 = cx - hw, cy - hh
        x2, y2 = cx + hw, cy + hh
        self.cv.coords(bg_id, *self._rounded_poly_pts(x1, y1, x2, y2, r))
        self.cv.coords(txt_id, cx, cy)

    def _pill_set_visible(self, bg_id, txt_id, visible):
        s = "normal" if visible else "hidden"
        self.cv.itemconfig(bg_id, state=s)
        self.cv.itemconfig(txt_id, state=s)

    # ── Canvas ──────────────────────────────────────────────────────
    def _build_canvas(self):
        c = tk.Canvas(self.root, highlightthickness=0, bd=0,
                      bg=self.cfg.get("bg_color"))
        c.pack(fill=tk.BOTH, expand=True)
        self.cv = c

        self._bg_item = None
        self._bg_ref  = None

        ff = self.FF
        fs = self.FS
        sm = max(12, int(fs * 0.36))
        fg = self.cfg["text_color"]

        self._t_time = c.create_text(0, 0, text="", anchor="center",
                                     font=(ff, fs, "bold"), fill=fg)
        self._t_date = c.create_text(0, 0, text="", anchor="center",
                                     font=(ff, sm, "bold"), fill=fg)
        self._t_tmr  = c.create_text(0, 0, text="", anchor="center",
                                     font=(ff, fs, "bold"), fill=fg, state="hidden")
        self._t_tml  = c.create_text(0, 0, text="", anchor="center",
                                     font=(ff, sm, "bold"), fill=fg, state="hidden")

        self._pill_p, self._lab_p = self._create_pill("⏸Pause", self._toggle_pause)
        self._pill_s, self._lab_s = self._create_pill("⏹️  Stop",  self._stop_timers)

        self._mini_bg = c.create_rectangle(0, 0, 1, 1,
                                            fill="#F6D1D8", outline="#F2B8C6",
                                            width=2, state="hidden")

        self._btn_min   = self._chrome_btn("—", self._do_minimize)
        self._btn_close = self._chrome_btn("✕", self._on_close)
        self._btn_menu  = self._chrome_btn("⚙", self._open_menu)

        self._ctx = self._build_ctx()
        c.bind("<Button-3>",  lambda e: self._ctx.post(e.x_root, e.y_root))
        c.bind("<Configure>", lambda e: self._layout())

        self.root.after(100, self._load_bg)

    def _chrome_btn(self, symbol, action):
        item = self.cv.create_text(0, 0, text=symbol, anchor="ne",
                                   font=("Arial", 11, "bold"), fill="#AAAAAA")
        self.cv.tag_bind(item, "<Button-1>", lambda e: action())
        self.cv.tag_bind(item, "<Enter>",
                         lambda e, i=item: self.cv.itemconfig(i, fill=P["fg"]))
        self.cv.tag_bind(item, "<Leave>",
                         lambda e, i=item: self.cv.itemconfig(i, fill="#AAAAAA"))
        return item

    # ── Background loading (PIL + tk.PhotoImage fallback) ───────────
    def _load_bg(self):
        c        = self.cv
        img_path = self.cfg.get("theme_image")

        # 🔥 FIX: resolve path properly for exe
        if img_path and not os.path.exists(img_path):
            img_path = os.path.join(THEMES_DIR, os.path.basename(img_path))
        if not img_path or not os.path.exists(img_path):
            img_path = None
        print("Loading theme:", img_path)
        loaded   = False

        if img_path and os.path.exists(img_path):
            try:
                if PIL_OK:
                    pil_img = Image.open(img_path).convert("RGB")
                    pil_img.thumbnail((420, 640), Image.LANCZOS)
                    img = ImageTk.PhotoImage(pil_img)
                else:
                    img = tk.PhotoImage(file=img_path)
                    iw, ih = img.width(), img.height()
                    scale  = min(420 / iw, 640 / ih, 1.0)
                    factor = max(1, int(round(1 / scale))) if scale < 1.0 else 1
                    if factor > 1:
                        img = img.subsample(factor, factor)

                self._bg_ref = img
                w, h = 360, 560
                nw, nh = img.width(), img.height()
                c.config(width=nw, height=nh, bg=self.cfg.get("bg_color"))
                if self._bg_item is None:
                    self._bg_item = c.create_image(0, 0, image=img, anchor="nw")
                else:
                    c.itemconfig(self._bg_item, image=img)
                c.tag_lower(self._bg_item)
                self.root.attributes("-alpha", 1.0)
                loaded = True
            except Exception as ex:
                print(f"[bg] {ex}")

        if not loaded:
            self._bg_ref = None
            if self._bg_item:
                c.delete(self._bg_item)
                self._bg_item = None
            c.config(bg=self.cfg.get("bg_color"), width=360, height=560)
            self.root.geometry("360x560")
            self._apply_alpha()

        self._raise_all()
        self.root.after(40, self._layout)

    def _raise_all(self):
        for item in (
            self._pill_p, self._pill_s,
            self._t_time, self._t_date,
            self._t_tmr,  self._t_tml,
            self._lab_p,  self._lab_s,
            self._btn_min, self._btn_close, self._btn_menu
        ):
            try:
                self.cv.tag_raise(item)
            except Exception:
                pass

    # ── Layout ──────────────────────────────────────────────────────
    def _layout(self):
        c = self.cv
        w = c.winfo_width()
        h = c.winfo_height()
        if w < 10 or h < 10:
            return

        cx = w // 2
        ff = self.FF
        fs = self.FS

        if self.minimized:
            fs_u = min(fs, max(14, int(h * 0.42)))
            sm_u = max(10, int(fs_u * 0.38))

            if self._mini_bg:
                self.cv.itemconfig(self._mini_bg, state="hidden")
            if self._bg_item:
                self.cv.itemconfig(self._bg_item, state="normal")

            c.coords(self._btn_close, w - 8,  10)
            c.coords(self._btn_min,   w - 30, 10)
            c.coords(self._btn_menu,  w - 5,  h - 22)

            show_pills = self.mode in ("pomodoro", "stopwatch")
            self._pill_set_visible(self._pill_p, self._lab_p, show_pills)
            self._pill_set_visible(self._pill_s, self._lab_s, show_pills)

            if show_pills:
                pill_h = 16
                pill_w = min(55, max(42, int(w * 0.14)))
                gap    = 10
                btn_y  = int(h * 0.47) + fs_u // 2 + pill_h + 8
                btn_y  = min(btn_y, h - pill_h - 6)
                bx_l   = cx - pill_w - gap
                bx_r   = cx + pill_w + gap
                self._pill_reposition(self._pill_p, self._lab_p, bx_l, btn_y, pill_w, pill_h)
                self._pill_reposition(self._pill_s, self._lab_s, bx_r, btn_y, pill_w, pill_h)

            ty = int(h * 0.38)
            dy = h + 200

        else:
            fs_u = min(fs, max(14, int(w / 8)))
            sm_u = max(11, int(fs_u * 0.36))

            if self._mini_bg:
                self.cv.itemconfig(self._mini_bg, state="hidden")
            if self._bg_item:
                self.cv.itemconfig(self._bg_item, state="normal")
                c.coords(self._bg_item, 0, 0)

            ty    = int(h * 0.10)
            dy    = ty + fs_u + 10
            btn_y = dy + sm_u + 28
            pill_h = 18
            pill_w = min(65, max(48, int(w * 0.15)))
            gap    = 10
            bx_l   = cx - pill_w - gap
            bx_r   = cx + pill_w + gap
            self._pill_reposition(self._pill_p, self._lab_p, bx_l, btn_y, pill_w, pill_h)
            self._pill_reposition(self._pill_s, self._lab_s, bx_r, btn_y, pill_w, pill_h)

            c.coords(self._btn_close, w - 8,  10)
            c.coords(self._btn_min,   w - 32, 10)
            c.coords(self._btn_menu,  w - 8,  h - 26)

        for item in (self._t_time, self._t_tmr):
            c.itemconfig(item, font=(ff, fs_u, "bold"))
        for item in (self._t_date, self._t_tml):
            c.itemconfig(item, font=(ff, sm_u, "bold"))

        c.coords(self._t_time, cx, ty)
        c.coords(self._t_date, cx, dy)
        c.coords(self._t_tmr,  cx, ty)
        c.coords(self._t_tml,  cx, dy)
        self._raise_all()

    # ── Drag ────────────────────────────────────────────────────────
    def _setup_drag(self):
        self._dx = self._dy = 0
        self.cv.bind("<ButtonPress-1>",   self._drag_start)
        self.cv.bind("<B1-Motion>",       self._drag_move)
        self.cv.bind("<ButtonRelease-1>", self._drag_end)

    def _drag_start(self, e):
        self._dx = e.x_root - self.root.winfo_x()
        self._dy = e.y_root - self.root.winfo_y()

    def _drag_move(self, e):
        self.root.geometry(f"+{e.x_root - self._dx}+{e.y_root - self._dy}")

    def _drag_end(self, e):
        self._save_config()

    # ── Clock ───────────────────────────────────────────────────────
    def _clock_loop(self):
        if self.mode == "clock":
            self._draw_clock()
        self.root.after(1000, self._clock_loop)

    def _draw_clock(self):
        now   = time.localtime()
        use24 = self.cfg.get("use_24h", False)
        secs  = self.cfg.get("show_seconds", True)
        if use24:
            t = time.strftime("%H:%M:%S" if secs else "%H:%M", now)
        else:
            h  = now.tm_hour % 12 or 12
            ap = "am" if now.tm_hour < 12 else "pm"
            t  = (f"{h}:{now.tm_min:02d}:{now.tm_sec:02d} {ap}"
                  if secs else f"{h}:{now.tm_min:02d} {ap}")
        d = time.strftime("%A, %d %B %Y", now) if self.cfg.get("show_date") else ""
        self._show_clock_text(t, d)

    def _show_clock_text(self, t, d):
        for item, txt in ((self._t_time, t), (self._t_date, d)):
            self.cv.itemconfig(item, text=txt, state="normal")
        self._hide_timer()

    def _hide_clock(self):
        for i in (self._t_time, self._t_date):
            self.cv.itemconfig(i, state="hidden")

    def _show_timer_text(self, main, sub=""):
        self._hide_clock()
        for item, txt in ((self._t_tmr, main), (self._t_tml, sub)):
            self.cv.itemconfig(item, text=txt, state="normal")
        if not self.minimized:
            self._pill_set_visible(self._pill_p, self._lab_p, True)
            self._pill_set_visible(self._pill_s, self._lab_s, True)
        self._raise_all()

    def _hide_timer(self):
        for i in (self._t_tmr, self._t_tml):
            self.cv.itemconfig(i, state="hidden")
        self._pill_set_visible(self._pill_p, self._lab_p, False)
        self._pill_set_visible(self._pill_s, self._lab_s, False)

    # ── Refresh ─────────────────────────────────────────────────────
    def _refresh(self):
        self.cfg["font_family"] = self.FF
        self.cfg["font_size"]   = self.FS
        fg = self.cfg["text_color"]
        ff = self.FF
        fs = self.FS
        sm = max(12, int(fs * 0.36))

        for item in (self._t_time, self._t_tmr):
            self.cv.itemconfig(item, font=(ff, fs, "bold"))
        for item in (self._t_date, self._t_tml):
            self.cv.itemconfig(item, font=(ff, sm, "bold"))
        for item in (self._t_time, self._t_date, self._t_tmr, self._t_tml):
            self.cv.itemconfig(item, fill=fg)

        self._apply_alpha()
        self._load_bg()

    # ── Minimize ─────────────────────────────────────────────────────
    def _do_minimize(self):
        self.minimized = not self.minimized
        if self.minimized:
            self._full_w = self.root.winfo_width()
            self._full_h = self.root.winfo_height()
            new_h = int(self._full_h * 0.30)
            self.cv.config(height=new_h)
            self.root.geometry(f"{self._full_w}x{new_h}")
        else:
            if self._full_w > 50 and self._full_h > 50:
                self.cv.config(height=self._full_h)
                self.root.geometry(f"{self._full_w}x{self._full_h}")
        self._layout()

    # ── Pomodoro ─────────────────────────────────────────────────────
    def _open_pomo(self):
        if hasattr(self, "_wpomo") and self._wpomo.winfo_exists():
            self._wpomo.lift(); return

        win = W_panel(self.root, "🍅  Pomodoro Timer")
        win.title("Pomodoro")
        self._wpomo = win

        cf = W_row(win, pady=4)
        W_label(cf, "Custom (15–60 min):", bold=True).pack(side=tk.LEFT, padx=6)
        cv_var = tk.IntVar(value=25)
        tk.Spinbox(cf, from_=15, to=60, textvariable=cv_var, width=4,
                   bg=P["bg2"], fg=P["fg"], buttonbackground=P["btn"],
                   font=uf(11), relief=tk.FLAT, bd=1).pack(side=tk.LEFT)

        W_sep(win).pack(fill=tk.X, padx=20, pady=6)

        def start(secs, label):
            self._stop_timers()
            self.mode       = "pomodoro"
            self.pomo_sec   = secs
            self.pomo_label = label
            self.pomo_on    = True
            self.cv.itemconfig(self._lab_p, text="⏸  Pause")
            self._tick_pomo()
            win.destroy()

        r1 = W_row(win, pady=4)
        W_btn(r1, "▶  Work (25 min)", lambda: start(25*60, "🍅 Work")
              ).pack(side=tk.LEFT, padx=6)
        W_btn(r1, "☕  Break (5 min)", lambda: start(5*60, "☕ Break")
              ).pack(side=tk.LEFT, padx=6)

        r2 = W_row(win, pady=4)
        W_btn(r2, "⏱  Custom", lambda: start(cv_var.get()*60, "⏱ Custom")
              ).pack(side=tk.LEFT, padx=6)
        W_btn(r2, "⏹  Stop", self._stop_timers, danger=True
              ).pack(side=tk.LEFT, padx=6)

        W_sep(win).pack(fill=tk.X, padx=20, pady=6)
        tk.Button(win, text="← Back to Clock",
                  command=lambda: [self._stop_timers(), win.destroy()],
                  bg=P["bg"], fg=P["fg2"], relief=tk.FLAT,
                  cursor="hand2", font=uf(9)).pack(pady=(0, 12))

    def _tick_pomo(self):
        if not self.pomo_on: return
        if self.pomo_sec <= 0:
            self.root.bell()
            self.pomo_on = False
            self.mode    = "clock"
            self._show_timer_text("⏰  Done!", f"{self.pomo_label} complete")
            self.root.after(3000, self._stop_timers)
            return
        m, s = self.pomo_sec // 60, self.pomo_sec % 60
        self._show_timer_text(f"{m:02d}:{s:02d}", self.pomo_label)
        self.pomo_sec -= 1
        self._p_job = self.root.after(1000, self._tick_pomo)

    # ── Stopwatch ────────────────────────────────────────────────────
    def _open_sw(self):
        if hasattr(self, "_wsw") and self._wsw.winfo_exists():
            self._wsw.lift(); return

        win = W_panel(self.root, "⏱  Stopwatch")
        win.title("Stopwatch")
        self._wsw = win

        def go():
            self._stop_timers()
            self.mode       = "stopwatch"
            self.sw_on      = True
            self.sw_t0      = time.time() - self.sw_elapsed
            self.cv.itemconfig(self._lab_p, text="⏸  Pause")
            self._tick_sw()
            win.destroy()

        r = W_row(win, pady=8)
        W_btn(r, "▶  Start", go).pack(side=tk.LEFT, padx=6)
        W_btn(r, "⏹  Stop", self._stop_timers, danger=True
              ).pack(side=tk.LEFT, padx=6)

        W_sep(win).pack(fill=tk.X, padx=20, pady=8)
        tk.Button(win, text="← Back to Clock",
                  command=lambda: [self._stop_timers(), win.destroy()],
                  bg=P["bg"], fg=P["fg2"], relief=tk.FLAT,
                  cursor="hand2", font=uf(9)).pack(pady=(0, 12))

    def _tick_sw(self):
        if not self.sw_on: return
        self.sw_elapsed = time.time() - self.sw_t0
        h = int(self.sw_elapsed // 3600)
        m = int((self.sw_elapsed % 3600) // 60)
        s = int(self.sw_elapsed % 60)
        self._show_timer_text(f"{h:02d}:{m:02d}:{s:02d}", "⏱  Stopwatch")
        self._s_job = self.root.after(100, self._tick_sw)

    # ── Timer controls ───────────────────────────────────────────────
    def _toggle_pause(self):
        if self.mode == "pomodoro":
            if self.pomo_on:
                self.pomo_on = False
                if self._p_job:
                    self.root.after_cancel(self._p_job); self._p_job = None
                self.cv.itemconfig(self._lab_p, text="▶  Resume")
            else:
                self.pomo_on = True
                self.cv.itemconfig(self._lab_p, text="⏸  Pause")
                self._tick_pomo()
        elif self.mode == "stopwatch":
            if self.sw_on:
                self.sw_on = False
                if self._s_job:
                    self.root.after_cancel(self._s_job); self._s_job = None
                self.cv.itemconfig(self._lab_p, text="▶  Resume")
            else:
                self.sw_on = True
                self.sw_t0 = time.time() - self.sw_elapsed
                self.cv.itemconfig(self._lab_p, text="⏸  Pause")
                self._tick_sw()

    def _stop_timers(self):
        self.pomo_on = False
        self.sw_on   = False
        for job in (self._p_job, self._s_job):
            if job:
                try: self.root.after_cancel(job)
                except Exception: pass
        self._p_job = self._s_job = None
        self.mode   = "clock"
        self._hide_timer()
        self.cv.itemconfig(self._lab_p, text="⏸  Pause")

    # ── Settings panel ───────────────────────────────────────────────
    def _open_settings(self):
        if hasattr(self, "_wset") and self._wset.winfo_exists():
            self._wset.lift(); return

        win = W_panel(self.root, "⚙  Settings")
        win.title("Minuette · Settings")
        self._wset = win

        r = W_row(win)
        W_label(r, "Font Size", bold=True).pack(side=tk.LEFT)
        sv = tk.IntVar(value=self.FS)
        sc = tk.Scale(r, from_=14, to=72, orient=tk.HORIZONTAL, variable=sv,
                      bg=P["bg"], fg=P["fg"], troughcolor=P["btn_light"],
                      highlightthickness=0, activebackground=P["btn"], length=230)
        sc.set(self.FS)
        sc.pack(side=tk.RIGHT)

        r = W_row(win)
        has_img = bool(self.cfg.get("theme_image"))
        W_label(r, "Opacity" + (" (N/A — image theme)" if has_img else ""),
                bold=True).pack(side=tk.LEFT)
        ov = tk.DoubleVar(value=self.cfg.get("opacity", 1.0))
        tk.Scale(r, from_=0.2, to=1.0, resolution=0.05, orient=tk.HORIZONTAL,
                 variable=ov, bg=P["bg"], fg=P["fg"], troughcolor=P["btn_light"],
                 highlightthickness=0, activebackground=P["btn"], length=230,
                 state=tk.DISABLED if has_img else tk.NORMAL
                 ).pack(side=tk.RIGHT)

        r = W_row(win)
        W_label(r, "Font", bold=True).pack(side=tk.LEFT)
        installed = [f for f in PREFERRED_FONTS if f in _available_fonts()]
        if not installed:
            installed = ["Arial"]
        if self.FF not in installed:
            installed.insert(0, self.FF)
        fv = tk.StringVar(value=self.FF)
        ttk.Combobox(r, textvariable=fv, values=installed,
                     state="readonly", width=26).pack(side=tk.RIGHT)

        r = W_row(win)
        W_label(r, "Text Color", bold=True).pack(side=tk.LEFT)
        chosen = {"c": self.cfg.get("text_color", P["fg"])}
        swatch = tk.Label(r, bg=chosen["c"], width=5, height=1,
                          relief=tk.SOLID, bd=1)
        swatch.pack(side=tk.RIGHT, padx=(0, 4))

        def pick_color():
            res = colorchooser.askcolor(color=chosen["c"], parent=win,
                                        title="Pick text color")
            if res and res[1]:
                chosen["c"] = res[1]
                swatch.config(bg=res[1])

        W_btn(r, "Pick…", pick_color, small=True).pack(side=tk.RIGHT, padx=6)

        W_sep(win).pack(fill=tk.X, padx=20, pady=6)
        r = W_row(win)
        ckw = dict(bg=P["bg"], fg=P["fg"], selectcolor=P["btn_light"],
                   activebackground=P["bg"], font=uf(10, bold=True))
        sec_v = tk.BooleanVar(value=self.cfg.get("show_seconds", True))
        dat_v = tk.BooleanVar(value=self.cfg.get("show_date", True))
        h24_v = tk.BooleanVar(value=self.cfg.get("use_24h", False))
        tk.Checkbutton(r, text="Show Seconds", variable=sec_v, **ckw
                       ).pack(side=tk.LEFT, padx=4)
        tk.Checkbutton(r, text="Show Date",    variable=dat_v, **ckw
                       ).pack(side=tk.LEFT, padx=4)
        tk.Checkbutton(r, text="24h Format",   variable=h24_v, **ckw
                       ).pack(side=tk.LEFT, padx=4)

        W_sep(win).pack(fill=tk.X, padx=20, pady=6)
        W_btn(win, "🖥  Create Desktop Shortcut", self._create_launcher
              ).pack(fill=tk.X, padx=24, pady=(0, 4))

        box = tk.Frame(win, bg=P["bg2"]); box.pack(fill=tk.X, padx=24, pady=(4, 0))
        for line in ("Custom background upload (Pro)",
                     "Premium theme packs (Pro)",
                     "Future upgrades (Pro)"):
            W_label(box, f"  {line}", size=9, color=P["fg2"]
                    ).pack(anchor="w", padx=8, pady=1)
        if not self.cfg.get("pro_unlocked"):
            W_btn(box, "✨  Unlock Pro", self._show_upgrade,
                  small=True).pack(padx=8, pady=6, anchor="w")

        W_sep(win).pack(fill=tk.X, padx=20, pady=8)
        bf = tk.Frame(win, bg=P["bg"]); bf.pack(pady=(0, 18))

        def apply_all():
            self.FF = pick_font(fv.get())
            self.FS = sv.get()
            self.cfg.update({
                "font_family":  self.FF,
                "font_size":    self.FS,
                "opacity":      ov.get(),
                "text_color":   chosen["c"],
                "show_seconds": sec_v.get(),
                "show_date":    dat_v.get(),
                "use_24h":      h24_v.get(),
            })
            self._refresh()
            self._save_config()
            win.destroy()

        W_btn(bf, "Save & Apply", apply_all).pack(side=tk.LEFT, padx=8)
        W_btn(bf, "Cancel", win.destroy, muted=True).pack(side=tk.LEFT, padx=8)

    # ── Themes panel ─────────────────────────────────────────────────
    def _open_themes(self):
        if hasattr(self, "_wthm") and self._wthm.winfo_exists():
            self._wthm.lift(); return

        win = W_panel(self.root, "🎨  Choose Theme")
        win.title("Minuette · Themes")
        win.resizable(True, True)
        win.minsize(520, 300)
        self._wthm = win

        imgs = []
        if os.path.isdir(THEMES_DIR):
            for f in sorted(os.listdir(THEMES_DIR)):
                if f.lower().endswith((".png", ".gif")):
                    imgs.append(os.path.join(THEMES_DIR, f))

        if imgs:
            W_label(win, "Image Themes", bold=True, color=P["fg2"]).pack(pady=(0, 4))
            outer = tk.Frame(win, bg=P["bg"])
            outer.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 8))
            cs  = tk.Canvas(outer, bg=P["bg"], highlightthickness=0)
            vsb = tk.Scrollbar(outer, orient="vertical", command=cs.yview)
            cs.configure(yscrollcommand=vsb.set)
            vsb.pack(side=tk.RIGHT, fill=tk.Y)
            cs.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            gf = tk.Frame(cs, bg=P["bg"])
            cs.create_window((0, 0), window=gf, anchor="nw")
            gf.bind("<Configure>",
                    lambda e: cs.configure(scrollregion=cs.bbox("all")))

            self._thumbs = []
            COLS       = 5
            FREE_LIMIT = 10   ### Only first 10 themes are free; the rest require Pro unlock

            for idx, path in enumerate(imgs):
                col, rn   = idx % COLS, idx // COLS
                is_locked = (idx >= FREE_LIMIT) and not self.cfg.get("pro_unlocked")
                try:
                    raw = tk.PhotoImage(file=path)
                    iw, ih = raw.width(), raw.height()
                    f = max(max(1, iw // 95), max(1, ih // 125))
                    th = raw.subsample(f, f) if f > 1 else raw
                    self._thumbs.append((raw, th))

                    cell = tk.Frame(gf, bg=P["bg"], padx=4, pady=4)
                    cell.grid(row=rn, column=col, padx=5, pady=5)

                    cmd = self._show_upgrade if is_locked else (
                          lambda p=path: self._apply_theme(p, win))
                    btn = tk.Button(cell, image=th, command=cmd,
                                    relief=tk.FLAT, cursor="hand2",
                                    bd=2, bg=P["border"],
                                    activebackground=P["btn"])
                    btn.pack()

                    if is_locked:
                        tk.Label(cell, text="PRO", bg="#000000", fg="white",
                                 font=("Arial", 8, "bold")).place(x=5, y=5)

                    W_label(cell,
                            os.path.splitext(os.path.basename(path))[0],
                            size=8, bold=True).pack()

                except Exception as ex:
                    print(f"[thumb] {ex}")

            cs.configure(width=COLS * 112,
                         height=min(4, len(imgs) // COLS + 1) * 160)
        else:
            W_label(win, f"No images in:\n{THEMES_DIR}",
                    color=P["fg2"]).pack(pady=16)

        W_sep(win).pack(fill=tk.X, padx=20, pady=8)
        W_label(win, "Custom Background", bold=True,
                color=P["fg2"]).pack(pady=(0, 4))

        if self.cfg.get("pro_unlocked"):
            W_btn(win, "📁  Upload Image",
                  lambda: self._upload_bg(win)).pack(padx=24, pady=(0, 14))
        else:
            pb = tk.Frame(win, bg=P["bg2"]); pb.pack(fill=tk.X, padx=24, pady=(0, 4))
            for line in ("Custom background upload",
                         "Premium theme packs",
                         "Future upgrades"):
                W_label(pb, f"  {line}", size=9, color=P["fg2"]
                        ).pack(anchor="w", padx=8, pady=1)
            W_btn(win, "✨  Unlock Pro — Get All Features",
                  self._show_upgrade).pack(pady=(6, 14))

    def _apply_theme(self, path, parent=None):
        self.cfg["text_color"] = DEFAULTS["text_color"]
        theme_name = os.path.splitext(os.path.basename(path))[0]
        if theme_name in THEME_CONFIGS:
            self.cfg.update(THEME_CONFIGS[theme_name])
        self.cfg["theme_image"] = path
        self._load_bg()
        self._refresh()
        self._save_config()
        if parent and parent.winfo_exists():
            parent.destroy()

    def _upload_bg(self, parent=None):
        if not self.cfg.get("pro_unlocked"):
            self._show_upgrade(); return
        path = filedialog.askopenfilename(
            title="Select background image",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.gif *.bmp"),
                       ("All files", "*.*")])
        if path:
            self._apply_theme(path, parent)

    def _show_upgrade(self):
        messagebox.showinfo("✨  Minuette Pro",
                            "Unlock Pro to get:\n\n"
                            "  🎨  Custom background upload\n"
                            "  🖼  Premium theme packs\n"
                            "  🔮  All future upgrades\n\n"
                            "👉  https://samskruthi11.gumroad.com/", 
                            parent=self.root)

    # ── Context / gear menu ──────────────────────────────────────────
    def _build_ctx(self):
        m = tk.Menu(self.root, tearoff=0,
                    bg=P["bg"], fg=P["fg"],
                    activebackground=P["btn"],
                    activeforeground=P["white"],
                    font=uf(10, bold=True),
                    bd=0, relief=tk.FLAT)
        m.add_command(label="  ⚙  Settings",     command=self._open_settings)
        m.add_command(label="  🎨  Themes",        command=self._open_themes)
        m.add_separator()
        m.add_command(label="  🍅  Pomodoro",      command=self._open_pomo)
        m.add_command(label="  ⏱  Stopwatch",     command=self._open_sw)
        m.add_separator()
        m.add_command(label="  🕐  Back to Clock", command=self._stop_timers)
        m.add_separator()
        m.add_command(label="  ✕  Exit",           command=self._on_close)
        return m

    def _open_menu(self):
        m = tk.Menu(self.root, tearoff=0,
                    bg=P["bg"], fg=P["fg"],
                    activebackground=P["btn"],
                    activeforeground=P["white"],
                    font=uf(11, bold=True),
                    bd=0, relief=tk.FLAT)
        m.add_command(label="  ⚙  Settings",     command=self._open_settings)
        m.add_command(label="  🎨  Themes",        command=self._open_themes)
        m.add_separator()
        m.add_command(label="  🍅  Pomodoro",      command=self._open_pomo)
        m.add_command(label="  ⏱  Stopwatch",     command=self._open_sw)
        m.add_separator()
        m.add_command(label="  🕐  Back to Clock", command=self._stop_timers)
        m.add_separator()
        m.add_command(label="  ✕  Exit",           command=self._on_close)
        x = self.root.winfo_rootx() + self.root.winfo_width()
        y = self.root.winfo_rooty() + self.root.winfo_height()
        m.post(x, y)

    # ── Desktop shortcut ─────────────────────────────────────────────
    def _create_launcher_silently(self):
        for folder in (os.path.join(os.path.expanduser("~"), "Desktop"),
                       os.path.join(os.path.expanduser("~"), "Downloads")):
            if os.path.exists(folder):
                lnk = os.path.join(folder, "Minuette.lnk")
                bat = os.path.join(folder, "Minuette.bat")
                if not os.path.exists(lnk) and not os.path.exists(bat):
                    ok    = self._make_lnk(lnk)
                    final = lnk if ok else (self._make_bat(bat) or bat)
                    self.root.after(1500, lambda f=final: messagebox.showinfo(
                        "✔  Shortcut Created",
                        f"Minuette shortcut created:\n{f}",
                        parent=self.root))
                break

    def _create_launcher(self):
        for folder in (os.path.join(os.path.expanduser("~"), "Desktop"),
                       os.path.join(os.path.expanduser("~"), "Downloads")):
            if os.path.exists(folder):
                lnk = os.path.join(folder, "Minuette.lnk")
                bat = os.path.join(folder, "Minuette.bat")
                if os.path.exists(lnk) or os.path.exists(bat):
                    messagebox.showinfo("Shortcut",
                                        "Shortcut already exists.",
                                        parent=self.root); return
                ok    = self._make_lnk(lnk)
                final = lnk if ok else (self._make_bat(bat) or bat)
                messagebox.showinfo("✔  Done",
                                    f"Shortcut created:\n{final}",
                                    parent=self.root); return

    def _make_lnk(self, path):
        try:
            script  = os.path.abspath(__file__)
            ico     = resource_path("icon.ico")
            il      = f'$s.IconLocation="{ico}";' if os.path.exists(ico) else ""
            pythonw = sys.executable.replace("python.exe", "pythonw.exe")
            if not os.path.exists(pythonw):
                pythonw = sys.executable
            ps = (f'$ws=New-Object -ComObject WScript.Shell;'
                  f'$s=$ws.CreateShortcut("{path}");'
                  f'$s.TargetPath="{pythonw}";'
                  f'$s.Arguments=\'"{script}"\';'
                  f'$s.WorkingDirectory="{BASE_DIR}";'
                  f'{il}$s.WindowStyle=7;$s.Save()')
            subprocess.run(
                ["powershell", "-NoProfile", "-WindowStyle", "Hidden",
                 "-Command", ps],
                capture_output=True, timeout=10,
                creationflags=0x08000000)
            return os.path.exists(path)
        except Exception:
            return False

    def _make_bat(self, path):
        try:
            script  = os.path.abspath(__file__)
            pythonw = sys.executable.replace("python.exe", "pythonw.exe")
            if not os.path.exists(pythonw):
                pythonw = sys.executable
            with open(path, "w") as f:
                f.write(f'@echo off\nstart "" /B "{pythonw}" "{script}"\n')
        except Exception as e:
            messagebox.showerror("Error", f"Could not create shortcut:\n{e}")

    # ── Exit ─────────────────────────────────────────────────────────
    def _on_close(self):
        self._save_config()
        try:
            self._stop_timers()
        except Exception:
            pass
        try:
            self._master.quit()
            self._master.destroy()
        except Exception:
            pass
        os._exit(0)


# ═══════════════════════════════════════════════════════════════════
#  PYINSTALLER BUILD GUIDE
# ═══════════════════════════════════════════════════════════════════
# Step 1 — Install tools (once):
#   pip install pyinstaller pillow
#
# Step 2 — Build the .exe:
#   pyinstaller --onefile --noconsole --add-data "themes;themes" --icon=icon.ico --name="Minuette" clock.py
#
#   --onefile     single self-contained .exe file
#   --noconsole   no black terminal window at launch
#   --add-data    bundles the themes/ folder inside the .exe
#   --icon        sets the .exe icon (requires icon.ico)
#   --name        output filename
#
# Step 3 — Find your product:
#   dist/Minuette.exe   ← this single file is everything
#
# Step 4 — Test on a clean machine (no Python installed) before shipping.
# ═══════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    FloatingClock()
