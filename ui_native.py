import math
import re
from pathlib import Path

from kivy.animation import Animation
from kivy.core.text import LabelBase
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.widget import Widget

BASE_DIR = Path(__file__).resolve().parent
FONTS_DIR = BASE_DIR / "fonts"


def register_fonts():
    ir, ib = FONTS_DIR / "Inter-Regular.ttf", FONTS_DIR / "Inter-Bold.ttf"
    mm = FONTS_DIR / "JetBrainsMono-Medium.ttf"
    if ir.exists() and ib.exists():
        LabelBase.register(name="UI", fn_regular=str(ir), fn_bold=str(ib))
        ui = "UI"
    else:
        ui = "DejaVuSans"
    if mm.exists():
        LabelBase.register(name="MathMono", fn_regular=str(mm), fn_bold=str(mm))
        mono = "MathMono"
    else:
        mono = ui
    return ui, mono


FONT_UI, FONT_MATH = register_fonts()

THEMES = {
    "dark": {
        "bg": (0.0, 0.0, 0.0, 1.0),
        "group": (0.110, 0.110, 0.118, 1.0),
        "key": (0.173, 0.173, 0.180, 1.0),
        "key_func": (0.110, 0.110, 0.118, 1.0),
        "key_down": (0.282, 0.282, 0.290, 1.0),
        "sep": (0.220, 0.220, 0.227, 1.0),
        "ink": (1.0, 1.0, 1.0, 1.0),
        "muted": (0.557, 0.557, 0.576, 1.0),
        "primary": (1.0, 1.0, 1.0, 1.0),
        "primary_down": (0.82, 0.82, 0.84, 1.0),
        "primary_fg": (0.0, 0.0, 0.0, 1.0),
        "ok_bg": (0.188, 0.820, 0.345, 0.22),
        "ok_fg": (0.188, 0.820, 0.345, 1.0),
        "err_bg": (1.0, 0.271, 0.227, 0.22),
        "err_fg": (1.0, 0.271, 0.227, 1.0),
    },
    "light": {
        "bg": (0.949, 0.949, 0.969, 1.0),
        "group": (1.0, 1.0, 1.0, 1.0),
        "key": (1.0, 1.0, 1.0, 1.0),
        "key_func": (0.898, 0.898, 0.918, 1.0),
        "key_down": (0.820, 0.820, 0.839, 1.0),
        "sep": (0.898, 0.898, 0.918, 1.0),
        "ink": (0.0, 0.0, 0.0, 1.0),
        "muted": (0.424, 0.424, 0.439, 1.0),
        "primary": (0.0, 0.0, 0.0, 1.0),
        "primary_down": (0.22, 0.22, 0.24, 1.0),
        "primary_fg": (1.0, 1.0, 1.0, 1.0),
        "ok_bg": (0.157, 0.804, 0.255, 0.18),
        "ok_fg": (0.11, 0.62, 0.22, 1.0),
        "err_bg": (1.0, 0.231, 0.188, 0.18),
        "err_fg": (0.84, 0.16, 0.13, 1.0),
    },
}

ACHIEVEMENTS = [
    ("first_step", "Первый шаг", "Решить 1 формулу без подсказки"),
    ("clean_10", "Без права на ошибку", "Пройти сет из 10 формул чисто"),
    ("sprinter", "Спринтер", "Пройти сет из 10 быстрее 90 сек"),
    ("streak_15", "Серия 15", "15 правильных ответов подряд"),
    ("half_way", "Половина пути", "Освоить 50% всех формул"),
    ("master_all", "Магистр тригонометрии", "Освоить все 100% формул"),
    ("section_pro", "Мастер раздела", "Закрыть полностью любой раздел"),
    ("night_owl", "Ночной режим", "Решить 10 формул в тёмной теме"),
]


def pretty_math(expr):
    s = expr.replace("**2", "²").replace("**3", "³")
    s = re.sub(r"\*\*(\d+)", r"^\1", s)
    return s.replace("*", "·").replace("pi", "π").replace("sqrt(", "√(").replace("-", "−").replace("/", "÷")


def raw_math(expr):
    return expr.replace("²", "**2").replace("³", "**3").replace("·", "*").replace("×", "*").replace("÷", "/").replace("−", "-").replace("π", "pi").replace("√(", "sqrt(")
class TapButton(Button):
    """Borderless tactile button with optional vector icon drawn directly on canvas."""

    def __init__(
        self,
        theme,
        tone="key",
        font_name=FONT_UI,
        font_size=15,
        bold=False,
        button_height=50,
        radius=12,
        halign="center",
        pad_x=12,
        icon=None,
        **kwargs
    ):
        super().__init__(**kwargs)
        self.theme = theme
        self.icon_name = icon
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.font_name = font_name
        self.font_size = sp(font_size)
        self.bold = bold
        self.size_hint_y = None
        self.height = dp(button_height)
        self.halign = halign
        self.valign = "middle"
        self.pad_x = dp(pad_x)
        self.radius = dp(radius)

        tones = {
            "primary": (theme["primary"], theme["primary_down"], theme["primary_fg"]),
            "group": (theme["group"], theme["key_down"], theme["ink"]),
            "func": (theme["key_func"], theme["key_down"], theme["ink"]),
            "key": (theme["key"], theme["key_down"], theme["ink"]),
            "clear": ((0, 0, 0, 0), theme["key_down"], theme["ink"]),
        }
        self._bg_idle, self._bg_down, fg = tones.get(tone, tones["key"])
        self.color = fg

        with self.canvas.before:
            self._bg_c = Color(*self._bg_idle)
            self._bg_r = RoundedRectangle(radius=[self.radius], segments=28)

        self.bind(pos=self._redraw, size=self._redraw, state=self._on_state)

    def _on_state(self, _inst, value):
        target = self._bg_down if value == "down" else self._bg_idle
        Animation.cancel_all(self._bg_c)
        Animation(rgba=target, duration=0.04 if value == "down" else 0.14).start(self._bg_c)

    def _redraw(self, *_):
        self.text_size = (max(dp(1), self.width - self.pad_x * 2), None)
        self._bg_r.pos = self.pos
        self._bg_r.size = self.size
        self.canvas.after.clear()
        if self.icon_name and self.width > dp(10):
            self._draw_icon()

    def _draw_icon(self):
        cx = (self.x + dp(17)) if self.text.strip() else self.center_x
        cy = self.center_y
        r = dp(6.8)
        with self.canvas.after:
            Color(*self.theme["ink"])
            if self.icon_name == "sun":
                Ellipse(pos=(cx - r * 0.55, cy - r * 0.55), size=(r * 1.1, r * 1.1))
                for i in range(8):
                    a = i * math.pi / 4.0
                    Line(points=[cx + math.cos(a) * r * 0.78, cy + math.sin(a) * r * 0.78, cx + math.cos(a) * r * 1.08, cy + math.sin(a) * r * 1.08], width=dp(1.4), cap="round")
            elif self.icon_name == "moon":
                Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2))
                Color(*self.theme["group"])
                c = r * 0.86
                Ellipse(pos=(cx - c + r * 0.42, cy - c + r * 0.34), size=(c * 2, c * 2))
            elif self.icon_name == "bolt":
                Line(points=[cx + r * 0.14, cy + r * 1.05, cx - r * 0.52, cy - r * 0.04, cx + r * 0.04, cy - r * 0.04, cx - r * 0.14, cy - r * 1.05, cx + r * 0.52, cy + r * 0.04, cx - r * 0.04, cy + r * 0.04, cx + r * 0.14, cy + r * 1.05], width=dp(1.45), joint="miter")
            elif self.icon_name == "trophy":
                Line(points=[cx - r * 0.65, cy + r * 0.85, cx + r * 0.65, cy + r * 0.85, cx + r * 0.45, cy - r * 0.05, cx - r * 0.45, cy - r * 0.05, cx - r * 0.65, cy + r * 0.85], width=dp(1.4))
                Line(points=[cx, cy - r * 0.05, cx, cy - r * 0.75], width=dp(1.4))
                Line(points=[cx - r * 0.45, cy - r * 0.75, cx + r * 0.45, cy - r * 0.75], width=dp(1.5), cap="round")


class IconPill(TapButton):
    def __init__(self, theme, icon_name, count_text="", button_height=36, **kwargs):
        has_text = bool(count_text.strip())
        super().__init__(theme, tone="group", font_size=13, bold=True, button_height=button_height, radius=18, halign="right" if has_text else "center", pad_x=12 if has_text else 0, icon=icon_name, text=count_text, **kwargs)
class GroupedSection(BoxLayout):
    """iOS-style grouped list with clean inset dividers attached to each row."""

    def __init__(self, theme, radius=14, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, **kwargs)
        self.theme = theme
        self.radius = dp(radius)
        self._rows = []
        with self.canvas.before:
            Color(*theme["group"])
            self._bg_r = RoundedRectangle(radius=[self.radius], segments=28)
        self.bind(pos=self._sync, size=self._sync, minimum_height=self._update_h)

    def _update_h(self, *_):
        self.height = self.minimum_height

    def add_row(self, title, detail="", on_release=None, dimmed=False):
        row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(50), padding=[dp(16), 0, dp(16), 0])
        btn = TapButton(
            self.theme, tone="clear", font_size=15, button_height=50, radius=0,
            halign="left", pad_x=0, text=title, on_release=on_release
        )
        if dimmed:
            btn.color = self.theme["muted"]
        row.add_widget(btn)

        if detail:
            det = Label(
                text=detail, font_name=FONT_UI, font_size=sp(14),
                color=self.theme["muted"], halign="right", valign="middle",
                size_hint_x=None, width=dp(56)
            )
            det.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
            row.add_widget(det)

        self._rows.append(row)
        self.add_widget(row)
        self._redraw_dividers()

    def _redraw_dividers(self, *_):
        for idx, row in enumerate(self._rows):
            row.canvas.after.clear()
            if idx < len(self._rows) - 1:
                with row.canvas.after:
                    Color(*self.theme["sep"])
                    Line(points=[row.x + dp(16), row.y, row.right - dp(16), row.y], width=dp(0.8))

    def _sync(self, *_):
        self._bg_r.pos = self.pos
        self._bg_r.size = self.size
        self._redraw_dividers()


class ThinProgress(Widget):
    def __init__(self, theme, ratio=0.0, **kwargs):
        super().__init__(**kwargs)
        self.size_hint_y = None
        self.height = dp(5)
        self.ratio = max(0.0, min(1.0, ratio))
        with self.canvas:
            Color(*theme["sep"])
            self._track = RoundedRectangle(radius=[dp(2.5)])
            Color(*theme["ok_fg"])
            self._fill = RoundedRectangle(radius=[dp(2.5)])
        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *_):
        self._track.pos = self.pos
        self._track.size = self.size
        self._fill.pos = self.pos
        self._fill.size = (self.width * self.ratio, self.height)
