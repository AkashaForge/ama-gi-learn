import math
import re
from pathlib import Path

from kivy.animation import Animation
from kivy.core.text import LabelBase
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.widget import Widget

FONTS_DIR = Path(__file__).resolve().parent / "fonts"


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
        "card": (0.110, 0.110, 0.118, 1.0),
        "key": (0.173, 0.173, 0.180, 1.0),
        "key_func": (0.110, 0.110, 0.118, 1.0),
        "down": (0.285, 0.285, 0.300, 1.0),
        "track": (0.20, 0.20, 0.22, 1.0),
        "ink": (1.0, 1.0, 1.0, 1.0),
        "muted": (0.56, 0.56, 0.59, 1.0),
        "primary": (1.0, 1.0, 1.0, 1.0),
        "primary_down": (0.80, 0.80, 0.84, 1.0),
        "primary_fg": (0.0, 0.0, 0.0, 1.0),
        "ok_bg": (0.188, 0.820, 0.345, 0.22),
        "ok_fg": (0.188, 0.820, 0.345, 1.0),
        "err_bg": (1.0, 0.271, 0.227, 0.22),
        "err_fg": (1.0, 0.271, 0.227, 1.0),
    },
    "light": {
        "bg": (0.949, 0.949, 0.969, 1.0),
        "card": (1.0, 1.0, 1.0, 1.0),
        "key": (1.0, 1.0, 1.0, 1.0),
        "key_func": (0.898, 0.898, 0.918, 1.0),
        "down": (0.820, 0.820, 0.845, 1.0),
        "track": (0.86, 0.86, 0.89, 1.0),
        "ink": (0.0, 0.0, 0.0, 1.0),
        "muted": (0.43, 0.43, 0.46, 1.0),
        "primary": (0.0, 0.0, 0.0, 1.0),
        "primary_down": (0.24, 0.24, 0.27, 1.0),
        "primary_fg": (1.0, 1.0, 1.0, 1.0),
        "ok_bg": (0.157, 0.804, 0.255, 0.18),
        "ok_fg": (0.10, 0.62, 0.22, 1.0),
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
    """Кнопка только на canvas.before: без полос, без вложенных виджетов и с плавным нажатием."""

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
        pad_x=14,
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
            "card": (theme["card"], theme["down"], theme["ink"]),
            "func": (theme["key_func"], theme["down"], theme["ink"]),
            "key": (theme["key"], theme["down"], theme["ink"]),
            "ghost": ((0, 0, 0, 0), theme["down"], theme["muted"]),
        }
        self._bg_idle, self._bg_down, fg = tones.get(tone, tones["key"])
        self.color = fg

        with self.canvas.before:
            self._bg_c = Color(*self._bg_idle)
            self._bg_r = RoundedRectangle(radius=[self.radius], segments=24)

        self.bind(pos=self._redraw, size=self._redraw, state=self._on_state)

    def _on_state(self, _inst, value):
        target = self._bg_down if value == "down" else self._bg_idle
        Animation.cancel_all(self._bg_c)
        Animation(rgba=target, duration=0.05 if value == "down" else 0.16).start(self._bg_c)

    def _redraw(self, *_):
        self.text_size = (max(dp(1), self.width - self.pad_x * 2), None)
        self._bg_r.pos = self.pos
        self._bg_r.size = self.size


class GlyphBox(Widget):
    """Изолированный векторный значок (bolt, trophy, sun, moon) со своим canvas."""

    def __init__(self, glyph, color, cutout_color=(0, 0, 0, 1), size_dp=16, **kwargs):
        super().__init__(**kwargs)
        self.glyph = glyph
        self.color = color
        self.cutout = cutout_color
        self.gsize = dp(size_dp)
        self.size_hint = (None, None)
        self.size = (dp(size_dp + 4), dp(size_dp + 4))
        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *_):
        self.canvas.clear()
        cx, cy = self.center_x, self.center_y
        r = self.gsize * 0.44
        with self.canvas:
            Color(*self.color)
            if self.glyph == "sun":
                Ellipse(pos=(cx - r * 0.55, cy - r * 0.55), size=(r * 1.1, r * 1.1))
                for i in range(8):
                    a = i * math.pi / 4.0
                    Line(points=[cx + math.cos(a) * r * 0.78, cy + math.sin(a) * r * 0.78, cx + math.cos(a) * r * 1.08, cy + math.sin(a) * r * 1.08], width=dp(1.4), cap="round")
            elif self.glyph == "moon":
                Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2))
                Color(*self.cutout)
                c = r * 0.85
                Ellipse(pos=(cx - c + r * 0.42, cy - c + r * 0.34), size=(c * 2, c * 2))
            elif self.glyph == "bolt":
                Line(points=[cx + r * 0.14, cy + r, cx - r * 0.5, cy - r * 0.05, cx + r * 0.05, cy - r * 0.05, cx - r * 0.14, cy - r, cx + r * 0.5, cy + r * 0.05, cx - r * 0.05, cy + r * 0.05, cx + r * 0.14, cy + r], width=dp(1.45), joint="miter")
            elif self.glyph == "trophy":
                Line(points=[cx - r * 0.65, cy + r * 0.85, cx + r * 0.65, cy + r * 0.85, cx + r * 0.45, cy - r * 0.05, cx - r * 0.45, cy - r * 0.05, cx - r * 0.65, cy + r * 0.85], width=dp(1.4))
                Line(points=[cx, cy - r * 0.05, cx, cy - r * 0.75], width=dp(1.4))
                Line(points=[cx - r * 0.45, cy - r * 0.75, cx + r * 0.45, cy - r * 0.75], width=dp(1.5), cap="round")
class HeaderPill(ButtonBehavior, BoxLayout):
    """Кликабельная капсула шапки: иконка и текст лежат рядом в BoxLayout без наложений."""

    def __init__(self, theme, glyph, text="", width_dp=64, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint=(None, None),
            size=(dp(width_dp), dp(36)),
            padding=[dp(10), 0, dp(10), 0],
            spacing=dp(4),
            **kwargs
        )
        self._idle = theme["card"]
        self._down = theme["down"]
        with self.canvas.before:
            self._bg_c = Color(*self._idle)
            self._bg_r = RoundedRectangle(radius=[dp(18)], segments=24)
        self.bind(pos=self._sync, size=self._sync, state=self._on_state)

        holder = BoxLayout(size_hint=(None, 1), width=dp(18))
        icon = GlyphBox(glyph, theme["ink"], theme["card"], size_dp=15, pos_hint={"center_y": 0.5})
        holder.add_widget(icon)
        self.add_widget(holder)

        if text:
            lbl = Label(text=text, font_name=FONT_UI, font_size=sp(13), bold=True, color=theme["ink"], halign="center", valign="middle")
            lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
            self.add_widget(lbl)

    def _on_state(self, _inst, value):
        self._bg_c.rgba = self._down if value == "down" else self._idle

    def _sync(self, *_):
        self._bg_r.pos = self.pos
        self._bg_r.size = self.size


class ThinProgress(Widget):
    """Плавный анимированный прогресс-бар."""

    def __init__(self, theme, ratio=0.0, **kwargs):
        super().__init__(**kwargs)
        self.size_hint_y = None
        self.height = dp(6)
        self._anim_ratio = 0.0
        self.target_ratio = max(0.0, min(1.0, ratio))
        with self.canvas:
            Color(*theme["track"])
            self._track = RoundedRectangle(radius=[dp(3)])
            Color(*theme["ok_fg"])
            self._fill = RoundedRectangle(radius=[dp(3)])
        self.bind(pos=self._draw, size=self._draw)
        Animation(_anim_ratio=self.target_ratio, duration=0.45, t="out_cubic").start(self)

    @property
    def _anim_ratio(self):
        return self._val

    @_anim_ratio.setter
    def _anim_ratio(self, v):
        self._val = v
        self._draw()

    def _draw(self, *_):
        self._track.pos = self.pos
        self._track.size = self.size
        self._fill.pos = self.pos
        self._fill.size = (self.width * getattr(self, "_val", 0.0), self.height)
