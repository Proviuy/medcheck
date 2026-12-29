"""MedCheck · seguimiento local del plan de Medicina (Udelar).
Ejecutar: python MedCheck.py
No requiere bibliotecas externas: Python 3.10+ y Tkinter.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import sqlite3
import sys
import json
from datetime import datetime
from tkinter import filedialog
from medcheck_io import backup_data, read_backup, make_report, MAX_BYTES, MAX_CREDITS
import tkinter as tk
from tkinter import ttk, font

VERSION = "1.9.0"
RELEASE_DATE = "28/12/2026"
APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "progreso.sqlite3"
IMAGES_DIR = APP_DIR / "imagenes"

# Paleta MedCheck: tonos intensos solo como acento.
SURFACE = "#493B40"
WHITE = "#FFFFFF"
INK = "#F4E8EA"
WINE = "#4F000B"
BG = "#382D30"
BURGUNDY = "#720026"
ROSE = "#CE4257"
CORAL = "#FF7F51"
ORANGE = "#FF9B54"
MUTED = "#D9C6C9"
LINE = "#655057"
SOFT = "#573740"
LOCKED = "#403539"
LOCK_TEXT = "#C9B6BB"
FONT = "Bahnschrift"


def dim_color(widget, color):
    """Oscurecer un color sin superponer una trama visible."""
    r, g, b = widget.winfo_rgb(color)
    return "#%02x%02x%02x" % tuple(int(v / 257 * .35) for v in (r, g, b))


BUTTON_FILES = {
    CORAL: "aprobar", ORANGE: "aprobar_activo",
    BURGUNDY: "aprobada", WINE: "aprobada_activo",
    BG: "bloqueada", LINE: "resaltado", SURFACE: "secundario",
}


class RoundedButton(tk.Canvas):
    def __init__(self, parent, command, *, compact=False):
        super().__init__(parent, bg=parent["bg"], bd=0, highlightthickness=0,
                         takefocus=True, cursor="hand2")
        self.command = command
        self.face = font.Font(root=self, family=FONT, size=9 if compact else 10,
                              weight="normal" if compact else "bold")
        self.compact = compact
        self.hover = False
        self.bind("<Enter>", lambda e: self.highlight(True))
        self.bind("<Leave>", lambda e: self.highlight(False))
        self.bind("<FocusIn>", self.paint)
        self.bind("<FocusOut>", self.paint)
        self.bind("<ButtonRelease-1>", self.release)
        for key in ("<Return>", "<space>"):
            self.bind(key, lambda e: self.invoke())

    def style(self, text, bg, fg, activebackground, activeforeground):
        self.caption = text
        self.normal = bg, fg
        self.active = activebackground, activeforeground
        target = self.winfo_fpixels("1i") * (106/96 if self.compact else 1.25)
        sizes = {106: 26, 132: 32, 160: 40, 212: 52} if self.compact else {120: 32, 150: 40, 180: 48, 240: 64}
        self.w = min(sizes, key=lambda width: abs(width - target))
        self.h = sizes[self.w]
        self.configure(width=self.w, height=self.h, bg=self.master["bg"])
        self.paint()
        return self

    def highlight(self, hover):
        self.hover = hover
        self.paint()

    def button_image(self, color):
        root = self.winfo_toplevel()
        cache = root.__dict__.setdefault("_button_images", {})
        key = color, self.w
        if key not in cache:
            path = IMAGES_DIR / f"{BUTTON_FILES[color]}_{self.w}.png"
            cache[key] = tk.PhotoImage(master=root, file=str(path))
        return cache[key]

    def paint(self, event=None):
        self.delete("all")
        bg, fg = self.active if self.hover else self.normal
        w, h = self.w, self.h
        r = h / 2
        if getattr(self, "_dimmed", False):
            bg, fg = dim_color(self, bg), dim_color(self, fg)
            self.create_rectangle(r, 0, w-r, h, fill=bg, outline="")
            self.create_oval(0, 0, h, h, fill=bg, outline="")
            self.create_oval(w-h, 0, w, h, fill=bg, outline="")
        else:
            try:
                self.create_image(0, 0, anchor="nw", image=self.button_image(bg))
            except tk.TclError:
                self.create_rectangle(r, 0, w-r, h, fill=bg, outline="")
                self.create_oval(0, 0, h, h, fill=bg, outline="")
                self.create_oval(w-h, 0, w, h, fill=bg, outline="")
        self.create_text(w/2, r, text=self.caption, font=self.face, fill=fg)

    def release(self, event):
        if 0 <= event.x < self.w and 0 <= event.y < self.h:
            self.invoke()

    def invoke(self):
        self.command()
        return "break"


class PopupButton(tk.Canvas):
    """Botón de longitud variable, con colores y bordes propios de MedCheck."""
    def __init__(self, parent, text, command, *, primary=False, danger=False, compact=False):
        super().__init__(parent, bg=parent["bg"], highlightthickness=0,
                         bd=0, cursor="hand2", takefocus=True)
        self.command = command
        self.caption = text
        self.primary = primary
        self.danger = danger
        self.compact = compact
        self.hover = False
        self.face = font.Font(root=self, family=FONT, size=9 if compact else 10, weight="bold")
        self.bind("<Enter>", lambda e: self.set_hover(True))
        self.bind("<Leave>", lambda e: self.set_hover(False))
        self.bind("<FocusIn>", self.paint)
        self.bind("<FocusOut>", self.paint)
        self.bind("<ButtonRelease-1>", self.release)
        self.bind("<Return>", self.invoke)
        self.bind("<space>", self.invoke)
        self.set_caption(text)

    def set_caption(self, text):
        self.caption = text
        self.h = max(26 if self.compact else 36, self.face.metrics("linespace") + (10 if self.compact else 16))
        self.w = max(self.h, self.face.measure(text) + (20 if self.compact else 28))
        self.configure(width=self.w, height=self.h)
        self.paint()

    def set_hover(self, hover):
        self.hover = hover
        self.paint()

    def paint(self, event=None):
        self.delete("all")
        w, h = self.w, self.h
        r = h / 2
        if self.primary:
            fill, fg, edge = (ORANGE if self.hover else CORAL), WINE, CORAL
        elif self.danger:
            fill, fg, edge = (WINE if self.hover else BURGUNDY), WHITE, BURGUNDY
        else:
            fill, fg, edge = (LINE if self.hover else self.master["bg"]), ORANGE, LINE
        if self.focus_get() is self:
            edge = ORANGE
        def pill(inset, color):
            self.create_rectangle(r, inset, w-r, h-inset, fill=color, outline="")
            self.create_oval(inset, inset, h-inset, h-inset, fill=color, outline="")
            self.create_oval(w-h+inset, inset, w-inset, h-inset, fill=color, outline="")
        pill(0, edge)
        pill(1, fill)
        self.create_text(w/2, h/2, text=self.caption, font=self.face, fill=fg)

    def release(self, event):
        if 0 <= event.x < self.w and 0 <= event.y < self.h:
            return self.invoke()

    def invoke(self, event=None):
        self.command()
        return "break"



@dataclass(frozen=True)
class Subject:
    id: int
    code: str
    name: str
    year: int
    term: str
    credits: int
    all_of: tuple[int, ...] = ()
    any_of: tuple[int, ...] = ()
    note: str = ""


FIRST_TRIENNIUM = tuple(range(1, 15))
MC1_OPTIONS = tuple(range(5, 14))
BASE_CLINIC = FIRST_TRIENNIUM + (15, 16)
CLINICAL_OPTIONS = (17, 18, 19, 21, 23)
SUBJECTS = (
    Subject(1, "MIBCM", "Introducción a la Biología Celular y Molecular", 1, "Primer semestre", 10),
    Subject(2, "MIBES", "Introducción a la Bioestadística", 1, "Primer semestre", 5),
    Subject(3, "MSPHB", "Salud Pública y Humanidades", 1, "Primer semestre", 11),
    Subject(4, "MAT1", "Aprendizaje en Territorio 1", 1, "Primer semestre", 14),
    Subject(5, "MBCM", "Biología Celular y Molecular", 1, "Segundo semestre", 37, (1,)),
    Subject(6, "MAT2", "Aprendizaje en Territorio 2", 1, "Segundo semestre", 8, (4,)),
    Subject(7, "MANAT", "Anatomía (CBCC2)", 2, "Tercer semestre", 34, (3,)),
    Subject(8, "MBDT", "Biología del Desarrollo y de los Tejidos", 2, "Tercer semestre", 11, (5,)),
    Subject(9, "MHESA", "Histología y Embriología de Sistemas y Aparatos", 2, "Cuarto semestre", 6, (5,)),
    Subject(10, "BCC3N", "Neurociencias (sin Histología)", 2, "Cuarto semestre", 21, (5,)),
    Subject(11, "BCC4C", "Cardiovascular y Respiratorio (sin Histología)", 2, "Cuarto semestre", 18, (5,)),
    Subject(12, "BCC5", "Digestivo, Renal, Endocrino, Metabolismo y Reproducción", 3, "Quinto semestre", 45, (5, 7)),
    Subject(13, "BCC6", "Hematología e Inmunobiología", 3, "Sexto semestre", 27, (5,)),
    Subject(14, "MC1", "Metodología Científica 1", 3, "Sexto semestre", 18, (2,), MC1_OPTIONS),
    Subject(15, "M4PNA", "Medicina en el Primer Nivel de Atención (CIMGI)", 4, "Anuales · Séptimo y octavo semestre", 20, FIRST_TRIENNIUM),
    Subject(16, "M4BCP", "Bases Científicas de la Patología", 4, "Anuales · Séptimo y octavo semestre", 35, FIRST_TRIENNIUM),
    Subject(17, "M4PED", "Pediatría", 4, "Octavo semestre", 27, FIRST_TRIENNIUM),
    Subject(18, "M4GYN", "Ginecología y Neonatología", 4, "Octavo semestre", 28, BASE_CLINIC),
    Subject(19, "MCM", "Clínica Médica", 5, "Noveno y décimo semestre", 87, BASE_CLINIC),
    Subject(20, "MPMT", "Patología Médica y Terapéutica", 5, "Noveno y décimo semestre", 23, FIRST_TRIENNIUM + (16,)),
    Subject(21, "M6CQ", "Clínica Quirúrgica", 6, "Undécimo y duodécimo semestre", 57, BASE_CLINIC),
    Subject(22, "M6PQ", "Patología Quirúrgica", 6, "Undécimo y duodécimo semestre", 11, FIRST_TRIENNIUM + (16,)),
    Subject(23, "M6MFC", "MFC – Salud Mental en Comunidad – Psicología Médica", 6, "Undécimo y duodécimo semestre", 17, FIRST_TRIENNIUM + (15,)),
    Subject(24, "M6MC2", "Metodología Científica 2", 6, "Undécimo y duodécimo semestre", 25, BASE_CLINIC, CLINICAL_OPTIONS),
    Subject(25, "INTO", "Internado Rotatorio", 7, "Decimotercer y decimocuarto semestre", 146, tuple(range(1, 25))),
)
BY_ID = {subject.id: subject for subject in SUBJECTS}
REQUIRED_CREDITS = sum(subject.credits for subject in SUBJECTS)
EXTRA_TARGET = 60
TOTAL_CREDITS = REQUIRED_CREDITS + EXTRA_TARGET

def extra_missing(opt, elec):
    return max(0, EXTRA_TARGET - opt - elec, max(0, 15-opt) + max(0, 10-elec))

def counted_extras(opt, elec):
    return EXTRA_TARGET - extra_missing(opt, elec)
ALL_IDS = frozenset(BY_ID)
MILESTONES = (
    ("Cuarto año", "Llegar a cuarto año", frozenset(FIRST_TRIENNIUM)),
    ("Internado", "Llegar al internado", frozenset(range(1, 25))),
    ("Título", "Terminar la carrera", ALL_IDS),
)


def credit_sum(ids):
    return sum(BY_ID[i].credits for i in ids if i in BY_ID)


def missing_requirements(subject, approved):
    required = tuple(i for i in subject.all_of if i not in approved)
    alternatives = subject.any_of if subject.any_of and not set(subject.any_of) & approved else ()
    return required, alternatives


def eligible(subject, approved):
    return not any(missing_requirements(subject, approved))


def undo_with_dependents(subject_id, approved):
    """Devuelve el conjunto válido restante y todas las aprobaciones a retirar."""
    original = set(approved)
    remaining = original - {subject_id}
    while True:
        blocked = {i for i in remaining if not eligible(BY_ID[i], remaining)}
        if not blocked:
            return remaining, original - remaining
        remaining -= blocked


class ProgressStore:
    """Base de datos SQLite local. Cada cambio es una transacción."""
    def __init__(self, path=DB_PATH):
        self.conn = sqlite3.connect(path)
        self.conn.execute("CREATE TABLE IF NOT EXISTS aprobadas "
                          "(materia_id INTEGER PRIMARY KEY, fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS complementarias "
                          "(id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, tipo TEXT NOT NULL, creditos INTEGER NOT NULL)")
        self.conn.commit()

    def extras(self):
        return list(self.conn.execute("SELECT id,nombre,tipo,creditos FROM complementarias ORDER BY id"))

    def load(self):
        return {row[0] for row in self.conn.execute("SELECT materia_id FROM aprobadas")} & ALL_IDS

    def save(self, approved):
        approved = set(approved)
        if not approved <= ALL_IDS:
            raise ValueError("Materia desconocida")
        with self.conn:
            self.conn.executemany("DELETE FROM aprobadas WHERE materia_id = ?",
                                  [(i,) for i in self.load() - approved])
            self.conn.executemany("INSERT OR IGNORE INTO aprobadas(materia_id) VALUES (?)",
                                  [(i,) for i in approved])

    def replace_progress(self, approved, extras):
        """Reemplaza ambos registros en una sola transacción."""
        approved = set(approved)
        if not approved <= ALL_IDS:
            raise ValueError("Materia desconocida")
        with self.conn:
            self.conn.executemany("DELETE FROM aprobadas WHERE materia_id=?", [(i,) for i in self.load()-approved])
            self.conn.executemany("INSERT OR IGNORE INTO aprobadas(materia_id) VALUES (?)", [(i,) for i in approved])
            self.conn.execute("DELETE FROM complementarias")
            self.conn.executemany("INSERT INTO complementarias(nombre,tipo,creditos) VALUES (?,?,?)", extras)

    def close(self):
        self.conn.close()


WINDOWS_APP_ID = "Provi.MedCheck.Medicina"


def windows_taskbar(hwnd, *, clear=False):
    """Indicar a Windows cómo volver a abrir la app desde la barra de tareas."""
    import ctypes as ct
    from uuid import UUID

    class PropertyKey(ct.Structure):
        _fields_ = [("fmtid", ct.c_ubyte * 16), ("pid", ct.c_ulong)]

    class StringVariant(ct.Structure):
        # PROPVARIANT para VT_LPWSTR o VT_EMPTY.
        _fields_ = [("vt", ct.c_ushort), ("reserved", ct.c_ushort * 3),
                    ("value", ct.c_wchar_p), ("padding", ct.c_void_p)]

    iid = UUID("886d8eeb-8cf2-4446-8d02-cdba1dbdcf99").bytes_le
    fmt = UUID("9f4c2855-9f79-4b39-a8d0-e1d42de1d5f3").bytes_le
    store = ct.c_void_p()
    shell = ct.windll.shell32
    if shell.SHGetPropertyStoreForWindow(hwnd, iid, ct.byref(store)) != 0:
        return False
    table = ct.cast(store, ct.POINTER(ct.POINTER(ct.c_void_p))).contents
    release = ct.WINFUNCTYPE(ct.c_ulong, ct.c_void_p)(table[2])
    try:
        set_value = ct.WINFUNCTYPE(ct.c_long, ct.c_void_p, ct.POINTER(PropertyKey),
                                   ct.POINTER(StringVariant))(table[6])
        exe = Path(sys.executable).with_name("pythonw.exe")
        if not exe.exists():
            exe = Path(sys.executable)
        # Configurar el identificador al final, cuando ya están los datos del acceso.
        properties = {
            2: f'"{exe}" "{Path(__file__).resolve()}"',
            3: str(IMAGES_DIR / "MedCheck.ico") + ",0",
            4: "MedCheck",
            5: WINDOWS_APP_ID,
        }
        for pid, text in properties.items():
            key = PropertyKey((ct.c_ubyte * 16).from_buffer_copy(fmt), pid)
            value = StringVariant()
            if not clear:
                value.vt, value.value = 31, text
            if set_value(store, ct.byref(key), ct.byref(value)) != 0:
                return False
        return True
    finally:
        release(store)


class MedCheck(tk.Tk):
    def __init__(self):
        super().__init__()
        self.icon_handles = []
        self.title("MedCheck · Medicina Udelar")
        self.configure(bg=BG)
        self.geometry(f"{min(1190, self.winfo_screenwidth()-30)}x{min(810, self.winfo_screenheight()-90)}")
        self.minsize(950, 680)
        self.protocol("WM_DELETE_WINDOW", self.close_app)
        self.default_font = font.Font(family=FONT, size=11)
        self.option_add("*Font", self.default_font)
        self.font_normal = font.Font(family=FONT, size=11)
        self.font_done = font.Font(family=FONT, size=11, overstrike=True)
        self.rows = {}
        self.year_counts = {}
        self.goal_labels = []
        self.store = ProgressStore()
        self.popup = None
        self._dimmed_widgets = []
        self.approved = self.store.load()
        self.logo_image = None
        try:
            self.logo_image = tk.PhotoImage(file=str(IMAGES_DIR / "logo.png"))
            self.iconphoto(True, self.logo_image)
            if sys.platform == "win32":
                self.iconbitmap(str(IMAGES_DIR / "MedCheck.ico"))
        except tk.TclError:
            pass
        self.setup_scrollbar()
        self.bind("<Escape>", self.escape_popup, add="+")
        self.build_ui()
        self.refresh()

    @staticmethod
    def label(parent, text="", *, bg=BG, fg=INK, size=11, weight="normal", **kwargs):
        return tk.Label(parent, text=text, bg=bg, fg=fg, font=(FONT, size, weight), **kwargs)

    def setup_scrollbar(self):
        # Las puntas permanecen fijas al estirar el centro de cada imagen.
        try:
            self.scroll_images = [
                tk.PhotoImage(master=self, file=str(IMAGES_DIR / f"barra_{name}.png"))
                for name in ("riel", "control", "activo")
            ]
        except tk.TclError:
            ttk.Style(self).configure("Facu.Vertical.TScrollbar", background=LINE, troughcolor=BG)
            return
        track, thumb, hover = self.scroll_images
        style = ttk.Style(self)
        style.element_create("Facu.trough", "image", track, border=(0, 7), padding=0)
        style.element_create("Facu.thumb", "image", thumb, ("pressed", hover),
                             ("active", hover), border=(0, 7), padding=0)
        style.layout("Facu.Vertical.TScrollbar", [
            ("Facu.trough", {"sticky": "nswe", "children": [
                ("Facu.thumb", {"sticky": "nswe", "unit": 1})
            ]})
        ])

    def setup_titlebar(self, header):
        import ctypes as ct
        from ctypes import wintypes as wt
        self.user32 = ct.windll.user32
        u = self.user32
        u.GetAncestor.argtypes = [wt.HWND, wt.UINT]
        u.GetAncestor.restype = wt.HWND
        u.GetWindowLongW.argtypes = [wt.HWND, ct.c_int]
        u.SetWindowLongW.argtypes = [wt.HWND, ct.c_int, ct.c_long]
        u.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ct.c_int, ct.c_int, ct.c_int, ct.c_int, wt.UINT]
        u.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        self.drag_start = None
        self.zoomed = False
        self.controls = {}

        def start(event):
            self.drag_start = event.x_root, event.y_root

        def drag(event):
            if self.drag_start is None:
                return
            x, y = self.drag_start
            if abs(x-event.x_root) + abs(y-event.y_root) < 4:
                return
            self.drag_start = None
            u.ReleaseCapture()
            pos = (event.x_root & 0xffff) | ((event.y_root & 0xffff) << 16)
            u.PostMessageW(self.native_hwnd(), 0xA1, 2, pos)

        def bind_drag(widget):
            widget.bind("<Button-1>", start)
            widget.bind("<B1-Motion>", drag)
            widget.bind("<ButtonRelease-1>", lambda e: setattr(self, "drag_start", None))
            widget.bind("<Double-Button-1>", self.toggle_window)
            for child in widget.winfo_children():
                bind_drag(child)

        bind_drag(header)
        for name, command in (("cerrar", self.close_app), ("maximizar", self.toggle_window),
                              ("minimizar", self.iconify)):
            button = tk.Canvas(header, width=42, height=34, bg=BG, bd=0,
                               highlightthickness=0, takefocus=True, cursor="hand2")
            button.pack(side="right", padx=2)
            self.controls[name] = button
            button.bind("<Enter>", lambda e, n=name: self.paint_control(n, True))
            button.bind("<Leave>", lambda e, n=name: self.paint_control(n))
            button.bind("<FocusIn>", lambda e, n=name: self.paint_control(n, True))
            button.bind("<FocusOut>", lambda e, n=name: self.paint_control(n))
            button.bind("<ButtonRelease-1>", lambda e, cmd=command: cmd() if 0 <= e.x < 42 and 0 <= e.y < 34 else None)
            for key in ("<Return>", "<space>"):
                button.bind(key, lambda e, cmd=command: cmd())
            self.paint_control(name)
        self.bind("<Map>", self.apply_frame, add="+")
        self.bind("<Configure>", self.sync_window, add="+")
        self.after_idle(self.apply_frame)
        self.after(150, self.apply_frame)

    def native_hwnd(self):
        return self.user32.GetAncestor(self.winfo_id(), 2) or int(self.frame(), 0)

    def apply_frame(self, event=None):
        if event is not None and event.widget is not self:
            return
        hwnd = self.native_hwnd()
        style = self.user32.GetWindowLongW(hwnd, -16)
        # Conservar el marco de redimensionamiento nativo con composición DWM.
        import ctypes as ct
        try:
            dwm = ct.windll.dwmapi
            policy = ct.c_int(2)  # DWMNCRP_ENABLED
            dwm.DwmSetWindowAttribute(ct.c_void_p(hwnd), 2, ct.byref(policy), ct.sizeof(policy))
            dark = ct.c_int(1)
            for attr in (19, 20):
                dwm.DwmSetWindowAttribute(ct.c_void_p(hwnd), attr, ct.byref(dark), ct.sizeof(dark))
            border = ct.c_uint(0xFFFFFFFE)
            dwm.DwmSetWindowAttribute(ct.c_void_p(hwnd), 34, ct.byref(border), ct.sizeof(border))
            caption = ct.c_uint(0x00302D38)
            dwm.DwmSetWindowAttribute(ct.c_void_p(hwnd), 35, ct.byref(caption), ct.sizeof(caption))
        except (AttributeError, OSError):
            pass
        # Eliminar también WS_THICKFRAME: evita el marco claro residual.
        mask = 0x00C00000 | 0x00040000
        if style & mask:
            self.user32.SetWindowLongW(hwnd, -16, style & ~mask)
        self.user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, 0x237)

    def toggle_window(self, event=None):
        self.drag_start = None
        self.state("normal" if self.state() == "zoomed" else "zoomed")
        self.after_idle(self.apply_frame)
        return "break"

    def sync_window(self, event):
        if event.widget is self:
            zoomed = self.state() == "zoomed"
            if zoomed != self.zoomed:
                self.zoomed = zoomed
                self.paint_control("maximizar")
                self.after_idle(self.apply_frame)

    def paint_control(self, name, hover=False):
        c = self.controls[name]
        c.delete("all")
        color = BG
        c.configure(bg=BG)
        fg = (ROSE if name == "cerrar" else ORANGE) if hover else MUTED
        if name == "minimizar":
            c.create_line(15, 17, 27, 17, fill=fg, width=2)
        elif name == "cerrar":
            c.create_line(15, 11, 27, 23, fill=fg, width=2)
            c.create_line(27, 11, 15, 23, fill=fg, width=2)
        elif self.zoomed:
            c.create_rectangle(18, 10, 28, 20, outline=fg, width=1)
            c.create_rectangle(14, 14, 24, 24, outline=fg, fill=color, width=1)
        else:
            c.create_rectangle(15, 11, 27, 23, outline=fg, width=1)

    def build_ui(self):
        header = tk.Frame(self, bg=BG, padx=26, pady=17)
        header.pack(fill="x")
        if self.logo_image:
            self.header_logo = self.logo_image.subsample(2, 2)
            tk.Label(header, image=self.header_logo, bg=BG).pack(side="left", padx=(0, 12))
        else:
            self.label(header, "✓", bg=WINE, fg=ORANGE, size=24, weight="bold", width=2).pack(side="left", padx=(0, 12))
        brand = tk.Frame(header, bg=BG)
        brand.pack(side="left")
        self.label(brand, "MedCheck", fg=INK, size=23, weight="bold", anchor="w").pack(anchor="w")
        self.label(brand, "Medicina · Universidad de la República", fg=MUTED, size=10).pack(anchor="w")
        if sys.platform == "win32":
            self.setup_titlebar(header)
        self.label(header, "Previaturas · 2026", fg=MUTED, size=10).pack(side="right", padx=16)
        tk.Frame(self, bg=LINE, height=1).pack(fill="x")

        body = tk.Frame(self, bg=BG, padx=26, pady=19)
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=1, minsize=545)
        body.grid_columnconfigure(1, weight=0, minsize=332)
        body.grid_rowconfigure(0, weight=1)
        left = tk.Frame(body, bg=BG)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 21))
        title_line = tk.Frame(left, bg=BG)
        title_line.pack(fill="x")
        self.label(title_line, "Plan de estudios", fg=INK, size=17, weight="bold").pack(side="left")
        self.subject_count = self.label(title_line, fg=MUTED, size=10)
        self.subject_count.pack(side="right")
        legend = tk.Frame(left, bg=BG)
        legend.pack(fill="x", pady=(8, 11))
        for text, color in (("✓  Aprobada", ORANGE), ("○  Habilitada", INK), ("🔒  Bloqueada", LOCK_TEXT)):
            self.label(legend, text, fg=color, size=10).pack(side="left", padx=(0, 16))

        scroll = tk.Frame(left, bg=BG)
        scroll.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(scroll, bg=BG, highlightthickness=0, bd=0)
        bar = ttk.Scrollbar(scroll, style="Facu.Vertical.TScrollbar", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.course_frame = tk.Frame(self.canvas, bg=BG)
        self.course_window = self.canvas.create_window((0, 0), window=self.course_frame, anchor="nw")
        self.course_frame.bind("<Configure>", lambda _: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self.resize_courses)
        self.bind_all("<MouseWheel>", self.on_wheel)
        self.bind_all("<Button-4>", self.on_wheel)
        self.bind_all("<Button-5>", self.on_wheel)
        self.build_course_list()

        right = tk.Frame(body, bg=BG, width=332)
        right.grid(row=0, column=1, sticky="nsew")
        right.pack_propagate(False)
        
        progress_header = tk.Frame(right, bg=BG)
        progress_header.pack(fill="x", pady=(0,13))
        self.label(progress_header, "Mi progreso", fg=INK, size=17, weight="bold").pack(side="left")
        self.info_button(progress_header, self.show_progress_info).pack(side="left", padx=7)
        card = tk.Frame(right, bg=SURFACE, highlightthickness=1, highlightbackground=LINE, padx=17, pady=17)
        card.pack(fill="x")
        self.label(card, "Créditos totales", bg=SURFACE, fg=MUTED, size=10).pack(anchor="w")
        numbers = tk.Frame(card, bg=SURFACE)
        numbers.pack(fill="x", pady=(4, 2))
        self.credits_label = self.label(numbers, bg=SURFACE, fg=ORANGE, size=23, weight="bold")
        self.credits_label.pack(side="left")
        self.percent_label = self.label(numbers, bg=SURFACE, fg=MUTED, size=13, weight="bold")
        self.percent_label.pack(side="right")
        self.progress = tk.Canvas(card, bg=SURFACE, height=63, highlightthickness=0, bd=0)
        self.progress.pack(fill="x", pady=(9, 7))
        self.progress.bind("<Configure>", lambda _: self.draw_progress())
        tk.Frame(card, height=1, bg=LINE).pack(fill="x", pady=(0, 4))
        for i, (_, long_name, required_ids) in enumerate(MILESTONES):
            item = tk.Frame(card, bg=SURFACE)
            item.pack(fill="x", pady=(8, 3))
            self.label(item, long_name, bg=SURFACE, fg=INK, size=11, weight="bold", anchor="w").pack(fill="x")
            label = self.label(item, bg=SURFACE, fg=MUTED, size=10, anchor="w", justify="left", wraplength=270)
            label.pack(fill="x", pady=(3, 0))
            self.goal_labels.append(label)
            if i < len(MILESTONES) - 1:
                tk.Frame(card, bg=LINE, height=1).pack(fill="x", pady=(4, 0))
        progress_tools = tk.Frame(right, bg=BG)
        progress_tools.pack(fill="x", pady=(8, 0))
        self.saved_label = self.label(progress_tools, "✓  Guardado local", fg=MUTED, size=9, anchor="w")
        self.saved_label.pack(side="left", fill="x", expand=True)
        tk.Button(progress_tools, text="Gestionar progreso", command=self.show_manage_progress,
                  bg=SURFACE, fg=ORANGE, activebackground=LINE, activeforeground=INK,
                  font=(FONT,9,"bold"), relief="flat", bd=0, highlightthickness=0,
                  padx=8, pady=4, cursor="hand2").pack(side="right")
        self.extra_summary = self.label(right, fg=ORANGE, size=10, anchor="w")
        self.extra_summary.pack(fill="x", pady=(8, 2))
        self.action(right, "Optativas y electivas", self.show_extras, BURGUNDY, WHITE).pack(fill="x")
        preview = tk.Frame(right, bg=BG)
        preview.pack(fill="both", expand=True, pady=(7, 0))
        self.extra_canvas = tk.Canvas(preview, bg=BG, bd=0, highlightthickness=0)
        self.extra_canvas.pack(side="left", fill="both", expand=True)
        bar = ttk.Scrollbar(preview, style="Facu.Vertical.TScrollbar", command=self.extra_canvas.yview)
        bar.pack(side="right", fill="y")
        self.extra_canvas.configure(yscrollcommand=bar.set)
        self.extra_preview = tk.Frame(self.extra_canvas, bg=BG)
        self.extra_window = self.extra_canvas.create_window((0,0), anchor="nw", window=self.extra_preview)
        self.extra_canvas.bind("<Configure>", lambda e: self.extra_canvas.itemconfigure(self.extra_window, width=e.width))
        self.extra_preview.bind("<Configure>", lambda e: self.extra_canvas.configure(scrollregion=self.extra_canvas.bbox("all")))

        footer = tk.Frame(self, bg=BG, padx=26, pady=12)
        tk.Frame(self, bg=LINE, height=1).pack(fill="x")
        footer.pack(side="bottom", fill="x", before=body)
        self.label(footer, "– by Provi –", fg=MUTED, size=9).pack(side="left")
        for text, command in (("Actualizaciones", self.show_updates), ("ⓘ  Información", self.show_info)):
            RoundedButton(footer, command, compact=True).style(
                text, SURFACE, ORANGE, LINE, INK).pack(side="right", padx=3)

    def build_course_list(self):
        previous_year, previous_term = None, None
        year_names = {1: "Primer año", 2: "Segundo año", 3: "Tercer año", 4: "Cuarto año",
                      5: "Quinto año", 6: "Sexto año", 7: "Séptimo año"}
        for subject in SUBJECTS:
            if subject.year != previous_year:
                heading = tk.Frame(self.course_frame, bg=BG, padx=12, pady=8)
                heading.pack(fill="x", padx=(0, 8), pady=(9 if previous_year else 0, 3))
                self.label(heading, year_names[subject.year], bg=BG, fg=ORANGE, size=12, weight="bold").pack(side="left")
                count = self.label(heading, bg=BG, fg=ORANGE, size=10)
                count.pack(side="right")
                self.year_counts[subject.year] = count
                previous_year, previous_term = subject.year, None
            if subject.term != previous_term:
                self.label(self.course_frame, subject.term, fg=MUTED, size=10, weight="bold", anchor="w").pack(fill="x", padx=10, pady=(9, 4))
                previous_term = subject.term
            frame = tk.Frame(self.course_frame, bg=SURFACE, highlightthickness=1, highlightbackground=LINE, padx=12, pady=9)
            frame.pack(fill="x", padx=(0, 8), pady=3)
            frame.grid_columnconfigure(0, weight=1)
            name_label = tk.Label(frame, text=subject.name, font=self.font_normal, anchor="w", justify="left", bg=SURFACE, fg=INK, wraplength=420)
            name_label.grid(row=0, column=0, sticky="ew", padx=(0, 10))
            detail_label = self.label(frame, bg=SURFACE, fg=MUTED, size=9, anchor="w")
            detail_label.grid(row=1, column=0, sticky="ew", pady=(3, 0))
            button = RoundedButton(frame, lambda sid=subject.id: self.toggle(sid))
            button.grid(row=0, column=1, rowspan=2, sticky="e")
            self.rows[subject.id] = (frame, name_label, detail_label, button)

    def resize_courses(self, event):
        self.canvas.itemconfigure(self.course_window, width=event.width)
        for _, label, _, _ in self.rows.values():
            label.configure(wraplength=max(160, event.width - 180))

    def on_wheel(self, event):
        # Solo desplazar el listado cuando el cursor está sobre esa sección.
        if self.popup is not None:
            return
        widget = self.winfo_containing(self.winfo_pointerx(), self.winfo_pointery())
        while widget is not None:
            if widget in (self.canvas.master, self.extra_canvas.master):
                if getattr(event, "num", None) == 4:
                    amount = -1
                elif getattr(event, "num", None) == 5:
                    amount = 1
                else:
                    delta = event.delta
                    amount = -int(delta / 120) if abs(delta) >= 120 else (-1 if delta > 0 else 1)
                (self.canvas if widget == self.canvas.master else self.extra_canvas).yview_scroll(amount * 3, "units")
                return "break"
            widget = getattr(widget, "master", None)

    def toggle(self, sid):
        s = BY_ID[sid]
        if sid in self.approved:
            new, removed = undo_with_dependents(sid, self.approved)
            related = sorted(removed - {sid})
            if related:
                names = "\n".join("• " + BY_ID[i].name for i in related)
                self.dialog("Quitar aprobación", s.name,
                            ["También se quitarán estas aprobaciones por sus previaturas:", names],
                            confirm=lambda: self.save_approved(new))
                return
        elif not eligible(s, self.approved):
            self.show_requirements(s)
            return
        else:
            new = self.approved | {sid}
        self.save_approved(new)

    def save_approved(self, new):
        try:
            self.store.save(new)
        except (sqlite3.Error, OSError) as exc:
            self.dialog("No se pudo guardar", "Tu progreso no fue modificado.", [str(exc)])
            return
        self.approved = new
        self.refresh()

    def refresh(self):
        o, e = self.extra_totals()
        credits = credit_sum(self.approved) + counted_extras(o,e)
        self.credits_label.configure(text=f"{credits} / {TOTAL_CREDITS}")
        self.percent_label.configure(text=f"{credits / TOTAL_CREDITS:.1%}".replace(".", ","))
        self.subject_count.configure(text=f"{len(self.approved)} de {len(SUBJECTS)} aprobadas")
        for s in SUBJECTS:
            frame, name, detail, button = self.rows[s.id]
            done = s.id in self.approved
            locked = not done and not eligible(s, self.approved)
            background = SOFT if done else LOCKED if locked else SURFACE
            foreground = LOCK_TEXT if locked else MUTED if done else INK
            status = "Aprobada" if done else "Bloqueada" if locked else "Habilitada"
            frame.configure(bg=background)
            name.configure(bg=background, fg=foreground, font=self.font_done if done else self.font_normal)
            detail.configure(bg=background, text=f"{s.credits} créditos  ·  {status}", fg=foreground)
            if done:
                button.style(text="✓ Aprobada", bg=BURGUNDY, fg=WHITE, activebackground=WINE, activeforeground=WHITE)
            elif locked:
                button.style(text="🔒 Previaturas", bg=BG, fg=LOCK_TEXT, activebackground=LINE, activeforeground=INK)
            else:
                button.style(text="○ Aprobar", bg=CORAL, fg=WINE, activebackground=ORANGE, activeforeground=WINE)
        for year, label in self.year_counts.items():
            ids = {s.id for s in SUBJECTS if s.year == year}
            label.configure(text=f"{len(ids & self.approved)}/{len(ids)}   ·   {credit_sum(ids & self.approved)}/{credit_sum(ids)} cr.")
        for (_, _, required_ids), label in zip(MILESTONES, self.goal_labels):
            remaining = required_ids - self.approved
            if remaining:
                label.configure(text=f"Faltan {credit_sum(remaining)} créditos · {len(remaining)} materias" if len(remaining) != 1
                                else f"Faltan {credit_sum(remaining)} créditos · 1 materia", fg=MUTED)
            else:
                label.configure(text="✓ Objetivo alcanzado", fg=ORANGE)
        o, e = self.extra_totals()
        missing = extra_missing(o,e)
        self.extra_summary.configure(text=f"Optativas y electivas: {o+e}/60 cr.")
        if missing:
            self.goal_labels[-1].configure(text=f"Faltan {credit_sum(ALL_IDS-self.approved)} cr. obligatorios y {missing} complementarios", fg=MUTED)
        self.refresh_extra_preview()
        self.draw_progress()

    def extra_totals(self):
        totals = dict(self.store.conn.execute("SELECT tipo, SUM(creditos) FROM complementarias GROUP BY tipo"))
        return totals.get("Optativa", 0), totals.get("Electiva", 0)

    def refresh_extra_preview(self):
        for child in self.extra_preview.winfo_children():
            child.destroy()
        rows = self.store.extras()
        if not rows:
            self.label(self.extra_preview, "Todavía no agregaste materias.", fg=MUTED,
                       size=9, anchor="w").pack(fill="x", pady=5)
        for _, name, kind, credits in rows:
            item = tk.Frame(self.extra_preview, bg=SURFACE, padx=9, pady=5)
            item.pack(fill="x", pady=3)
            self.label(item, f"+{credits} cr.", bg=SURFACE, fg=ORANGE, weight="bold", size=10).pack(side="right", padx=(5,0))
            self.label(item, name, bg=SURFACE, size=10, anchor="w", justify="left", wraplength=212).pack(anchor="w", fill="x")
            self.label(item, kind, bg=SURFACE, fg=MUTED, size=9, anchor="w").pack(anchor="w")

    def action(self, parent, text, command, bg=CORAL, fg=WINE):
        return tk.Button(parent, text=text, command=command, bg=bg, fg=fg,
                         activebackground=LINE, activeforeground=INK,
                         relief="flat", bd=0, highlightthickness=0, padx=12, pady=7, cursor="hand2")

    def info_button(self, parent, command):
        return tk.Button(parent, text="ⓘ", command=command, bg=parent["bg"], fg=ORANGE,
                         activebackground=parent["bg"], activeforeground=CORAL, font=(FONT,12,"bold"),
                         bd=0, relief="flat", highlightthickness=0, padx=2, pady=0, cursor="hand2")

    def dim_background(self):
        # Los controles se oscurecen de forma uniforme, sin la trama de Tk.
        self._dimmed_canvas_items = []
        def walk(widget):
            old = {}
            for opt in ("background", "foreground", "highlightbackground", "activebackground", "activeforeground"):
                try:
                    color = widget.cget(opt)
                    if color:
                        widget.configure(**{opt: dim_color(widget, color)})
                        old[opt] = color
                except tk.TclError:
                    pass
            self._dimmed_widgets.append((widget, old))
            if isinstance(widget, RoundedButton):
                widget._dimmed = True
                widget.paint()
            elif isinstance(widget, tk.Canvas):
                for item in widget.find_all():
                    colors = {}
                    for opt in ("fill", "outline"):
                        try:
                            color = widget.itemcget(item, opt)
                            if color:
                                widget.itemconfigure(item, **{opt: dim_color(widget, color)})
                                colors[opt] = color
                        except tk.TclError:
                            pass
                    if colors:
                        self._dimmed_canvas_items.append((widget, item, colors))
            for child in widget.winfo_children():
                walk(child)
        for child in self.winfo_children():
            walk(child)

    def restore_background(self):
        for widget, item, colors in getattr(self, "_dimmed_canvas_items", []):
            if widget.winfo_exists() and widget.type(item):
                widget.itemconfigure(item, **colors)
        self._dimmed_canvas_items = []
        for widget, old in self._dimmed_widgets:
            if not widget.winfo_exists():
                continue
            widget.configure(**old)
            if isinstance(widget, RoundedButton):
                widget._dimmed = False
                widget.paint()
        self._dimmed_widgets.clear()

    def escape_popup(self, event=None):
        if getattr(self, "_resolution_panel", None) is not None:
            self.close_resolution()
            return "break"
        if self.popup is not None:
            self.close_popup()
            return "break"

    def close_popup(self):
        if self.popup is None:
            return
        self.popup.grab_release()
        self.popup.destroy()
        self.popup = None
        self._resolution_panel = None
        self.restore_background()
        self.refresh()
        self.focus_set()

    def open_popup(self, title, subtitle="", width=620, height=480, info=None):
        if self.popup is not None:
            self.close_popup()
        self.dim_background()
        outer = tk.Frame(self, bg=SURFACE, highlightthickness=1, highlightbackground=LINE,
                         padx=23, pady=18, takefocus=True)
        self.popup = outer
        outer.place(relx=.5, rely=.5, anchor="center",
                    width=min(width, self.winfo_width()-30), height=min(height, self.winfo_height()-30))
        outer.lift()
        header = tk.Frame(outer,bg=SURFACE)
        header.pack(fill="x")
        self.label(header,title,bg=SURFACE,size=18,weight="bold").pack(side="left")
        if info:
            self.info_button(header, info).pack(side="left", padx=7)
        PopupButton(header, "×", self.close_popup, compact=True).pack(side="right")
        if subtitle:
            self.label(outer,subtitle,bg=SURFACE,fg=MUTED,size=10,justify="left",
                       wraplength=width-48,anchor="w").pack(fill="x",pady=(4,12))
        body = tk.Frame(outer,bg=SURFACE)
        body.pack(fill="both",expand=True)
        outer.grab_set()
        outer.focus_set()
        return body

    def show_extras(self):
        body = self.open_popup("Optativas y electivas",
                               "Registrá las materias complementarias que ya aprobaste.",
                               700, 510, info=self.show_extra_resolution)

        # Tres contadores, con la misma paleta que Mi progreso.
        summary = tk.Frame(body, bg=BG, padx=12, pady=10)
        summary.pack(fill="x", pady=(0, 9))
        totals = []
        for title in ("Optativas", "Electivas", "Total"):
            cell = tk.Frame(summary, bg=BG)
            cell.pack(side="left", fill="x", expand=True)
            self.label(cell, title, bg=BG, fg=MUTED, size=10).pack()
            value = self.label(cell, bg=BG, fg=ORANGE, size=15, weight="bold")
            value.pack()
            totals.append(value)
        status = self.label(body, bg=SURFACE, fg=MUTED, size=10, anchor="w",
                            justify="left", wraplength=600)
        status.pack(fill="x", pady=(0, 9))

        # La sección fija de edición se mantiene accesible aunque haya muchas materias.
        footer = tk.Frame(body, bg=SURFACE)
        footer.pack(side="bottom", fill="x", pady=(8, 0))
        editor = tk.Frame(body, bg=SURFACE)
        editor.pack(side="bottom", fill="x")
        tk.Frame(editor, bg=LINE, height=1).pack(fill="x", pady=(6, 11))
        form_title = self.label(editor, "Agregar materia", bg=SURFACE, size=12, weight="bold")
        form_title.pack(anchor="w", pady=(0, 7))
        name, kind, credits = tk.StringVar(), tk.StringVar(value="Optativa"), tk.StringVar()
        form = tk.Frame(editor, bg=SURFACE)
        form.pack(fill="x")
        form.grid_columnconfigure(0, weight=1)

        def entry(column, label, var, width):
            cell = tk.Frame(form, bg=SURFACE)
            cell.grid(row=0, column=column, sticky="ew", padx=(0, 10) if column != 2 else 0)
            self.label(cell, label, bg=SURFACE, fg=MUTED, size=9).pack(anchor="w", pady=(0, 4))
            field = tk.Entry(cell, textvariable=var, width=width, bg=BG, fg=INK,
                             insertbackground=INK, relief="flat", bd=0, highlightthickness=1,
                             highlightbackground=LINE, highlightcolor=CORAL, font=(FONT, 10))
            field.pack(fill="x", ipady=7)
            return field

        name_entry = entry(0, "Nombre", name, 18)
        type_cell = tk.Frame(form, bg=SURFACE)
        type_cell.grid(row=0, column=1, sticky="ew", padx=(0, 10))
        self.label(type_cell, "Tipo", bg=SURFACE, fg=MUTED, size=9).pack(anchor="w", pady=(0, 4))
        type_group = tk.Frame(type_cell, bg=BG, highlightthickness=1, highlightbackground=LINE)
        type_group.pack(fill="x")
        for value in ("Optativa", "Electiva"):
            tk.Radiobutton(type_group, text=value, variable=kind, value=value, indicatoron=False,
                           bg=BG, fg=INK, selectcolor=BURGUNDY, activebackground=SOFT,
                           activeforeground=WHITE, font=(FONT, 9), bd=0, relief="flat",
                           highlightthickness=0, padx=8, pady=7, cursor="hand2").pack(side="left", expand=True, fill="x")
        credit_entry = entry(2, "Créditos", credits, 6)
        message = self.label(editor, bg=SURFACE, fg=CORAL, size=9, anchor="w",
                             justify="left", wraplength=610)
        message.pack(fill="x", pady=(5, 0))

        # Listado propio de tarjetas, independiente del tema nativo de Windows.
        list_area = tk.Frame(body, bg=SURFACE)
        list_area.pack(fill="both", expand=True)
        list_area.grid_columnconfigure(0, weight=1)
        list_area.grid_rowconfigure(0, weight=1)
        canvas = tk.Canvas(list_area, bg=SURFACE, bd=0, highlightthickness=0, width=1,
                           height=54, yscrollincrement=16)
        canvas.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(list_area, style="Facu.Vertical.TScrollbar", command=canvas.yview)
        scroll.grid(row=0, column=1, sticky="ns", padx=(5, 0))
        canvas.configure(yscrollcommand=scroll.set)
        cards = tk.Frame(canvas, bg=SURFACE)
        window = canvas.create_window((0, 0), anchor="nw", window=cards)
        names = []
        editing = None
        pending_delete = None

        def update_scroll(event=None):
            if not canvas.winfo_exists():
                return
            canvas.configure(scrollregion=(0, 0, canvas.winfo_width(), cards.winfo_reqheight()))
            needs_scroll = cards.winfo_reqheight() > canvas.winfo_height() + 1
            if needs_scroll:
                scroll.grid()
            else:
                scroll.grid_remove()
                canvas.yview_moveto(0)

        def fit_cards(event):
            canvas.itemconfigure(window, width=event.width)
            for label, row in names:
                if row.winfo_exists():
                    label.configure(wraplength=max(100, event.width - 250))
            update_scroll()

        canvas.bind("<Configure>", fit_cards)
        cards.bind("<Configure>", update_scroll)

        def wheel(event):
            if getattr(event, "num", None) == 4:
                amount = -1
            elif getattr(event, "num", None) == 5:
                amount = 1
            else:
                amount = -1 if event.delta > 0 else 1
            canvas.yview_scroll(amount * 3, "units")
            return "break"

        def enable_wheel(widget):
            for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                widget.bind(event, wheel, add="+")
            for child in widget.winfo_children():
                enable_wheel(child)

        enable_wheel(canvas)

        def reload():
            rows = self.store.extras()
            old_position = canvas.yview()[0]
            names.clear()
            for child in cards.winfo_children():
                child.destroy()
            if not rows:
                self.label(cards, "Todavía no agregaste materias.", bg=SURFACE, fg=MUTED,
                           size=10, anchor="w").pack(fill="x", pady=(8, 12))
            for i, n, t, c in rows:
                row = tk.Frame(cards, bg=BG, padx=10, pady=8, highlightthickness=1,
                               highlightbackground=ORANGE if editing == i else LINE)
                row.pack(fill="x", pady=(0, 5))
                row.grid_columnconfigure(0, weight=1)
                details = tk.Frame(row, bg=BG)
                details.grid(row=0, column=0, sticky="ew", padx=(0, 6))
                title = self.label(details, n, bg=BG, weight="bold", size=10,
                                   anchor="w", justify="left", wraplength=280)
                title.pack(fill="x")
                self.label(details, t, bg=BG, fg=MUTED, size=9, anchor="w").pack(fill="x", pady=(2, 0))
                names.append((title, row))
                self.label(row, f"+{c} cr.", bg=BG, fg=ORANGE, size=10, weight="bold").grid(row=0, column=1, padx=(0, 9))
                PopupButton(row, "Editar", lambda i=i, n=n, t=t, c=c: edit(i, n, t, c),
                            compact=True).grid(row=0, column=2, padx=(0, 5))
                PopupButton(row, "Confirmar" if pending_delete == i else "Eliminar",
                            lambda i=i, n=n: remove(i, n), danger=pending_delete == i,
                            compact=True).grid(row=0, column=3)
                enable_wheel(row)
            o, e = self.extra_totals()
            for label, value in zip(totals, (f"{o}/15 cr.", f"{e}/10 cr.", f"{o+e}/60 cr.")):
                label.configure(text=value)
            missing = extra_missing(o, e)
            status.configure(text=(f"Faltan {missing} créditos para cumplir los requisitos complementarios."
                                   if missing else "✓ Cumpliste los requisitos complementarios."),
                             fg=MUTED if missing else ORANGE)
            # Compacto cuando está vacío; el listado crece hasta el límite de la ventana.
            canvas.configure(height=min(200, max(45, 59 * len(rows))))
            body.update_idletasks()
            desired = self.popup.winfo_reqheight()
            self.popup.place_configure(height=min(max(382, desired), self.winfo_height()-30))
            body.update_idletasks()
            if names:
                fit_cards(type("Size", (), {"width": canvas.winfo_width()})())
            update_scroll()
            canvas.yview_moveto(old_position)

        def clear():
            nonlocal editing, pending_delete
            editing = pending_delete = None
            name.set("")
            credits.set("")
            kind.set("Optativa")
            form_title.configure(text="Agregar materia")
            save_button.set_caption("Agregar")
            cancel_button.pack_forget()
            message.configure(text="")

        def cancel():
            clear()
            reload()
            name_entry.focus_set()

        def save():
            try:
                c = int(credits.get())
                if not name.get().strip() or len(name.get().strip()) > 250 or c <= 0 or c > MAX_CREDITS or c + sum(v for i, _, _, v in self.store.extras() if i != editing) > MAX_CREDITS:
                    raise ValueError
            except ValueError:
                message.configure(text="Ingresá un nombre y créditos enteros positivos.")
                return
            try:
                with self.store.conn:
                    if editing is None:
                        self.store.conn.execute("INSERT INTO complementarias(nombre,tipo,creditos) VALUES (?,?,?)",
                                                (name.get().strip(), kind.get(), c))
                    else:
                        self.store.conn.execute("UPDATE complementarias SET nombre=?,tipo=?,creditos=? WHERE id=?",
                                                (name.get().strip(), kind.get(), c, editing))
            except sqlite3.Error:
                message.configure(text="No se pudo guardar la materia.")
                return
            clear()
            reload()
            name_entry.focus_set()

        def edit(i, n, t, c):
            nonlocal editing, pending_delete
            editing, pending_delete = i, None
            name.set(n)
            kind.set(t)
            credits.set(c)
            form_title.configure(text="Editar materia")
            save_button.set_caption("Guardar cambios")
            cancel_button.pack(side="left")
            message.configure(text="")
            reload()
            name_entry.focus_set()

        def remove(i, n):
            nonlocal pending_delete
            if pending_delete != i:
                pending_delete = i
                message.configure(text="¿Eliminar esta materia? Tocá Confirmar o Cancelar.")
                cancel_button.pack(side="left")
                reload()
                return
            try:
                with self.store.conn:
                    self.store.conn.execute("DELETE FROM complementarias WHERE id=?", (i,))
            except sqlite3.Error:
                message.configure(text="No se pudo eliminar la materia.")
                return
            if editing == i:
                clear()
            else:
                pending_delete = None
                message.configure(text="")
                if editing is None:
                    cancel_button.pack_forget()
            reload()

        save_button = PopupButton(footer, "Agregar", save, primary=True)
        save_button.pack(side="right")
        PopupButton(footer, "Cerrar", self.close_popup).pack(side="right", padx=(0, 8))
        cancel_button = PopupButton(footer, "Cancelar", cancel)
        for widget in (name_entry, credit_entry):
            widget.bind("<Return>", lambda e: save())
        reload()
        name_entry.focus_set()

    def show_manage_progress(self, notice=""):
        body = self.open_popup("Gestionar progreso",
                              "Exportá tu informe o trasladá tu avance a otro dispositivo.",
                              590, 430)
        status = self.label(body, notice, bg=SURFACE, fg=ORANGE, size=10,
                            anchor="w", justify="left", wraplength=510)

        def option(title, description, command, symbol):
            row = tk.Frame(body, bg=BG, padx=12, pady=9, highlightbackground=LINE, highlightthickness=1)
            row.pack(fill="x", pady=(0, 8))
            self.label(row, symbol, bg=BG, fg=ORANGE, size=17, weight="bold", width=2).pack(side="left", padx=(0, 7))
            PopupButton(row, "Abrir", command, compact=True).pack(side="right", padx=(7, 0))
            texts = tk.Frame(row, bg=BG)
            texts.pack(side="left", fill="x", expand=True)
            self.label(texts, title, bg=BG, size=11, weight="bold", anchor="w").pack(fill="x")
            self.label(texts, description, bg=BG, fg=MUTED, size=9, anchor="w",
                       justify="left", wraplength=365).pack(fill="x", pady=(3, 0))
            for widget in (row, texts, *texts.winfo_children()):
                widget.configure(cursor="hand2")
                widget.bind("<Button-1>", lambda e: command())

        def export_pdf():
            try:
                pdf = make_report(SUBJECTS, self.approved, self.store.extras(), IMAGES_DIR / "report-logo.jpg")
                name = filedialog.asksaveasfilename(parent=self, title="Guardar informe de MedCheck",
                         initialfile=f"MedCheck_informe_{datetime.now():%Y-%m-%d}.pdf",
                         defaultextension=".pdf", filetypes=[("Informe PDF", "*.pdf")])
                if name:
                    Path(name).write_bytes(pdf)
                    status.configure(text="✓ Informe PDF guardado.")
            except (OSError, ValueError, tk.TclError) as exc:
                status.configure(text=f"No se pudo generar el informe: {exc}")

        def export_backup():
            try:
                data = json.dumps(backup_data(self.approved, self.store.extras()),
                                  ensure_ascii=False, indent=2).encode("utf-8")
                read_backup(data, SUBJECTS)
                name = filedialog.asksaveasfilename(parent=self, title="Guardar copia de seguridad",
                         initialfile=f"MedCheck_respaldo_{datetime.now():%Y-%m-%d}.json",
                         defaultextension=".json", filetypes=[("Copia JSON", "*.json")])
                if name:
                    Path(name).write_bytes(data)
                    status.configure(text="✓ Copia de seguridad guardada.")
            except (OSError, ValueError, tk.TclError) as exc:
                status.configure(text=f"No se pudo exportar la copia: {exc}")

        def import_backup():
            try:
                name = filedialog.askopenfilename(parent=self, title="Elegir copia de MedCheck",
                                                 filetypes=[("Copia JSON", "*.json"), ("Todos los archivos", "*.*")])
                if not name:
                    return
                path = Path(name)
                if path.stat().st_size > MAX_BYTES:
                    raise ValueError("El archivo es demasiado grande.")
                with path.open("rb") as stream:
                    approved, extras = read_backup(stream.read(MAX_BYTES+1), SUBJECTS)
            except (OSError, ValueError, tk.TclError) as exc:
                status.configure(text=f"No se pudo leer la copia: {exc}")
                return
            self.confirm_progress_import(approved, extras)

        option("Exportar informe PDF", "Guardá, imprimí o compartí un resumen de la carrera.", export_pdf, "▤")
        option("Exportar copia de seguridad", "Guardá tus materias y créditos en un archivo JSON.", export_backup, "↓")
        option("Importar progreso", "Recuperá el registro desde una copia de MedCheck.", import_backup, "↑")
        self.label(body, "Tus datos permanecen en tu dispositivo. Para recuperar el avance, utilizá el JSON, no el PDF.",
                   bg=SURFACE, fg=MUTED, size=9, anchor="w", justify="left", wraplength=510).pack(fill="x", pady=(5, 0))
        status.pack(fill="x", pady=(5, 0))
        PopupButton(body, "Cerrar", self.close_popup).pack(side="right", pady=(3, 0))
        body.update_idletasks()
        self.popup.place_configure(height=min(max(430, self.popup.winfo_reqheight()), self.winfo_height()-30))

    def confirm_progress_import(self, approved, extras):
        body = self.open_popup("Importar progreso",
                              "Revisá la copia antes de reemplazar tu registro actual.", 590, 355)
        summary = tk.Frame(body, bg=BG, padx=13, pady=9)
        summary.pack(fill="x")
        rows = (("Materias aprobadas", f"{len(approved)} de {len(SUBJECTS)}"),
                ("Optativas y electivas", f"{len(extras)} materias · {sum(c for _,_,c in extras)} cr."),
                ("Registro actual", f"{len(self.approved)} aprobadas · {len(self.store.extras())} complementarias"))
        for label, value in rows:
            row = tk.Frame(summary, bg=BG)
            row.pack(fill="x", pady=5)
            self.label(row, label, bg=BG, fg=MUTED, size=10).pack(side="left")
            self.label(row, value, bg=BG, fg=ORANGE, size=10, weight="bold").pack(side="right")
        self.label(body, "Al confirmar, se reemplazará el progreso de este dispositivo.",
                   bg=SURFACE, fg=INK, size=10, weight="bold", justify="left",
                   wraplength=510, anchor="w").pack(fill="x", pady=(13, 4))
        self.label(body, "Si querés conservarlo, cancelá y exportá primero una copia de seguridad.",
                   bg=SURFACE, fg=MUTED, size=9, justify="left", wraplength=510,
                   anchor="w").pack(fill="x")
        status = self.label(body, bg=SURFACE, fg=CORAL, size=9, anchor="w", wraplength=510)
        status.pack(fill="x", pady=6)
        actions = tk.Frame(body, bg=SURFACE)
        actions.pack(fill="x", side="bottom")
        def apply():
            try:
                self.store.replace_progress(approved, extras)
            except (sqlite3.Error, ValueError, OverflowError):
                status.configure(text="No se pudo importar. Tu progreso no fue modificado.")
                return
            self.approved = set(approved)
            self.show_manage_progress("✓ Progreso importado correctamente.")
        PopupButton(actions, "Reemplazar progreso", apply, danger=True).pack(side="right")
        PopupButton(actions, "Cancelar", self.show_manage_progress).pack(side="right", padx=(0, 8))
        body.update_idletasks()
        self.popup.place_configure(height=min(max(355, self.popup.winfo_reqheight()), self.winfo_height()-30))

    def show_progress_info(self):
        self.dialog("Créditos de la carrera", "Así se calcula tu progreso total.", [
            "Materias obligatorias: 741 créditos\nOptativas y electivas: + 60 créditos\nTotal para el título: 801 créditos",
            "Las 25 materias obligatorias del plan aportan 741 créditos. Para obtener el título, se requieren también 60 créditos en materias optativas y electivas validadas por la Facultad.",
            "Dentro de esos 60 créditos, el mínimo es de 15 créditos en optativas y 10 créditos en electivas. Los restantes 35 se pueden distribuir entre ambas categorías."
        ], 430)

    def show_extra_resolution(self):
        if self.popup is None or getattr(self, "_resolution_panel", None) is not None:
            return
        self._resolution_focus = self.focus_get()
        panel = tk.Frame(self.popup,bg=SURFACE,padx=22,pady=18)
        self._resolution_panel = panel
        panel.place(relx=0,rely=0,relwidth=1,relheight=1)
        panel.lift()
        header = tk.Frame(panel,bg=SURFACE)
        header.pack(fill="x",pady=(0,12))
        self.label(header,"Resolución del Consejo",bg=SURFACE,size=18,weight="bold").pack(side="left")
        self.action(header,"✕",self.close_resolution,BG,MUTED).pack(side="right")
        self.action(panel,"Volver a optativas y electivas",self.close_resolution,BG,INK).pack(side="bottom",anchor="e",pady=(12,0))
        frame=tk.Frame(panel,bg=BG)
        frame.pack(fill="both",expand=True)
        text=tk.Text(frame,wrap="word",bg=BG,fg=INK,relief="flat",highlightthickness=0,
                     font=(FONT,11),padx=15,pady=14,spacing3=7)
        scroll=ttk.Scrollbar(frame,style="Facu.Vertical.TScrollbar",command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y")
        text.pack(side="left",fill="both",expand=True)
        text.insert("1.0","(Exp. Nº 071700-000890-13) - Visto la propuesta elevada por la Subcomisión de materias electivas/optativas de la CNPE, el Consejo resuelve aprobar que para obtener el Título de Doctor en Medicina, los estudiantes deben alcanzar un total de 60 créditos obtenidos en Materias Optativas y Electivas validadas por la Facultad de Medicina. Del total de 60 créditos, se requerirá obtener un mínimo de 15 créditos en Materias Optativas y un mínimo de 10 créditos en Materias Electivas.")
        text.tag_configure("minimum",foreground=ORANGE,underline=True,font=(FONT,11,"bold"))
        for phrase in ("un mínimo de 15 créditos en Materias Optativas", "un mínimo de 10 créditos en Materias Electivas"):
            start=text.search(phrase,"1.0",stopindex="end")
            if start:
                text.tag_add("minimum",start,f"{start}+{len(phrase)}c")
        text.configure(state="disabled")
        panel.grab_set()
        text.focus_set()

    def close_resolution(self):
        panel=getattr(self,"_resolution_panel",None)
        if panel is None:
            return
        panel.grab_release()
        panel.destroy()
        self._resolution_panel=None
        if self.popup is not None:
            self.popup.grab_set()
            focus=getattr(self,"_resolution_focus",None)
            if focus is not None and focus.winfo_exists():
                focus.focus_set()
            else:
                self.popup.focus_set()

    def draw_progress(self):
        c = self.progress
        c.delete("all")
        width = c.winfo_width()
        if width < 30:
            return
        left, right = 5, width - 5
        def x(credits):
            return left + (right - left) * credits / TOTAL_CREDITS
        c.create_rectangle(left, 13, right, 25, fill=LINE, outline="")
        earned = credit_sum(self.approved) + counted_extras(*self.extra_totals())
        if earned:
            c.create_rectangle(left, 13, x(earned), 25, fill=CORAL, outline="")
        for short, _, required in MILESTONES:
            threshold = TOTAL_CREDITS if short == "Título" else credit_sum(required)
            pos = x(threshold)
            anchor = "e" if threshold == TOTAL_CREDITS else "center"
            label_x = pos - 7 if short == "Internado" else pos
            c.create_line(pos, 6, pos, 32, fill=CORAL, width=1)
            c.create_oval(pos-3, 16, pos+3, 22, fill=CORAL, outline=WHITE)
            c.create_text(label_x, 42, text=short, anchor=anchor, fill=INK, font=(FONT, 9, "bold"))
            c.create_text(label_x, 57, text=f"{threshold} cr.", anchor=anchor, fill=MUTED, font=(FONT, 8))
        c.create_text(left, 42, text="0", anchor="w", fill=MUTED, font=(FONT, 8))

    def dialog(self, title, subtitle, paragraphs, max_height=480, confirm=None):
        body = self.open_popup(title,subtitle,590,max_height)
        footer = tk.Frame(body,bg=SURFACE); footer.pack(side="bottom",fill="x",pady=(12,0))
        self.action(footer,"Cancelar" if confirm else "Cerrar",self.close_popup,BG,INK).pack(side="right")
        if confirm:
            def accept():
                self.close_popup()
                confirm()
            self.action(footer,"Confirmar",accept).pack(side="right",padx=6)
        frame = tk.Frame(body,bg=SURFACE); frame.pack(fill="both",expand=True)
        text = tk.Text(frame,wrap="word",bg=BG,fg=INK,relief="flat",highlightthickness=0,
                       font=(FONT,11),padx=14,pady=12,spacing3=7)
        scroll=ttk.Scrollbar(frame,style="Facu.Vertical.TScrollbar",command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y"); text.pack(side="left",fill="both",expand=True)
        text.insert("1.0","\n\n".join(paragraphs))
        text.configure(state="disabled")
        return body

    def show_requirements(self, subject):
        body = self.open_popup("Previaturas",subject.name,620,500)
        mandatory, alternatives = missing_requirements(subject,self.approved)
        self.label(body,f"{len(subject.all_of)-len(mandatory)}/{len(subject.all_of)} obligatorias cumplidas",
                   bg=SURFACE,fg=ORANGE,size=11,weight="bold").pack(anchor="w",pady=(0,8))
        self.action(body,"Cerrar",self.close_popup,BG,INK).pack(side="bottom",anchor="e",pady=(12,0))
        box=tk.Frame(body,bg=BG); box.pack(fill="both",expand=True)
        text=tk.Text(box,bg=BG,fg=INK,wrap="word",font=self.font_normal,relief="flat",bd=0,
                     highlightthickness=0,padx=14,pady=12,spacing3=8)
        scroll=ttk.Scrollbar(box,style="Facu.Vertical.TScrollbar",command=text.yview)
        scroll.pack(side="right",fill="y"); text.pack(side="left",fill="both",expand=True)
        text.configure(yscrollcommand=scroll.set)
        text.tag_configure("heading",foreground=ORANGE,font=(FONT,11,"bold"),spacing1=8)
        text.tag_configure("done",foreground=MUTED,font=self.font_done)
        text.tag_configure("pending",foreground=INK,font=self.font_normal)
        def section(title,ids):
            if not ids: return
            text.insert("end",title+"\n","heading")
            for i in ids:
                done=i in self.approved
                text.insert("end",("✓  " if done else "○  ")+BY_ID[i].name+"\n","done" if done else "pending")
        section("Todas estas materias",subject.all_of)
        section("Al menos una de estas · "+("pendiente" if alternatives else "cumplida"),subject.any_of)
        if subject.note: text.insert("end","\n"+subject.note)
        text.configure(state="disabled")

    def show_info(self):
        self.dialog("Información", f"MedCheck · Versión {VERSION}", [
            "Una aplicación personal creada para llevar un registro del avance en la carrera de Medicina de la Udelar. – by Provi –",
            "Aprobá una materia con su botón. Las materias bloqueadas muestran sus previaturas al tocarlas. "
            "Si destachás una materia de la que dependen otras aprobaciones, la app te pide confirmación antes de quitarlas.",
            "Tu progreso se guarda automáticamente y sin conexión en el archivo progreso.sqlite3, dentro de la carpeta MedCheck. "
            "Para exportar o recuperar una copia JSON compatible con la versión web, o generar un informe PDF, abrí Gestionar progreso. No se envían datos a internet.",
            "Fuente oficial de las 25 unidades curriculares (2026)\n"
            "https://www.fmed.edu.uy/gestion/bedelia/dr-en-medicina/sistema-de-previaturas",
            "La barra principal incluye 741 créditos obligatorios y hasta 60 complementarios (801 en total). Se mantienen los mínimos de 15 optativos y 10 electivos; los excedentes no inflan el porcentaje. No se incluyen equivalencias de planes anteriores. Consultá con Bedelía para confirmar tu habilitación.",
            "Sin fines de lucro. Código editable en Visual Studio Code."
        ])

    def show_updates(self):
        self.dialog("Actualizaciones", "Historial de versiones", [
            f"Versión {VERSION} · {RELEASE_DATE}\nExportación de informes PDF, copias JSON e importación compatible entre la web y Python.",
            "Versión 1.8.4 · 28/12/2026\nNuevo menú de optativas y electivas en Python: tarjetas oscuras, acciones por materia y fondo sin trama.",
            "Versión 1.8.3 · 28/12/2026\nCorrección de iconos y actualización de estilos en la versión web.",
            "Versión 1.8.2 · 28/12/2026\nInformación sobre los 801 créditos y resolución de optativas y electivas con mínimos resaltados.",
            "Versión 1.8.1 · 28/12/2026\nNombres completos de años y semestres.",
            "Versión 1.8.0 · 28/12/2026\nProgreso total de 801 créditos, listado de optativas y electivas, edición y popups integrados con fondo oscurecido.",
            "Versión 1.7.1 · 28/12/2026\nPopup integrado para registrar optativas y electivas.",
            "Versión 1.7.0 · 28/12/2026\nRegistro de optativas y electivas con control de mínimos y guardado local.",
            "Versión 1.6.3 · 28/12/2026\nEliminación del marco exterior claro de Windows.",
            "Versión 1.6.2 · 28/12/2026\nControles sin recuadros y ajuste del borde superior de Windows.",
            "Versión 1.6.1 · 28/12/2026\n"
            "Cabecera oscura integrada, controles dibujados y corrección del marco nativo de Windows.",
            "Versión 1.6.0 · 28/12/2026\n"
            "Cabecera integrada con controles propios para minimizar, maximizar, restaurar y cerrar.",
            "Versión 1.5.1 · 28/12/2026\n"
            "Al anclar MedCheck, Windows recibe el nombre, el icono y la ruta de la aplicación.",
            "Versión 1.5.0 · 28/12/2026\n"
            "Barra de desplazamiento oscura con control redondeado y resaltado coral.",
            "Versión 1.4.3 · 28/12/2026\n"
            "Icono de Windows con mayor contraste y trazos adaptados a tamaños pequeños.",
            "Versión 1.4.2 · 28/12/2026\n"
            "Icono de MedCheck en Windows para la ventana, la barra de tareas y el acceso directo.",
            "Versión 1.4.1 · 28/12/2026\n"
            "El logo y los botones se cargan desde la carpeta imagenes.",
            "Versión 1.4.0 · 28/12/2026\n"
            "Botones con imágenes PNG integradas y texto adaptable a la escala de Windows.",
            "Versión 1.3.1 · 28/12/2026\n"
            "Suavizado de los bordes redondeados de los botones.",
            "Versión 1.3.0 · 28/12/2026\n"
            "Tipografía Bahnschrift y botones redondeados con foco visible para el teclado.",
            "Versión 1.2.0 · 28/12/2026\n"
            "Fondo oscuro de la paleta original y tarjetas de menor contraste. Acentos coral para el progreso y las acciones.",
            "Versión 1.1.2 · 28/12/2026\n"
            "Fondo vino de la paleta original, paneles rosados y texto claro sobre el fondo oscuro.",
            "Versión 1.1.1 · 28/12/2026\n"
            "Fondo gris cálido y paneles menos brillantes. Mejor contraste en las materias bloqueadas.",
            "Versión 1.1.0 · 28/12/2026\n"
            "Actualizamos materias y créditos según Bedelía 2026. Corregimos las previas de Metodología Científica 1 y de Ginecología y Neonatología. Se conservan las aprobaciones guardadas.",
            "Versión 1.0.0 · 28/12/2026\nPrimera versión.",
            "• Plan completo de Medicina, organizado por año y semestre.\n"
            "• Estados de materias: aprobada, habilitada y bloqueada.\n"
            "• Previaturas consultables y desbloqueo automático.\n"
            "• Barra única de créditos con tres puntos de referencia.\n"
            "• Guardado local automático mediante SQLite.\n"
            "• Diseño claro y logo integrado en un único archivo Python."
        ], 460)

    def set_windows_icons(self):
        # Tk puede asignar el mismo tamaño a ambos iconos de la ventana.
        import ctypes as ct
        user = ct.windll.user32
        user.LoadImageW.restype = ct.c_void_p
        hwnd = ct.c_void_p(int(self.frame(), 0))
        windows_taskbar(hwnd)
        path = str(IMAGES_DIR / "MedCheck.ico")
        for role, metric in ((0, 49), (1, 11)):  # SM_CXSMICON, SM_CXICON
            size = user.GetSystemMetrics(metric)
            icon = user.LoadImageW(None, path, 1, size, size, 0x10)
            if icon:
                handle = ct.c_void_p(icon)
                user.SendMessageW(hwnd, 0x80, role, handle)  # WM_SETICON
                self.icon_handles.append(handle)

    def close_app(self):
        if sys.platform == "win32":
            import ctypes
            windows_taskbar(ctypes.c_void_p(int(self.frame(), 0)), clear=True)
        self.store.close()
        self.destroy()
        if self.icon_handles:
            import ctypes
            for handle in self.icon_handles:
                ctypes.windll.user32.DestroyIcon(handle)


def main():
    if sys.platform == "win32":
        import ctypes
        # Identidad propia para que Windows no agrupe la ventana con Python.
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(WINDOWS_APP_ID)
    try:
        app = MedCheck()
    except (sqlite3.Error, OSError) as exc:
        print(f"MedCheck: no se pudo abrir el progreso local. No se borraron datos. {exc}", file=sys.stderr)
        return 1
    if sys.platform == "win32":
        app.after_idle(app.set_windows_icons)
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


