import json
import random
import re
import time

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Line, RoundedRectangle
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

from database import FormulaDatabase
from checker import FormulaChecker

FONT_MAIN = "DejaVuSans"

THEMES = {
    "dark": {
        "bg": (0.075, 0.082, 0.098, 1),
        "surface": (0.125, 0.137, 0.165, 0.88),
        "glass": (0.16, 0.18, 0.22, 0.62),
        "glass_hi": (1, 1, 1, 0.14),
        "glass_edge": (1, 1, 1, 0.18),
        "lip": (0.04, 0.045, 0.055, 0.95),
        "ink": (0.95, 0.96, 0.98, 1),
        "muted": (0.58, 0.63, 0.71, 1),
        "accent": (0.13, 0.83, 0.45, 1),
        "accent_lip": (0.06, 0.48, 0.25, 1),
        "accent_fg": (0.04, 0.12, 0.07, 1),
        "func_bg": (0.18, 0.22, 0.32, 0.72),
        "func_fg": (0.56, 0.76, 1.0, 1),
        "var_bg": (0.12, 0.25, 0.23, 0.72),
        "var_fg": (0.35, 0.92, 0.72, 1),
        "del_bg": (0.30, 0.14, 0.16, 0.76),
        "del_fg": (0.98, 0.55, 0.55, 1),
        "error": (0.96, 0.36, 0.36, 1),
        "input_bg": (0.10, 0.11, 0.135, 1),
    },
    "light": {
        "bg": (0.945, 0.957, 0.976, 1),
        "surface": (1, 1, 1, 0.96),
        "glass": (1, 1, 1, 0.74),
        "glass_hi": (1, 1, 1, 0.85),
        "glass_edge": (0.76, 0.80, 0.87, 0.85),
        "lip": (0.78, 0.82, 0.89, 1),
        "ink": (0.07, 0.09, 0.15, 1),
        "muted": (0.42, 0.47, 0.55, 1),
        "accent": (0.06, 0.72, 0.50, 1),
        "accent_lip": (0.03, 0.47, 0.33, 1),
        "accent_fg": (1, 1, 1, 1),
        "func_bg": (0.91, 0.93, 0.99, 0.88),
        "func_fg": (0.26, 0.22, 0.79, 1),
        "var_bg": (0.89, 0.97, 0.94, 0.88),
        "var_fg": (0.04, 0.48, 0.36, 1),
        "del_bg": (0.99, 0.91, 0.91, 0.88),
        "del_fg": (0.82, 0.18, 0.18, 1),
        "error": (0.86, 0.16, 0.16, 1),
        "input_bg": (1, 1, 1, 1),
    },
}


def pretty_math(expr):
    s = expr.replace("**2", "²").replace("**3", "³")
    s = re.sub(r"\*\*(\d+)", r"^\1", s)
    s = s.replace("*", "·").replace("pi", "π").replace("sqrt(", "√(")
    s = s.replace("-", "−")
    return s
class JellyButton(Button):
    """Tactile frosted glass-jelly button with 3D bottom lip and top specular sheen."""

    def __init__(
        self,
        theme,
        kind="glass",
        font_size=14,
        button_height=50,
        radius=12,
        **kwargs
    ):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.font_name = FONT_MAIN
        self.font_size = sp(font_size)
        self.bold = kind == "accent"
        self.size_hint_y = None
        self.height = dp(button_height)
        self.halign = "center"
        self.valign = "middle"
        self.padding = (dp(10), dp(6))
        self.radius = dp(radius)
        self._pressed = False

        palette_map = {
            "accent": (theme["accent"], theme["accent_fg"], theme["accent_lip"]),
            "func": (theme["func_bg"], theme["func_fg"], theme["lip"]),
            "var": (theme["var_bg"], theme["var_fg"], theme["lip"]),
            "del": (theme["del_bg"], theme["del_fg"], theme["lip"]),
            "surface": (theme["surface"], theme["ink"], theme["lip"]),
            "glass": (theme["glass"], theme["ink"], theme["lip"]),
        }
        bg, fg, lip = palette_map.get(kind, palette_map["glass"])
        self.color = fg

        with self.canvas.before:
            self._lip_c = Color(*lip)
            self._lip_r = RoundedRectangle(radius=[self.radius])
            self._bg_c = Color(*bg)
            self._bg_r = RoundedRectangle(radius=[self.radius])
            self._hi_c = Color(*theme["glass_hi"])
            self._hi_r = RoundedRectangle(radius=[self.radius * 0.85])
            self._edge_c = Color(*theme["glass_edge"])
            self._edge_l = Line(width=dp(1.05))

        self.bind(pos=self._redraw, size=self._redraw, state=self._on_state)

    def _on_state(self, _inst, value):
        self._pressed = value == "down"
        self._redraw()

    def _redraw(self, *_):
        self.text_size = (max(dp(1), self.width - dp(20)), max(dp(1), self.height - dp(10)))
        lip_h = dp(3.5)
        press_dy = dp(2.2) if self._pressed else 0
        x, y, w, h = self.x, self.y, self.width, max(dp(8), self.height - lip_h)
        top_y = y + lip_h - press_dy

        self._lip_r.pos = (x, y)
        self._lip_r.size = (w, h)
        self._bg_r.pos = (x, top_y)
        self._bg_r.size = (w, h)
        self._hi_r.pos = (x + dp(2), top_y + h * 0.52)
        self._hi_r.size = (max(dp(1), w - dp(4)), max(dp(1), h * 0.44))
        self._edge_l.rounded_rectangle = (x, top_y, w, h, self.radius)


class GlassCard(BoxLayout):
    def __init__(self, theme, radius=14, **kwargs):
        super().__init__(**kwargs)
        r = dp(radius)
        with self.canvas.before:
            Color(*theme["lip"])
            self._sh = RoundedRectangle(radius=[r])
            Color(*theme["surface"])
            self._bg = RoundedRectangle(radius=[r])
            Color(*theme["glass_edge"])
            self._bd = Line(width=dp(1.05))
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_):
        r = dp(14)
        self._sh.pos = (self.x, self.y)
        self._sh.size = (self.width, max(dp(4), self.height - dp(2.5)))
        self._bg.pos = (self.x, self.y + dp(2.5))
        self._bg.size = (self.width, max(dp(4), self.height - dp(2.5)))
        self._bd.rounded_rectangle = (self.x, self.y + dp(2.5), self.width, max(dp(4), self.height - dp(2.5)), r)
class ProgressBarWidget(Widget):
    def __init__(self, theme, ratio=0.0, **kwargs):
        super().__init__(**kwargs)
        self.size_hint_y = None
        self.height = dp(6)
        self.ratio = max(0.0, min(1.0, ratio))
        with self.canvas:
            Color(*theme["glass"])
            self._track = RoundedRectangle(radius=[dp(3)])
            Color(*theme["accent"])
            self._fill = RoundedRectangle(radius=[dp(3)])
        self.bind(pos=self._draw, size=self._draw)

    def set_ratio(self, ratio):
        self.ratio = max(0.0, min(1.0, ratio))
        self._draw()

    def _draw(self, *_):
        self._track.pos = self.pos
        self._track.size = self.size
        self._fill.pos = self.pos
        self._fill.size = (self.width * self.ratio, self.height)


class TrigSwissApp(App):
    title = "TRIG."

    def build(self):
        self.theme_name = "dark"
        self.db = FormulaDatabase()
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
        self.used_hint = False
        self.round_start = 0.0
        self._last_back_time = 0.0

        Window.clearcolor = self.T["bg"]
        Window.softinput_mode = "below_target"
        Window.bind(
            on_keyboard=self._on_keyboard,
            on_request_close=self._on_request_close
        )

        self.root_box = BoxLayout(
            orientation="vertical",
            padding=[dp(16), dp(26), dp(16), dp(14)],
            spacing=dp(10)
        )
        self.header_box = BoxLayout(size_hint_y=None, height=dp(52))
        self.root_box.add_widget(self.header_box)

        self.body_scroll = ScrollView(
            do_scroll_x=False,
            bar_width=dp(3),
            scroll_type=["bars", "content"]
        )
        self.scroll_anchor = AnchorLayout(
            anchor_x="center",
            anchor_y="top",
            size_hint_y=None
        )
        self.body = BoxLayout(
            orientation="vertical",
            spacing=dp(10),
            size_hint_y=None
        )
        self.body.bind(minimum_height=self._sync_scroll_height)
        self.body_scroll.bind(height=self._sync_scroll_height)

        self.scroll_anchor.add_widget(self.body)
        self.body_scroll.add_widget(self.scroll_anchor)
        self.root_box.add_widget(self.body_scroll)

        self.footer = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(0),
            spacing=dp(8)
        )
        self.root_box.add_widget(self.footer)

        self._register_android_back_callback()
        self.rebuild_header()
        self.show_home()
        return self.root_box
    @property
    def T(self):
        return THEMES[self.theme_name]

    def toggle_theme(self):
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        Window.clearcolor = self.T["bg"]
        self.rebuild_header()
        if self.screen_state == "home":
            self.show_home()
        elif self.screen_state == "catalog":
            self.show_catalog(self.current_section)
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
            BuildVersion = autoclass("android.os.Build$VERSION")
            if BuildVersion.SDK_INT < 33:
                return
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            dispatcher = PythonActivity.mActivity.getOnBackInvokedDispatcher()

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
        viewport_h = self.body_scroll.height
        content_h = self.body.minimum_height
        self.body.height = content_h
        self.scroll_anchor.height = max(viewport_h, content_h)

    def _go_back(self):
        now = time.monotonic()
        if now - self._last_back_time < 0.25:
            return True
        self._last_back_time = now

        if self.screen_state == "formula":
            if self.random_mode:
                self.show_home()
            else:
                self.show_catalog(self.current_section)
            return True
        if self.screen_state in ("catalog", "finished"):
            self.show_home()
            return True
        return False

    def _on_keyboard(self, _window, key, scancode=None, *_args):
        if key in (27, 1073742094):
            return self._go_back()
        return False

    def _on_request_close(self, *_args):
        if platform == "android":
            return self._go_back()
        return False
    def label(self, text, size=14, color=None, bold=False, height=None, halign="left", **kwargs):
        widget = Label(
            text=text,
            font_name=FONT_MAIN,
            font_size=sp(size),
            color=color if color is not None else self.T["ink"],
            bold=bold,
            halign=halign,
            valign="middle",
            size_hint_y=None,
            height=dp(height if height is not None else size * 1.8),
            **kwargs
        )
        widget.bind(size=lambda inst, val: setattr(inst, "text_size", (max(dp(1), val[0]), None)))
        return widget

    def rebuild_header(self):
        self.header_box.clear_widgets()
        row = BoxLayout(orientation="horizontal", spacing=dp(8))
        row.add_widget(self.label("TRIG.", 26, self.T["ink"], True, 44))
        row.add_widget(Widget())
        theme_label = "LIGHT" if self.theme_name == "dark" else "DARK"
        row.add_widget(JellyButton(
            self.T,
            text=theme_label,
            kind="glass",
            font_size=11,
            button_height=38,
            radius=10,
            size_hint_x=None,
            width=dp(76),
            on_release=lambda *_: self.toggle_theme()
        ))
        self.header_box.add_widget(row)

    def reset_body(self):
        self.body.clear_widgets()
        self.body_scroll.scroll_y = 1.0

    def set_footer(self, widgets, height=56):
        self.footer.clear_widgets()
        self.footer.height = dp(height if widgets else 0)
        for widget in widgets:
            self.footer.add_widget(widget)

    def _solved_map(self):
        rows = self.db.conn.execute("SELECT formula_name, solved_count FROM progress").fetchall()
        return {r["formula_name"]: r["solved_count"] for r in rows}

    def show_home(self):
        self.screen_state = "home"
        self.current = None
        self.current_section = None
        self.set_footer([])
        self.reset_body()

        solved = self._solved_map()
        mastered = sum(1 for f in self.formulas if solved.get(f["name"], 0) > 0)
        total = len(self.formulas)

        hero = GlassCard(self.T, orientation="vertical", padding=dp(16), spacing=dp(8), size_hint_y=None, height=dp(128))
        hero.add_widget(self.label("ПРОГРЕСС ОСВОЕНИЯ", 10, self.T["accent"], True, 18))
        hero.add_widget(self.label(f"{mastered} из {total} формул", 24, self.T["ink"], True, 36))
        hero.add_widget(ProgressBarWidget(self.T, ratio=(mastered / total if total else 0)))
        hero.add_widget(self.label("Выбери раздел или запусти сет из 10 задач.", 12, self.T["muted"], False, 22))
        self.body.add_widget(hero)

        actions = BoxLayout(size_hint_y=None, height=dp(54), spacing=dp(8))
        actions.add_widget(JellyButton(
            self.T, text="СЛУЧАЙНЫЕ 10", kind="accent", font_size=13, button_height=52,
            on_release=lambda *_: self.start_random()
        ))
        actions.add_widget(JellyButton(
            self.T, text="ВСЕ ФОРМУЛЫ", kind="surface", font_size=13, button_height=52,
            on_release=lambda *_: self.show_catalog()
        ))
        self.body.add_widget(actions)

        self.body.add_widget(self.label("РАЗДЕЛЫ", 11, self.T["muted"], True, 24))
        for section in self.db.sections():
            sec_items = self.db.by_section(section)
            sec_done = sum(1 for f in sec_items if solved.get(f["name"], 0) > 0)
            self.body.add_widget(JellyButton(
                self.T,
                text=f"{section}   ·   {sec_done}/{len(sec_items)}",
                kind="glass",
                font_size=13,
                button_height=52,
                on_release=lambda _, s=section: self.show_catalog(s)
            ))
    def show_catalog(self, section=None):
        self.screen_state = "catalog"
        self.current = None
        self.current_section = section
        self.set_footer([])
        self.reset_body()
        solved = self._solved_map()

        self.body.add_widget(self.label(section or "Все формулы", 24, self.T["ink"], True, 42))
        self.body.add_widget(JellyButton(
            self.T, text="←  НА ГЛАВНУЮ", kind="glass", font_size=12, button_height=44,
            on_release=lambda *_: self.show_home()
        ))
        items = self.db.by_section(section) if section else self.formulas
        for item in items:
            mark = "✓  " if solved.get(item["name"], 0) > 0 else ""
            kind = "var" if mark else "surface"
            self.body.add_widget(JellyButton(
                self.T,
                text=f"{mark}{item['name']}",
                kind=kind,
                font_size=14,
                button_height=52,
                on_release=lambda _, f=item: self.start_formula(f, random_mode=False, section_back=section)
            ))

    def start_random(self):
        pool = self.formulas[:]
        random.shuffle(pool)
        self.queue = pool[:10]
        self.queue_index = 0
        self.round_clean = 0
        self.round_start = time.monotonic()
        self.start_formula(self.queue[0], random_mode=True, section_back=None)

    def start_formula(self, formula, random_mode=False, answer_text="", section_back=None):
        self.screen_state = "formula"
        self.current = formula
        self.current_section = section_back if section_back is not None else formula["section"]
        self.random_mode = random_mode
        self.used_hint = False
        self.reset_body()

        if random_mode:
            self.body.add_widget(ProgressBarWidget(self.T, ratio=(self.queue_index / max(1, len(self.queue)))))

        card = GlassCard(self.T, orientation="vertical", padding=dp(14), spacing=dp(4), size_hint_y=None, height=dp(108))
        top_tag = (
            f"СЕТ 10  ·  {self.queue_index + 1} / {len(self.queue)}"
            if random_mode else formula["section"].upper()
        )
        card.add_widget(self.label(top_tag, 10, self.T["accent"], True, 18))
        card.add_widget(self.label(formula["name"], 20, self.T["ink"], True, 34))
        card.add_widget(self.label(f"{pretty_math(formula['canonical'])}  =  ?", 15, self.T["muted"], False, 24))
        self.body.add_widget(card)

        is_scientific = self.input_mode == "scientific"
        self.answer = TextInput(
            text=answer_text,
            hint_text="Введи правую часть..." if is_scientific else "Печатай с клавиатуры...",
            multiline=False,
            readonly=is_scientific,
            font_name=FONT_MAIN,
            font_size=sp(19),
            foreground_color=self.T["ink"],
            hint_text_color=self.T["muted"],
            cursor_color=self.T["accent"],
            selection_color=(0.13, 0.83, 0.45, 0.25),
            background_normal="",
            background_active="",
            background_color=self.T["input_bg"],
            padding=[dp(14), dp(14)],
            size_hint_y=None,
            height=dp(56),
            write_tab=False
        )
        with self.answer.canvas.after:
            self._border_c = Color(*self.T["glass_edge"])
            self._input_border = Line(width=dp(1.4))
        self.answer.bind(pos=self._sync_input_border, size=self._sync_input_border)
        self.body.add_widget(self.answer)

        self.feedback = self.label("", 13, self.T["accent"], False, 26)
        self.body.add_widget(self.feedback)
    def _sync_input_border(self, *_):
        if hasattr(self, "_input_border"):
            self._input_border.rounded_rectangle = (
                self.answer.x, self.answer.y, self.answer.width, self.answer.height, dp(12)
            )

    def _build_formula_controls(self):
        is_scientific = self.input_mode == "scientific"
        mode_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(8))
        mode_row.add_widget(JellyButton(
            self.T, text="НАУЧНАЯ", kind="accent" if is_scientific else "glass",
            font_size=11, button_height=42, radius=10,
            on_release=lambda *_: self.set_input_mode("scientific")
        ))
        mode_row.add_widget(JellyButton(
            self.T, text="СИСТЕМНАЯ", kind="accent" if not is_scientific else "glass",
            font_size=11, button_height=42, radius=10,
            on_release=lambda *_: self.set_input_mode("physical")
        ))
        self.body.add_widget(mode_row)

        if is_scientific:
            self.add_keyboard()
        else:
            Clock.schedule_once(lambda _dt: self._focus_answer(), 0.15)

        back_text = "←  НА ГЛАВНУЮ" if self.random_mode else "←  К СПИСКУ"
        back_fn = (lambda *_: self.show_home()) if self.random_mode else (lambda *_: self.show_catalog(self.current_section))
        self.body.add_widget(JellyButton(
            self.T, text=back_text, kind="glass", font_size=12, button_height=44, on_release=back_fn
        ))
        self._set_default_formula_footer()

    def _set_default_formula_footer(self):
        self.set_footer([
            JellyButton(self.T, text="ПРОВЕРИТЬ", kind="accent", font_size=13, button_height=52, size_hint_x=0.46, on_release=lambda *_: self.check_answer()),
            JellyButton(self.T, text="ОТВЕТ", kind="glass", font_size=12, button_height=52, size_hint_x=0.27, on_release=lambda *_: self.reveal_answer()),
            JellyButton(self.T, text="СБРОС", kind="glass", font_size=12, button_height=52, size_hint_x=0.27, on_release=lambda *_: self.clear_answer()),
        ], height=56)

    def _focus_answer(self):
        if self.current and hasattr(self, "answer") and self.input_mode == "physical":
            self.answer.focus = True

    def set_input_mode(self, mode):
        if mode == self.input_mode or self.current is None:
            return
        txt = self.answer.text
        self.input_mode = mode
        self.start_formula(self.current, self.random_mode, txt, self.current_section)

    def add_keyboard(self):
        keys = [
            ["7", "8", "9", "DEL"], ["4", "5", "6", "("],
            ["1", "2", "3", ")"], ["0", ".", "+", "−"],
            ["×", "÷", "^", "π"], ["sin(", "cos(", "tan(", "cot("],
            ["sqrt(", "asin(", "acos(", "atan("], ["a", "b", "x", "1/"],
        ]
        grid = GridLayout(cols=4, spacing=dp(6), size_hint_y=None, row_default_height=dp(46), row_force_default=True)
        grid.bind(minimum_height=grid.setter("height"))
        for row in keys:
            for key in row:
                kind = "glass"
                if key == "DEL":
                    kind = "del"
                elif key in ("sin(", "cos(", "tan(", "cot(", "sqrt(", "asin(", "acos(", "atan("):
                    kind = "func"
                elif key in ("a", "b", "x", "π"):
                    kind = "var"
                shown = "СТЕРЕТЬ" if key == "DEL" else key
                grid.add_widget(JellyButton(
                    self.T, text=shown, kind=kind, font_size=11 if len(shown) > 4 else 15,
                    button_height=46, radius=11, on_release=lambda _, k=key: self.insert_key(k)
                ))
        self.body.add_widget(grid)

    def insert_key(self, key):
        self._border_c.rgba = self.T["glass_edge"]
        if key == "DEL":
            self.answer.text = self.answer.text[:-1]
            self._focus_answer()
            return
        mapping = {"−": "-", "×": "*", "÷": "/", "π": "pi"}
        inserted = mapping.get(key, key)
        if self.input_mode == "scientific":
            self.answer.text += inserted
        else:
            self.answer.insert_text(inserted)
            self._focus_answer()

    def reveal_answer(self):
        if not self.current:
            return
        self.used_hint = True
        try:
            alts = json.loads(self.current.get("alternatives") or "[]")
        except Exception:
            alts = []
        sol = alts[0] if alts else self.current["canonical"]
        self.answer.text = sol
        self.feedback.color = self.T["muted"]
        self.feedback.text = f"Эталон: {pretty_math(sol)}"

    def clear_answer(self):
        self.answer.text = ""
        self.feedback.text = ""
        self._border_c.rgba = self.T["glass_edge"]
        self._focus_answer()

    def check_answer(self):
        ok, message = self.checker.check(self.answer.text, self.current)
        self.feedback.color = self.T["accent"] if ok else self.T["error"]
        self.feedback.text = message
        self._border_c.rgba = self.T["accent"] if ok else self.T["error"]
        if ok:
            if not self.used_hint:
                self.db.record_result(self.current["name"], True)
                self.round_clean += 1
            if self.random_mode:
                self.set_footer([
                    JellyButton(self.T, text="ДАЛЕЕ  →", kind="accent", font_size=14, button_height=52, on_release=lambda *_: self.next_random_formula())
                ], height=56)
        else:
            self.db.record_result(self.current["name"], False)
            x0 = self.answer.x
            anim = Animation(x=x0 - dp(6), duration=0.04) + Animation(x=x0 + dp(6), duration=0.04) + Animation(x=x0, duration=0.04)
            anim.start(self.answer)

    def next_random_formula(self):
        self.queue_index += 1
        if self.queue_index < len(self.queue):
            self.start_formula(self.queue[self.queue_index], random_mode=True, section_back=None)
        else:
            self.show_finished()

    def show_finished(self):
        self.screen_state = "finished"
        self.reset_body()
        elapsed = int(time.monotonic() - self.round_start)
        card = GlassCard(self.T, orientation="vertical", padding=dp(18), spacing=dp(8), size_hint_y=None, height=dp(150))
        card.add_widget(self.label("СЕТ ЗАВЕРШЁН", 11, self.T["accent"], True, 20))
        card.add_widget(self.label(f"{self.round_clean} / {len(self.queue)} чисто", 26, self.T["ink"], True, 40))
        card.add_widget(self.label(f"Время тренировки: {elapsed // 60} мин {elapsed % 60} сек", 13, self.T["muted"], False, 24))
        self.body.add_widget(card)
        self.set_footer([
            JellyButton(self.T, text="НА ГЛАВНУЮ", kind="accent", font_size=14, button_height=52, on_release=lambda *_: self.show_home())
        ], height=56)

    def on_stop(self):
        self.db.close()


if __name__ == "__main__":
    TrigSwissApp().run()
