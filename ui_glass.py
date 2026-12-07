# Copyright (C) 2026 AkashaForge
# SPDX-License-Identifier: AGPL-3.0-or-later


import math
import re
from kivy.animation import Animation
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.widget import Widget

FONT_MAIN = "DejaVuSans"

THEMES = {
    "dark": {
        "bg": (0.0, 0.0, 0.0, 1.0),
        "orb_1": (1.0, 1.0, 1.0, 0.055),
        "orb_2": (1.0, 1.0, 1.0, 0.032),
        "glass_fill": (1.0, 1.0, 1.0, 0.08),
        "glass_down": (1.0, 1.0, 1.0, 0.18),
        "glass_card": (1.0, 1.0, 1.0, 0.06),
        "rim_outer": (1.0, 1.0, 1.0, 0.24),
        "rim_inner": (1.0, 1.0, 1.0, 0.10),
        "ink": (0.98, 0.98, 0.99, 1.0),
        "muted": (0.56, 0.56, 0.60, 1.0),
        "primary_bg": (0.98, 0.98, 0.99, 1.0),
        "primary_down": (0.82, 0.82, 0.85, 1.0),
        "primary_fg": (0.02, 0.02, 0.03, 1.0),
        "input_bg": (1.0, 1.0, 1.0, 0.065),
        "ok": (0.20, 0.84, 0.48, 1.0),
        "err": (0.96, 0.32, 0.32, 1.0),
    },
    "light": {
        "bg": (0.955, 0.957, 0.968, 1.0),
        "orb_1": (0.0, 0.0, 0.0, 0.045),
        "orb_2": (0.0, 0.0, 0.0, 0.025),
        "glass_fill": (1.0, 1.0, 1.0, 0.65),
        "glass_down": (0.0, 0.0, 0.0, 0.08),
        "glass_card": (1.0, 1.0, 1.0, 0.75),
        "rim_outer": (0.0, 0.0, 0.0, 0.15),
        "rim_inner": (1.0, 1.0, 1.0, 0.92),
        "ink": (0.05, 0.05, 0.07, 1.0),
        "muted": (0.44, 0.45, 0.49, 1.0),
        "primary_bg": (0.06, 0.06, 0.08, 1.0),
        "primary_down": (0.22, 0.22, 0.25, 1.0),
        "primary_fg": (0.98, 0.98, 0.99, 1.0),
        "input_bg": (1.0, 1.0, 1.0, 0.88),
        "ok": (0.07, 0.62, 0.34, 1.0),
        "err": (0.84, 0.18, 0.18, 1.0),
    },
}

ACHIEVEMENTS = [
    ("first_step", "Первый шаг", "Реши 1 формулу без подсказки"),
    ("clean_10", "Без права на ошибку", "Пройди сет из 10 формул чисто"),
    ("sprinter", "Спринтер", "Пройди сет из 10 быстрее 90 сек"),
    ("streak_15", "Серия 15", "15 правильных ответов подряд"),
    ("half_way", "Половина пути", "Освой 50% всех формул"),
    ("master_all", "Магистр тригонометрии", "Освой все 100% формул"),
    ("section_pro", "Мастер раздела", "Закрой полностью любой раздел"),
    ("night_owl", "Ночной режим", "Реши 10 формул в тёмной теме"),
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
    """Crisp SF-style monochrome vector icon drawn on canvas (sun, moon, bolt)."""

    def __init__(self, icon_name, color, bg_color=(0, 0, 0, 1), icon_size=18, **kwargs):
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
                    x1 = cx + math.cos(ang) * (r * 0.76)
                    y1 = cy + math.sin(ang) * (r * 0.76)
                    x2 = cx + math.cos(ang) * (r * 1.05)
                    y2 = cy + math.sin(ang) * (r * 1.05)
                    Line(points=[x1, y1, x2, y2], width=dp(1.4), cap="round")
            elif self.icon_name == "moon":
                Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2))
                Color(*self.bg_color)
                cut = r * 0.85
                Ellipse(pos=(cx - cut + r * 0.42, cy - cut + r * 0.34), size=(cut * 2, cut * 2))
            elif self.icon_name == "bolt":
                pts = [
                    cx + r * 0.15, cy + r * 1.05,
                    cx - r * 0.55, cy - r * 0.05,
                    cx + r * 0.05, cy - r * 0.05,
                    cx - r * 0.15, cy - r * 1.05,
                    cx + r * 0.55, cy + r * 0.05,
                    cx - r * 0.05, cy + r * 0.05,
                    cx + r * 0.15, cy + r * 1.05,
                ]
                Line(points=pts, width=dp(1.45), joint="miter")


class AmbientBackdrop(Widget):
    """Subtle monochrome light orbs behind glass surfaces."""

    def __init__(self, theme, **kwargs):
        super().__init__(**kwargs)
        with self.canvas:
            self._c1 = Color(*theme["orb_1"])
            self._e1 = Ellipse()
            self._c2 = Color(*theme["orb_2"])
            self._e2 = Ellipse()
        self.bind(pos=self._sync, size=self._sync)

    def apply_theme(self, theme):
        self._c1.rgba = theme["orb_1"]
        self._c2.rgba = theme["orb_2"]

    def _sync(self, *_):
        w, h = self.width, self.height
        s1 = max(w, h) * 0.72
        s2 = max(w, h) * 0.62
        self._e1.size = (s1, s1)
        self._e1.pos = (self.x - s1 * 0.25, self.y + h - s1 * 0.65)
        self._e2.size = (s2, s2)
        self._e2.pos = (self.x + w - s2 * 0.65, self.y - s2 * 0.20)
class LiquidButton(Button):
    """Translucent Apple-style Liquid Glass button with optical double rim and smooth press."""

    def __init__(
        self,
        theme,
        primary=False,
        font_size=14,
        button_height=50,
        radius=16,
        **kwargs
    ):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.font_name = FONT_MAIN
        self.font_size = sp(font_size)
        self.bold = primary
        self.size_hint_y = None
        self.height = dp(button_height)
        self.halign = "center"
        self.valign = "middle"
        self.padding = (dp(6), dp(4))
        self.radius = dp(radius)
        self.primary = primary

        self._fill_idle = theme["primary_bg"] if primary else theme["glass_fill"]
        self._fill_down = theme["primary_down"] if primary else theme["glass_down"]
        self.color = theme["primary_fg"] if primary else theme["ink"]

        with self.canvas.before:
            self._bg_c = Color(*self._fill_idle)
            self._bg_r = RoundedRectangle(radius=[self.radius], segments=36)
            self._in_c = Color(*(0, 0, 0, 0) if primary else theme["rim_inner"])
            self._in_l = Line(width=dp(1.0))
            self._out_c = Color(*(0, 0, 0, 0) if primary else theme["rim_outer"])
            self._out_l = Line(width=dp(1.1))

        self.bind(pos=self._redraw, size=self._redraw, state=self._on_state)

    def _on_state(self, _inst, value):
        target = self._fill_down if value == "down" else self._fill_idle
        dur = 0.06 if value == "down" else 0.16
        Animation.cancel_all(self._bg_c)
        Animation(rgba=target, duration=dur).start(self._bg_c)

    def _redraw(self, *_):
        self.text_size = (max(dp(1), self.width - dp(10)), None)
        x, y, w, h = self.x, self.y, self.width, self.height
        self._bg_r.pos = (x, y)
        self._bg_r.size = (w, h)
        if w > dp(4) and h > dp(4):
            r_in = max(dp(2), self.radius - dp(1.2))
            self._in_l.rounded_rectangle = (x + dp(1.2), y + dp(1.2), w - dp(2.4), h - dp(2.4), r_in, 36)
            self._out_l.rounded_rectangle = (x, y, w, h, self.radius, 36)
class LiquidCard(BoxLayout):
    """Frosted translucent glass container with specular border."""

    def __init__(self, theme, radius=20, **kwargs):
        super().__init__(**kwargs)
        self.radius = dp(radius)
        with self.canvas.before:
            self._bg_c = Color(*theme["glass_card"])
            self._bg_r = RoundedRectangle(radius=[self.radius], segments=36)
            self._in_c = Color(*theme["rim_inner"])
            self._in_l = Line(width=dp(1.0))
            self._out_c = Color(*theme["rim_outer"])
            self._out_l = Line(width=dp(1.1))
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_):
        x, y, w, h = self.x, self.y, self.width, self.height
        self._bg_r.pos = (x, y)
        self._bg_r.size = (w, h)
        if w > dp(4) and h > dp(4):
            r_in = max(dp(2), self.radius - dp(1.2))
            self._in_l.rounded_rectangle = (x + dp(1.2), y + dp(1.2), w - dp(2.4), h - dp(2.4), r_in, 36)
            self._out_l.rounded_rectangle = (x, y, w, h, self.radius, 36)


class IconPillButton(LiquidButton):
    """Glass pill button containing a crisp vector icon and optional short counter."""

    def __init__(self, theme, icon_name, count_text="", button_height=38, **kwargs):
        super().__init__(theme, primary=False, font_size=13, button_height=button_height, radius=19, **kwargs)
        self.text = f"     {count_text}" if count_text else ""
        self.bold = True
        self.icon = VectorIcon(icon_name=icon_name, color=theme["ink"], bg_color=theme["bg"], icon_size=16)
        self.add_widget(self.icon)
        self.bind(pos=self._place_icon, size=self._place_icon)

    def _place_icon(self, *_):
        if self.text.strip():
            self.icon.center = (self.x + dp(18), self.center_y)
        else:
            self.icon.center = self.center
