import json
import math
import random
import re
import time
from pathlib import Path

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import platform

from checker import FormulaChecker
from database import FormulaDatabase

FONTS_DIR = Path(__file__).resolve().parent / "fonts"


def _setup_fonts():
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


FONT_UI, FONT_MATH = _setup_fonts()

THEMES = {
    "dark": {
        "bg": (0.0, 0.0, 0.0, 1.0),
        "glass": (1.0, 1.0, 1.0, 0.08),
        "glass_down": (1.0, 1.0, 1.0, 0.18),
        "glass_soft": (1.0, 1.0, 1.0, 0.045),
        "rim": (1.0, 1.0, 1.0, 0.20),
        "ink": (1.0, 1.0, 1.0, 1.0),
        "muted": (0.56, 0.56, 0.59, 1.0),
        "primary": (1.0, 1.0, 1.0, 1.0),
        "primary_down": (0.82, 0.82, 0.85, 1.0),
        "primary_fg": (0.0, 0.0, 0.0, 1.0),
        "ok": (0.20, 0.84, 0.46, 1.0),
        "err": (0.98, 0.30, 0.28, 1.0),
    },
    "light": {
        "bg": (0.955, 0.955, 0.968, 1.0),
        "glass": (1.0, 1.0, 1.0, 0.72),
        "glass_down": (0.0, 0.0, 0.0, 0.08),
        "glass_soft": (1.0, 1.0, 1.0, 0.48),
        "rim": (0.0, 0.0, 0.0, 0.14),
        "ink": (0.04, 0.04, 0.06, 1.0),
        "muted": (0.43, 0.43, 0.46, 1.0),
        "primary": (0.05, 0.05, 0.07, 1.0),
        "primary_down": (0.24, 0.24, 0.27, 1.0),
        "primary_fg": (1.0, 1.0, 1.0, 1.0),
        "ok": (0.08, 0.64, 0.30, 1.0),
        "err": (0.85, 0.17, 0.15, 1.0),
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
class GlassButton(Button):
    """Translucent button with crisp hairline border and optional canvas-drawn icon."""

    def __init__(
        self,
        theme,
        tone="glass",
        font_name=FONT_UI,
        font_size=14,
        bold=False,
        button_height=48,
        radius=12,
        halign="center",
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
        self.radius = dp(radius)

        if tone == "primary":
            self._idle, self._down, self.color, rim = theme["primary"], theme["primary_down"], theme["primary_fg"], (0, 0, 0, 0)
        elif tone == "soft":
            self._idle, self._down, self.color, rim = theme["glass_soft"], theme["glass_down"], theme["ink"], theme["rim"]
        else:
            self._idle, self._down, self.color, rim = theme["glass"], theme["glass_down"], theme["ink"], theme["rim"]

        with self.canvas.before:
            self._bg_c = Color(*self._idle)
            self._bg_r = RoundedRectangle(radius=[self.radius], segments=32)
            self._rim_c = Color(*rim)
            self._rim_l = Line(width=dp(1.0))

        self.bind(pos=self._redraw, size=self._redraw, state=self._on_state)

    def _on_state(self, _inst, value):
        target = self._down if value == "down" else self._idle
        Animation.cancel_all(self._bg_c)
        Animation(rgba=target, duration=0.05 if value == "down" else 0.14).start(self._bg_c)

    def _redraw(self, *_):
        pad = dp(14) if self.halign == "left" else dp(6)
        self.text_size = (max(dp(1), self.width - pad * 2), None)
        x, y, w, h = self.x, self.y, self.width, self.height
        self._bg_r.pos = (x, y)
        self._bg_r.size = (w, h)
        if w > dp(4) and h > dp(4):
            self._rim_l.rounded_rectangle = (x, y, w, h, self.radius, 32)
        if self.icon_name:
            self._draw_icon()

    def _draw_icon(self):
        self.canvas.after.clear()
        cx = (self.x + dp(16)) if self.text.strip() else self.center_x
        cy = self.center_y
        r = dp(6.8)
        with self.canvas.after:
            Color(*self.theme["ink"])
            if self.icon_name == "sun":
                Ellipse(pos=(cx - r * 0.55, cy - r * 0.55), size=(r * 1.1, r * 1.1))
                for i in range(8):
                    a = i * math.pi / 4.0
                    Line(points=[cx + math.cos(a) * r * 0.78, cy + math.sin(a) * r * 0.78, cx + math.cos(a) * r * 1.08, cy + math.sin(a) * r * 1.08], width=dp(1.3), cap="round")
            elif self.icon_name == "moon":
                Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2))
                Color(*self.theme["bg"])
                c = r * 0.85
                Ellipse(pos=(cx - c + r * 0.42, cy - c + r * 0.34), size=(c * 2, c * 2))
            elif self.icon_name == "bolt":
                Line(points=[cx + r * 0.15, cy + r, cx - r * 0.5, cy - r * 0.05, cx + r * 0.05, cy - r * 0.05, cx - r * 0.15, cy - r, cx + r * 0.5, cy + r * 0.05, cx - r * 0.05, cy + r * 0.05, cx + r * 0.15, cy + r], width=dp(1.35), joint="miter")
class TrigGlassApp(App):
    title = "TRIG."

    def build(self):
        self.theme_name = "dark"
        self.db = FormulaDatabase()
        self._init_meta()
        self.checker = FormulaChecker()
        self.formulas = self.db.all()
        self.current = None
        self.current_section = None
        self.screen_state = "home"
        self.random_mode = False
        self.input_mode = "scientific"
        self.queue = []
        self.queue_index = 0
        self.round_clean = 0
        self.round_start = 0.0
        self.used_hint = False
        self._last_back_time = 0.0

        Window.clearcolor = self.T["bg"]
        Window.softinput_mode = "below_target"
        Window.bind(on_keyboard=self._on_keyboard, on_request_close=self._on_request_close)

        self.root_box = BoxLayout(orientation="vertical", padding=[dp(16), dp(26), dp(16), dp(14)], spacing=dp(10))
        self.header_box = BoxLayout(size_hint_y=None, height=dp(44))
        self.root_box.add_widget(self.header_box)

        self.body_scroll = ScrollView(do_scroll_x=False, bar_width=dp(3), scroll_type=["bars", "content"])
        self.scroll_anchor = AnchorLayout(anchor_x="center", anchor_y="center", size_hint_y=None)
        self.body = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
        self.body.bind(minimum_height=self._sync_scroll_height)
        self.body_scroll.bind(height=self._sync_scroll_height)

        self.scroll_anchor.add_widget(self.body)
        self.body_scroll.add_widget(self.scroll_anchor)
        self.root_box.add_widget(self.body_scroll)

        self.footer = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(0), spacing=dp(8))
        self.root_box.add_widget(self.footer)

        self._register_android_back_callback()
        self.rebuild_header()
        self.show_home()
        return self.root_box

    @property
    def T(self):
        return THEMES[self.theme_name]

    def _init_meta(self):
        self.db.conn.execute("CREATE TABLE IF NOT EXISTS achievements (code TEXT PRIMARY KEY, unlocked_at INTEGER NOT NULL)")
        self.db.conn.execute("CREATE TABLE IF NOT EXISTS stats (key TEXT PRIMARY KEY, val INTEGER NOT NULL DEFAULT 0)")
        self.db.conn.commit()

    def _get_stat(self, key):
        row = self.db.conn.execute("SELECT val FROM stats WHERE key=?", (key,)).fetchone()
        return row["val"] if row else 0

    def _set_stat(self, key, val):
        self.db.conn.execute("INSERT INTO stats(key, val) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET val=excluded.val", (key, int(val)))
        self.db.conn.commit()

    def _unlocked_set(self):
        return {r["code"] for r in self.db.conn.execute("SELECT code FROM achievements").fetchall()}

    def _unlock(self, code):
        if code not in self._unlocked_set():
            self.db.conn.execute("INSERT INTO achievements(code, unlocked_at) VALUES(?, ?)", (code, int(time.time())))
            self.db.conn.commit()

    def _evaluate_achievements(self, round_done=False, elapsed=0):
        solved = {r["formula_name"] for r in self.db.conn.execute("SELECT formula_name FROM progress WHERE solved_count > 0").fetchall()}
        total = len(self.formulas)
        if len(solved) >= 1:
            self._unlock("first_step")
        if total and len(solved) * 2 >= total:
            self._unlock("half_way")
        if total and len(solved) >= total:
            self._unlock("master_all")
        if self._get_stat("best_streak") >= 15:
            self._unlock("streak_15")
        if self._get_stat("dark_solved") >= 10:
            self._unlock("night_owl")
        for sec in self.db.sections():
            names = {f["name"] for f in self.db.by_section(sec)}
            if names and names.issubset(solved):
                self._unlock("section_pro")
                break
        if round_done and self.round_clean == len(self.queue) and len(self.queue) >= 10:
            self._unlock("clean_10")
            if elapsed <= 90:
                self._unlock("sprinter")
    def toggle_theme(self):
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        Window.clearcolor = self.T["bg"]
        self.rebuild_header()
        if self.screen_state == "home":
            self.show_home()
        elif self.screen_state == "catalog":
            self.show_catalog(self.current_section)
        elif self.screen_state == "achievements":
            self.show_achievements()
        elif self.screen_state == "formula" and self.current:
            txt = self.answer.text if hasattr(self, "answer") else ""
            self.start_formula(self.current, self.random_mode, txt, self.current_section)
        elif self.screen_state == "finished":
            self.show_finished()

    def _register_android_back_callback(self):
        if platform != "android":
            return
        try:
            from jnius import autoclass, PythonJavaClass, java_method
            if autoclass("android.os.Build$VERSION").SDK_INT < 33:
                return
            dispatcher = autoclass("org.kivy.android.PythonActivity").mActivity.getOnBackInvokedDispatcher()

            class BackCallback(PythonJavaClass):
                __javainterfaces__ = ["android/window/OnBackInvokedCallback"]
                __javacontext__ = "app"

                def __init__(self, handler):
                    super().__init__()
                    self.handler = handler

                @java_method("()V")
                def onBackInvoked(self):
                    Clock.schedule_once(lambda _dt: self.handler(), 0)

            self._android_back_cb = BackCallback(self._handle_android_back)
            dispatcher.registerOnBackInvokedCallback(0, self._android_back_cb)
        except Exception:
            pass

    def _handle_android_back(self):
        if not self._go_back():
            try:
                from jnius import autoclass
                autoclass("org.kivy.android.PythonActivity").mActivity.moveTaskToBack(True)
            except Exception:
                pass

    def _sync_scroll_height(self, *_):
        self.body.height = self.body.minimum_height
        self.scroll_anchor.height = max(self.body_scroll.height, self.body.minimum_height)

    def _go_back(self):
        now = time.monotonic()
        if now - self._last_back_time < 0.25:
            return True
        self._last_back_time = now
        if self.screen_state == "formula":
            self.show_home() if self.random_mode else self.show_catalog(self.current_section)
            return True
        if self.screen_state in ("catalog", "achievements", "finished"):
            self.show_home()
            return True
        return False

    def _on_keyboard(self, _window, key, scancode=None, *_args):
        return self._go_back() if key in (27, 1073742094) else False

    def _on_request_close(self, *_args):
        return self._go_back() if platform == "android" else False

    def label(self, text, size=14, color=None, bold=False, height=None, halign="left", mono=False, **kwargs):
        w = Label(
            text=text, font_name=FONT_MATH if mono else FONT_UI, font_size=sp(size),
            color=color if color is not None else self.T["ink"], bold=bold,
            halign=halign, valign="middle", size_hint_y=None,
            height=dp(height if height is not None else size * 1.7), **kwargs
        )
        w.bind(size=lambda inst, val: setattr(inst, "text_size", (max(dp(1), val[0]), None)))
        return w

    def rebuild_header(self):
        self.header_box.clear_widgets()
        row = BoxLayout(orientation="horizontal", spacing=dp(8))
        row.add_widget(self.label("TRIG.", 24, self.T["ink"], True, 40))
        row.add_widget(Widget())
        streak = self._get_stat("streak")
        row.add_widget(GlassButton(self.T, tone="glass", text=f"    {streak}", font_size=13, bold=True, button_height=36, radius=18, icon="bolt", size_hint_x=None, width=dp(64), on_release=lambda *_: self.show_achievements()))
        row.add_widget(GlassButton(self.T, tone="glass", text="", button_height=36, radius=18, icon="sun" if self.theme_name == "dark" else "moon", size_hint_x=None, width=dp(42), on_release=lambda *_: self.toggle_theme()))
        self.header_box.add_widget(row)

    def reset_body(self):
        self.body.clear_widgets()
        self.body_scroll.scroll_y = 1.0

    def set_footer(self, widgets, height=52):
        self.footer.clear_widgets()
        self.footer.height = dp(height if widgets else 0)
        for w in widgets:
            self.footer.add_widget(w)

    def _solved_map(self):
        return {r["formula_name"]: r["solved_count"] for r in self.db.conn.execute("SELECT formula_name, solved_count FROM progress").fetchall()}
    def show_home(self):
        self.screen_state = "home"
        self.current = None
        self.current_section = None
        self.set_footer([])
        self.reset_body()
        solved = self._solved_map()
        mastered = sum(1 for f in self.formulas if solved.get(f["name"], 0) > 0)
        unlocked = len(self._unlocked_set())

        self.body.add_widget(self.label(f"Освоено {mastered} из {len(self.formulas)}", 26, self.T["ink"], True, 38))
        self.body.add_widget(self.label(f"Достижения: {unlocked} из {len(ACHIEVEMENTS)}", 13, self.T["muted"], False, 22))

        actions = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        actions.add_widget(GlassButton(self.T, tone="primary", text="Случайные 10", font_size=14, bold=True, button_height=50, radius=14, on_release=lambda *_: self.start_random()))
        actions.add_widget(GlassButton(self.T, tone="glass", text="Все формулы", font_size=14, button_height=50, radius=14, on_release=lambda *_: self.show_catalog()))
        self.body.add_widget(actions)

        self.body.add_widget(GlassButton(self.T, tone="soft", text=f"Достижения  ({unlocked}/{len(ACHIEVEMENTS)})", font_size=13, button_height=44, radius=12, halign="left", on_release=lambda *_: self.show_achievements()))
        self.body.add_widget(self.label("Разделы", 13, self.T["muted"], True, 24))
        for sec in self.db.sections():
            items = self.db.by_section(sec)
            done = sum(1 for f in items if solved.get(f["name"], 0) > 0)
            self.body.add_widget(GlassButton(self.T, tone="glass", text=f"{sec}  ({done}/{len(items)})", font_size=14, button_height=48, radius=12, halign="left", on_release=lambda _, s=sec: self.show_catalog(s)))

    def show_achievements(self):
        self.screen_state = "achievements"
        self.set_footer([])
        self.reset_body()
        unlocked = self._unlocked_set()
        self.body.add_widget(self.label(f"Достижения ({len(unlocked)}/{len(ACHIEVEMENTS)})", 24, self.T["ink"], True, 38))
        self.body.add_widget(GlassButton(self.T, tone="soft", text="←  На главную", font_size=13, button_height=42, radius=12, halign="left", on_release=lambda *_: self.show_home()))
        for code, title, desc in ACHIEVEMENTS:
            is_open = code in unlocked
            btn = GlassButton(self.T, tone="glass" if is_open else "soft", text=f"{'✓ ' if is_open else ''}{title}: {desc}", font_size=13, button_height=52, radius=12, halign="left")
            if not is_open:
                btn.color = self.T["muted"]
            self.body.add_widget(btn)

    def show_catalog(self, section=None):
        self.screen_state = "catalog"
        self.current = None
        self.current_section = section
        self.set_footer([])
        self.reset_body()
        solved = self._solved_map()
        self.body.add_widget(self.label(section or "Все формулы", 24, self.T["ink"], True, 38))
        self.body.add_widget(GlassButton(self.T, tone="soft", text="←  На главную", font_size=13, button_height=42, radius=12, halign="left", on_release=lambda *_: self.show_home()))
        for item in (self.db.by_section(section) if section else self.formulas):
            mark = "✓  " if solved.get(item["name"], 0) > 0 else ""
            self.body.add_widget(GlassButton(self.T, tone="glass", text=f"{mark}{item['name']}", font_size=14, button_height=48, radius=12, halign="left", on_release=lambda _, f=item: self.start_formula(f, False, "", section)))
    def start_random(self):
        pool = self.formulas[:]
        random.shuffle(pool)
        self.queue, self.queue_index, self.round_clean, self.round_start = pool[:10], 0, 0, time.monotonic()
        self.start_formula(self.queue[0], True)

    def start_formula(self, formula, random_mode=False, answer_text="", section_back=None):
        self.screen_state, self.current, self.random_mode, self.used_hint = "formula", formula, random_mode, False
        self.current_section = section_back if section_back is not None else formula["section"]
        self.reset_body()
        tag = f"Сет 10  ·  {self.queue_index + 1} из {len(self.queue)}" if random_mode else formula["section"]
        self.body.add_widget(self.label(tag, 12, self.T["muted"], False, 20))
        self.body.add_widget(self.label(formula["name"], 22, self.T["ink"], True, 34))
        self.body.add_widget(self.label(f"{pretty_math(formula['canonical'])} = ?", 15, self.T["muted"], False, 24, mono=True))

        is_sci = self.input_mode == "scientific"
        self.answer = TextInput(
            text=pretty_math(answer_text) if is_sci else raw_math(answer_text),
            hint_text="Введи правую часть" if is_sci else "Печатай с клавиатуры",
            multiline=False, readonly=is_sci, font_name=FONT_MATH, font_size=sp(19),
            foreground_color=self.T["ink"], hint_text_color=self.T["muted"], cursor_color=self.T["ink"],
            background_normal="", background_active="", background_color=self.T["glass"],
            padding=[dp(12), dp(14)], size_hint_y=None, height=dp(54), write_tab=False
        )
        self.body.add_widget(self.answer)
        self.feedback = self.label("", 13, self.T["muted"], False, 24)
        self.body.add_widget(self.feedback)

        mode_row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        mode_row.add_widget(GlassButton(self.T, tone="primary" if is_sci else "soft", text="Научная", font_size=13, bold=is_sci, button_height=40, radius=10, on_release=lambda *_: self.set_input_mode("scientific")))
        mode_row.add_widget(GlassButton(self.T, tone="primary" if not is_sci else "soft", text="Системная", font_size=13, bold=not is_sci, button_height=40, radius=10, on_release=lambda *_: self.set_input_mode("physical")))
        self.body.add_widget(mode_row)

        if is_sci:
            keys = [["7", "8", "9", "DEL"], ["4", "5", "6", "("], ["1", "2", "3", ")"], ["0", ".", "+", "−"], ["·", "÷", "²", "π"], ["sin(", "cos(", "tan(", "cot("], ["√(", "asin(", "acos(", "atan("], ["a", "b", "x", "^"]]
            grid = GridLayout(cols=4, spacing=dp(5), size_hint_y=None, row_default_height=dp(44), row_force_default=True)
            grid.bind(minimum_height=grid.setter("height"))
            for row in keys:
                for k in row:
                    grid.add_widget(GlassButton(self.T, tone="soft" if k in ("sin(", "cos(", "tan(", "cot(", "√(", "asin(", "acos(", "atan(", "DEL") else "glass", font_name=FONT_MATH, text="DEL" if k == "DEL" else k, font_size=14, button_height=44, radius=10, on_release=lambda _, key=k: self._insert_key(key)))
            self.body.add_widget(grid)
        else:
            Clock.schedule_once(lambda _dt: self._focus_answer(), 0.15)

        self.body.add_widget(GlassButton(self.T, tone="soft", text="←  На главную" if random_mode else "←  К списку", font_size=13, button_height=42, radius=12, halign="left", on_release=(lambda *_: self.show_home()) if random_mode else (lambda *_: self.show_catalog(self.current_section))))
        self.set_footer([
            GlassButton(self.T, tone="primary", text="Проверить", font_size=14, bold=True, button_height=50, size_hint_x=0.46, radius=14, on_release=lambda *_: self.check_answer()),
            GlassButton(self.T, tone="glass", text="Ответ", font_size=13, button_height=50, size_hint_x=0.27, radius=14, on_release=lambda *_: self.reveal_answer()),
            GlassButton(self.T, tone="glass", text="Сброс", font_size=13, button_height=50, size_hint_x=0.27, radius=14, on_release=lambda *_: self.clear_answer()),
        ], height=52)

    def _focus_answer(self):
        if self.current and hasattr(self, "answer") and self.input_mode == "physical":
            self.answer.focus = True

    def set_input_mode(self, mode):
        if mode != self.input_mode and self.current:
            txt = self.answer.text
            self.input_mode = mode
            self.start_formula(self.current, self.random_mode, txt, self.current_section)

    def _insert_key(self, key):
        if key == "DEL":
            self.answer.text = self.answer.text[:-1]
            return self._focus_answer()
        if self.input_mode == "scientific":
            self.answer.text += key
        else:
            self.answer.insert_text(raw_math(key))
            self._focus_answer()

    def reveal_answer(self):
        if not self.current:
            return
        self.used_hint = True
        alts = json.loads(self.current.get("alternatives") or "[]")
        sol = alts[0] if alts else self.current["canonical"]
        self.answer.text = pretty_math(sol) if self.input_mode == "scientific" else sol
        self.feedback.color, self.feedback.text = self.T["muted"], f"Эталон: {pretty_math(sol)}"

    def clear_answer(self):
        self.answer.text = self.feedback.text = ""
        self._focus_answer()

    def check_answer(self):
        ok, _ = self.checker.check(raw_math(self.answer.text), self.current)
        self.feedback.color = self.T["ok"] if ok else self.T["err"]
        self.feedback.text = "Верно" if ok else "Ошибка в знаках или скобках"
        if ok:
            if not self.used_hint:
                self.db.record_result(self.current["name"], True)
                self.round_clean += 1
                st = self._get_stat("streak") + 1
                self._set_stat("streak", st)
                if st > self._get_stat("best_streak"):
                    self._set_stat("best_streak", st)
                if self.theme_name == "dark":
                    self._set_stat("dark_solved", self._get_stat("dark_solved") + 1)
                self.rebuild_header()
                self._evaluate_achievements()
            if self.random_mode:
                self.set_footer([GlassButton(self.T, tone="primary", text="Далее  →", font_size=14, bold=True, button_height=50, radius=14, on_release=lambda *_: self.next_random_formula())], height=52)
        else:
            self.db.record_result(self.current["name"], False)
            self._set_stat("streak", 0)
            self.rebuild_header()

    def next_random_formula(self):
        self.queue_index += 1
        self.start_formula(self.queue[self.queue_index], True) if self.queue_index < len(self.queue) else self.show_finished()

    def show_finished(self):
        self.screen_state = "finished"
        self.reset_body()
        elapsed = int(time.monotonic() - self.round_start)
        self._evaluate_achievements(True, elapsed)
        self.body.add_widget(self.label("Сет завершён", 14, self.T["muted"], False, 24))
        self.body.add_widget(self.label(f"{self.round_clean} из {len(self.queue)} чисто", 28, self.T["ink"], True, 42))
        self.body.add_widget(self.label(f"Время: {elapsed // 60} мин {elapsed % 60} сек", 15, self.T["muted"], False, 24))
        self.set_footer([GlassButton(self.T, tone="primary", text="На главную", font_size=14, bold=True, button_height=50, radius=14, on_release=lambda *_: self.show_home())], height=52)

    def on_stop(self):
        self.db.close()


if __name__ == "__main__":
    TrigGlassApp().run()
