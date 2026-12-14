"""Look of the application: one light ground, inset cards, pill buttons, neutral greys.
Colour is kept for status (success, error, best / stall rows) and for the variables of the
relationship chart. Display type: Host Grotesk; body type: Instrument Sans (SIL OFL, files in
assets/fonts, registered for this process only - nothing is installed on the computer)."""
import glob
import os
import sys
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

GROUND = "#fcfcfd"
SURFACE = "#f4f3f4"
SURFACE_2 = "#ebeaeb"          # hover on a surface
TEXT = "#141314"
TEXT_2 = "#454545"
MUTED = "#5c5c5c"
HAIR = "#dddddd"
ACTION = "#111113"
ACTION_HOVER = "#2b2b30"
ACTION_TEXT = "#fcfcfd"
SELECT = "#e4e4e7"
OK = "#1e7a3c"
ERROR = "#b42318"
INFO = "#2563eb"

# colours of the input variables in the relationship chart (each reads on GROUND at 4.5:1 or more)
VAR_COLOURS = ["#1d4ed8", "#b45309", "#15803d", "#7e22ce", "#be123c", "#0f766e", "#a16207", "#4338ca",
               "#c2410c", "#047857"]

ASSETS = os.path.join(os.path.dirname(__file__), "assets")
FONT_DIR = os.path.join(ASSETS, "fonts")

DISPLAY = "Host Grotesk"
BODY = "Instrument Sans"
MONO = "Menlo" if sys.platform == "darwin" else "Consolas" if sys.platform == "win32" else "DejaVu Sans Mono"
F = {}                         # named fonts, filled by apply()
_images = []                   # keep PhotoImages alive


def register_fonts():
    """Make the bundled fonts available to Tk and matplotlib for this process only."""
    files = sorted(glob.glob(os.path.join(FONT_DIR, "*.ttf")))
    try:
        if sys.platform == "darwin":
            import ctypes
            import ctypes.util
            cf = ctypes.cdll.LoadLibrary(ctypes.util.find_library("CoreFoundation"))
            ct = ctypes.cdll.LoadLibrary(ctypes.util.find_library("CoreText"))
            cf.CFURLCreateFromFileSystemRepresentation.restype = ctypes.c_void_p
            cf.CFURLCreateFromFileSystemRepresentation.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long,
                                                                   ctypes.c_bool]
            ct.CTFontManagerRegisterFontsForURL.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p]
            for p in files:
                b = os.path.abspath(p).encode()
                url = cf.CFURLCreateFromFileSystemRepresentation(None, b, len(b), False)
                ct.CTFontManagerRegisterFontsForURL(url, 1, None)        # 1 = this process
        elif sys.platform == "win32":
            import ctypes
            for p in files:
                ctypes.windll.gdi32.AddFontResourceExW(os.path.abspath(p), 0x10, 0)   # FR_PRIVATE
    except Exception:
        pass
    try:
        from matplotlib import font_manager
        for p in files:
            font_manager.fontManager.addfont(p)
    except Exception:
        pass


register_fonts()        # before any tk.Tk(): Tk reads the list of fonts when it starts


def _family(root, wanted, fallbacks):
    fams = set(tkfont.families(root))
    for f in [wanted] + fallbacks:
        if f in fams:
            return f
    return "TkDefaultFont"


def _pill(fill, outline=None, h=32, scale=4):
    """Pill image (9-slice stretched by ttk) drawn large and reduced for smooth edges."""
    from PIL import Image, ImageDraw, ImageTk
    w = h + 2
    big = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    box = (0, 0, w * scale - 1, h * scale - 1)
    d.rounded_rectangle(box, radius=h * scale // 2, fill=fill, outline=outline, width=scale if outline else 0)
    img = ImageTk.PhotoImage(big.resize((w, h), Image.LANCZOS))
    _images.append(img)
    return img


def _scale_matplotlib():
    import matplotlib
    matplotlib.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [BODY, "Helvetica Neue", "Arial", "DejaVu Sans"],
        "font.size": 9.5, "text.color": TEXT, "axes.labelcolor": TEXT_2, "axes.edgecolor": "#c8c8c8",
        "axes.titlesize": 10.5, "axes.titleweight": "normal", "axes.titlecolor": TEXT,
        "xtick.color": TEXT_2, "ytick.color": TEXT_2, "grid.color": "#e7e7e9", "grid.linewidth": 0.7,
        "axes.grid": True, "axes.spines.top": False, "axes.spines.right": False,
        "figure.facecolor": GROUND, "axes.facecolor": GROUND, "savefig.facecolor": "white",
        "legend.frameon": False, "legend.fontsize": 8.5,
    })


def apply(root):
    """Style the whole application. Call once, right after tk.Tk()."""
    global DISPLAY, BODY
    DISPLAY = _family(root, "Host Grotesk", ["Helvetica Neue", "Segoe UI", "Helvetica"])
    BODY = _family(root, "Instrument Sans", ["Helvetica Neue", "Segoe UI", "Helvetica"])
    F.update(
        brand=(DISPLAY, 19), h1=(DISPLAY, 22), h2=(DISPLAY, 15), h3=(DISPLAY, 13),
        body=(BODY, 13), body_b=(BODY, 13, "bold"), small=(BODY, 11), small_b=(BODY, 11, "bold"),
        mono=(MONO, 12), mono_b=(MONO, 12, "bold"),
    )
    try:                                         # keep the light look when macOS is in dark mode
        root.tk.call("::tk::unsupported::MacWindowStyle", "appearance", root, "aqua")
    except tk.TclError:
        pass
    root.configure(background=GROUND)
    # option database: classic Tk widgets only (a global *Font / *Background would override the ttk styles)
    for cls in ("Listbox", "Text", "Menu", "Label", "Button", "Checkbutton", "Radiobutton", "Entry", "Spinbox"):
        root.option_add(f"*{cls}.font", F["body"])
        root.option_add(f"*{cls}.foreground", TEXT)
    for cls in ("Frame", "Label", "Canvas", "Button", "Checkbutton", "Radiobutton", "Toplevel"):
        root.option_add(f"*{cls}.background", GROUND)
    for opt, val in (("*Listbox.background", "#ffffff"), ("*Listbox.selectBackground", SELECT),
                     ("*Listbox.selectForeground", TEXT), ("*Listbox.highlightThickness", 1),
                     ("*Listbox.highlightColor", HAIR), ("*Listbox.highlightBackground", HAIR),
                     ("*Listbox.borderWidth", 0), ("*Text.background", "#ffffff"),
                     ("*Text.highlightThickness", 0), ("*Canvas.highlightThickness", 0),
                     ("*Menu.background", "#ffffff"), ("*Menu.activeBackground", SELECT),
                     ("*Menu.activeForeground", TEXT), ("*TCombobox*Listbox.font", F["body"]),
                     ("*TCombobox*Listbox.selectBackground", SELECT),
                     ("*TCombobox*Listbox.selectForeground", TEXT)):
        root.option_add(opt, val)

    st = ttk.Style(root)
    st.theme_use("clam")
    st.configure(".", background=GROUND, foreground=TEXT, font=F["body"], bordercolor=HAIR, lightcolor=GROUND,
                 darkcolor=GROUND, troughcolor=SURFACE, focuscolor=TEXT, selectbackground=SELECT,
                 selectforeground=TEXT, fieldbackground="#ffffff", insertcolor=TEXT, arrowcolor=TEXT_2)
    st.configure("TFrame", background=GROUND)
    st.configure("Card.TFrame", background=SURFACE)
    st.configure("TLabel", background=GROUND, foreground=TEXT)
    st.configure("Muted.TLabel", foreground=MUTED, font=F["small"])
    st.configure("H1.TLabel", font=F["h1"])
    st.configure("H2.TLabel", font=F["h2"])
    st.configure("Brand.TLabel", font=F["brand"])
    for name in ("Card.TLabel", "CardMuted.TLabel", "CardH2.TLabel", "CardH3.TLabel"):
        st.configure(name, background=SURFACE)
    st.configure("CardMuted.TLabel", foreground=MUTED, font=F["small"])
    st.configure("CardH2.TLabel", font=F["h2"])
    st.configure("CardH3.TLabel", font=F["h3"])

    # ---- pill buttons: secondary (default), primary (black), navigation (quiet / selected)
    pills = {
        "TButton": (_pill(GROUND, HAIR), _pill(SURFACE, HAIR), _pill(SURFACE_2, HAIR), TEXT),
        "Primary.TButton": (_pill(ACTION), _pill(ACTION_HOVER), _pill("#000000"), ACTION_TEXT),
        "Nav.TButton": (_pill(GROUND), _pill(SURFACE), _pill(SURFACE_2), TEXT_2),
        "NavOn.TButton": (_pill(ACTION), _pill(ACTION_HOVER), _pill("#000000"), ACTION_TEXT),
        "TMenubutton": (_pill(GROUND, HAIR), _pill(SURFACE, HAIR), _pill(SURFACE_2, HAIR), TEXT),
    }
    disabled = _pill(SURFACE)
    for style, (rest, hover, press, fg) in pills.items():
        el = style.replace(".", "_") + "_pill"
        st.element_create(el, "image", rest, ("disabled", disabled), ("pressed", press), ("active", hover),
                          border=(16, 15), padding=(0, 0), sticky="nsew")
        kind = "Menubutton" if "Menubutton" in style else "Button"
        st.layout(style, [(el, {"sticky": "nsew", "children": [
            (f"{kind}.padding", {"sticky": "nsew", "children": [(f"{kind}.label", {"sticky": "nsew"})]})]})])
        st.configure(style, foreground=fg, padding=(16, 6), anchor="center", font=F["body"], background=GROUND)
        st.map(style, foreground=[("disabled", MUTED)], background=[("active", GROUND)])
    st.configure("Nav.TButton", padding=(14, 6))
    st.configure("NavOn.TButton", padding=(14, 6))
    st.configure("Primary.TButton", font=F["body_b"])
    st.configure("Go.TButton", padding=(30, 6))
    st.layout("Go.TButton", st.layout("Primary.TButton"))
    st.configure("Go.TButton", foreground=ACTION_TEXT, font=F["body_b"], anchor="center", background=GROUND)
    st.map("Go.TButton", foreground=[("disabled", MUTED)])

    # ---- fields and lists
    st.configure("TCombobox", padding=(8, 4), arrowsize=13, fieldbackground="#ffffff", background=GROUND,
                 bordercolor=HAIR, lightcolor="#ffffff", darkcolor="#ffffff")
    st.map("TCombobox", fieldbackground=[("readonly", "#ffffff")], selectbackground=[("readonly", "#ffffff")],
           selectforeground=[("readonly", TEXT)], bordercolor=[("focus", TEXT_2)])
    st.configure("TEntry", padding=(6, 3), bordercolor=HAIR, lightcolor="#ffffff", darkcolor="#ffffff")
    st.map("TEntry", bordercolor=[("focus", TEXT_2)])
    st.configure("TCheckbutton", background=GROUND, indicatorbackground="#ffffff", indicatorforeground=TEXT,
                 indicatormargin=(0, 0, 6, 0))
    st.map("TCheckbutton", background=[("active", GROUND)], indicatorbackground=[("selected", "#ffffff")])
    st.configure("Card.TCheckbutton", background=SURFACE, font=F["small"], foreground=TEXT_2)
    st.map("Card.TCheckbutton", background=[("active", SURFACE)])
    st.configure("Treeview", background="#ffffff", fieldbackground="#ffffff", foreground=TEXT, rowheight=24,
                 bordercolor=HAIR, lightcolor=HAIR, darkcolor=HAIR, font=F["body"])
    st.map("Treeview", background=[("selected", SELECT)], foreground=[("selected", TEXT)])
    st.configure("Treeview.Heading", background=SURFACE, foreground=TEXT_2, font=F["small_b"], relief="flat",
                 padding=(6, 4), bordercolor=HAIR, lightcolor=SURFACE, darkcolor=SURFACE)
    st.map("Treeview.Heading", background=[("active", SURFACE_2)])
    for orient in ("Vertical", "Horizontal"):            # thin scrollbars without arrows
        st.layout(f"{orient}.TScrollbar", [(f"{orient}.Scrollbar.trough", {"sticky": "nsew", "children": [
            (f"{orient}.Scrollbar.thumb", {"expand": "1", "sticky": "nsew"})]})])
        st.configure(f"{orient}.TScrollbar", troughcolor=GROUND, background="#d4d4d8", bordercolor=GROUND,
                     lightcolor="#d4d4d8", darkcolor="#d4d4d8", arrowsize=10, gripcount=0)
        st.map(f"{orient}.TScrollbar", background=[("active", "#a1a1aa")])
    st.configure("TNotebook", background=GROUND, bordercolor=HAIR, tabmargins=(0, 0, 0, 0))
    st.configure("TNotebook.Tab", background=GROUND, foreground=TEXT_2, padding=(14, 5), bordercolor=HAIR,
                 lightcolor=GROUND, font=F["body"])
    st.map("TNotebook.Tab", background=[("selected", SURFACE)], foreground=[("selected", TEXT)])
    st.configure("TPanedwindow", background=GROUND)
    st.configure("Sash", sashthickness=8, gripcount=0, background=GROUND, lightcolor=GROUND, bordercolor=GROUND)
    st.configure("TSeparator", background=HAIR)
    _scale_matplotlib()
    return st


class Card(tk.Canvas):
    """Inset card: a rounded SURFACE panel on the GROUND; put widgets in card.body."""

    def __init__(self, parent, radius=16, pad=14, bg=GROUND):
        super().__init__(parent, background=bg, highlightthickness=0, borderwidth=0)
        self.radius, self.pad = radius, pad
        self.body = ttk.Frame(self, style="Card.TFrame")
        self._win = self.create_window(pad, pad, window=self.body, anchor="nw")
        self.bind("<Configure>", self._redraw)

    def _redraw(self, e):
        w, h, r = e.width, e.height, self.radius
        self.delete("bg")
        pts = [r, 0, w - r, 0, w, 0, w, r, w, h - r, w, h, w - r, h, r, h, 0, h, 0, h - r, 0, r, 0, 0]
        self.create_polygon(pts, smooth=True, fill=SURFACE, outline="", tags="bg")
        self.tag_lower("bg")
        self.coords(self._win, self.pad, self.pad)
        self.itemconfigure(self._win, width=max(1, w - 2 * self.pad), height=max(1, h - 2 * self.pad))
