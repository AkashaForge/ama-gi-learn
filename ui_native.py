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
    inter_reg = FONTS_DIR / "Inter-Regular.ttf"
    inter_bold = FONTS_DIR / "Inter-Bold.ttf"
    mono_med = FONTS_DIR / "JetBrainsMono-Medium.ttf"

    if inter_reg.exists() and inter_bold.exists():
        LabelBase.register(name="UI", fn_regular=str(inter_reg), fn_bold=str(inter_bold))
        ui_font = "UI"
    else:
        ui_font = "DejaVuSans"

    if mono_med.exists():
        LabelBase.register(name="MathMono", fn_regular=str(mono_med), fn_bold=str(mono_med))
        math_font = "MathMono"
    else:
        math_font = ui_font

    return ui_font, math_font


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
    s = s.replace("*", "·").replace("pi", "π").replace("sqrt(", "√(")
    return s.replace("-", "−").replace("/", "÷")


def raw_math(expr):
    s = expr.replace("²", "**2").replace("³", "**3")
    s = s.replace("·", "*").replace("×", "*").replace("÷", "/")
    s = s.replace("−", "-").replace("π", "pi").replace("√(", "sqrt(")
    return s


class VectorIcon(Widget):
    """Minimal SF-style monochrome vector glyph drawn on canvas."""

    def __init__(self, icon_name, color, bg_color=(0, 0, 0, 1), icon_size=16, **kwargs):
        super().__init__(**kwargs)
        self.icon_name = icon_name
        self.color = color
        self.bg_color = bg_color
        self.icon_size = dp(icon_size)
        self.size_hint = (None, None)
        self.size = (dp(icon_size + 4), dp(icon_size + 4))
        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *_):
        self.canvas.clear()
        cx, cy = self.center_x, self.center_y
        r = self.icon_size * 0.44
        with self.canvas:
            Color(*self.color)
            if self.icon_name == "sun":
                core = r * 0.56
                Ellipse(pos=(cx - core, cy - core), size=(core * 2, core * 2))
                for i in range(8):
                    ang = i * math.pi / 4.0
                    Line(
                        points=[
                            cx + math.cos(ang) * (r * 0.78),
                            cy + math.sin(ang) * (r * 0.78),
                            cx + math.cos(ang) * (r * 1.08),
                            cy + math.sin(ang) * (r * 1.08),
                        ],
                        width=dp(1.4),
                        cap="round",
                    )
            elif self.icon_name == "moon":
                Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2))
                Color(*self.bg_color)
                cut = r * 0.86
                Ellipse(pos=(cx - cut + r * 0.42, cy - cut + r * 0.34), size=(cut * 2, cut * 2))
            elif self.icon_name == "bolt":
                pts = [
                    cx + r * 0.14, cy + r * 1.05,
                    cx - r * 0.52, cy - r * 0.04,
                    cx + r * 0.04, cy - r * 0.04,
                    cx - r * 0.14, cy - r * 1.05,
                    cx + r * 0.52, cy + r * 0.04,
                    cx - r * 0.04, cy + r * 0.04,
                    cx + r * 0.14, cy + r * 1.05,
                ]
                Line(points=pts, width=dp(1.45), joint="miter")
            elif self.icon_name == "trophy":
                Line(
                    points=[
                        cx - r * 0.65, cy + r * 0.85,
                        cx + r * 0.65, cy + r * 0.85,
                        cx + r * 0.45, cy - r * 0.05,
                        cx - r * 0.45, cy - r * 0.05,
                        cx - r * 0.65, cy + r * 0.85,
                    ],
                    width=dp(1.4),
                )
                Line(points=[cx, cy - r * 0.05, cx, cy - r * 0.75], width=dp(1.4))
                Line(points=[cx - r * 0.45, cy - r * 0.75, cx + r * 0.45, cy - r * 0.75], width=dp(1.5), cap="round")
class TapButton(Button):
    """Borderless tactile button with smooth press flash."""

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
        **kwargs
    ):
        super().__init__(**kwargs)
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
        }
        self._bg_idle, self._bg_down, fg = tones.get(tone, tones["key"])
        self.color = fg

        with self.canvas.before:
            self._bg_c = Color(*self._bg_idle)
            self._bg_r = RoundedRectangle(radius=[self.radius], segments=32)

        self.bind(pos=self._redraw, size=self._redraw, state=self._on_state)

    def _on_state(self, _inst, value):
        target = self._bg_down if value == "down" else self._bg_idle
        dur = 0.04 if value == "down" else 0.15
        Animation.cancel_all(self._bg_c)
        Animation(rgba=target, duration=dur).start(self._bg_c)

    def _redraw(self, *_):
        self.text_size = (max(dp(1), self.width - self.pad_x * 2), None)
        self._bg_r.pos = self.pos
        self._bg_r.size = self.size


class IconPill(TapButton):
    """Compact pill button with a crisp vector icon and right-aligned text."""

    def __init__(self, theme, icon_name, count_text="", button_height=36, **kwargs):
        has_text = bool(count_text.strip())
        super().__init__(
            theme,
            tone="group",
            font_name=FONT_UI,
            font_size=13,
            bold=True,
            button_height=button_height,
            radius=18,
            halign="right" if has_text else "center",
            pad_x=12 if has_text else 0,
            **kwargs
        )
        self.text = count_text
        self.icon = VectorIcon(icon_name=icon_name, color=theme["ink"], bg_color=theme["group"], icon_size=15)
        self.add_widget(self.icon)
        self.bind(pos=self._place_icon, size=self._place_icon)

    def _place_icon(self, *_):
        if self.text.strip():
            self.icon.center = (self.x + dp(18), self.center_y)
        else:
            self.icon.center = self.center


class GroupedSection(BoxLayout):
    """iOS-style grouped container with flat rows and inset hairline dividers."""

    def __init__(self, theme, radius=14, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, **kwargs)
        self.theme = theme
        self.radius = dp(radius)
        self._rows = []
        with self.canvas.before:
            self._bg_c = Color(*theme["group"])
            self._bg_r = RoundedRectangle(radius=[self.radius], segments=32)
        self.bind(pos=self._sync, size=self._sync, minimum_height=self._update_h)

    def _update_h(self, *_):
        self.height = self.minimum_height

    def add_row(self, title, detail="", on_release=None, dimmed=False):
        row_btn = TapButton(
            self.theme,
            tone="group",
            font_name=FONT_UI,
            font_size=15,
            button_height=50,
            radius=0,
            halign="left",
            pad_x=16,
            text=title,
            on_release=on_release,
        )
        row_btn._bg_idle = (0, 0, 0, 0)
        row_btn._bg_c.rgba = (0, 0, 0, 0)
        if dimmed:
            row_btn.color = self.theme["muted"]
        if detail:
            det = Label(
                text=detail,
                font_name=FONT_UI,
                font_size=sp(14),
                color=self.theme["muted"],
                halign="right",
                valign="middle",
            )
            det.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
            row_btn.add_widget(det)
            row_btn.bind(
                pos=lambda i, _: setattr(det, "pos", (i.x + dp(16), i.y)),
                size=lambda i, _: setattr(det, "size", (max(dp(1), i.width - dp(32)), i.height)),
            )
        self._rows.append(row_btn)
        self.add_widget(row_btn)
        self._sync()

    def _sync(self, *_):
        self._bg_r.pos = self.pos
        self._bg_r.size = self.size
        self.canvas.after.clear()
        with self.canvas.after:
            Color(*self.theme["sep"])
            for row in self._rows[:-1]:
                Line(points=[row.x + dp(16), row.y, row.right - dp(16), row.y], width=dp(0.8))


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
