import json
import random
import time

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Line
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

PAPER = (246 / 255, 245 / 255, 241 / 255, 1)
INK = (20 / 255, 22 / 255, 21 / 255, 1)
GREEN = (0 / 255, 138 / 255, 62 / 255, 1)
MUTED = (95 / 255, 98 / 255, 94 / 255, 1)
LINE = (192 / 255, 191 / 255, 183 / 255, 1)
KEY_BG = (236 / 255, 235 / 255, 229 / 255, 1)
ERROR = (0.66, 0.18, 0.14, 1)

Window.clearcolor = PAPER
Window.softinput_mode = "below_target"


class FlatButton(Button):
    """High-contrast square button without 9-patch artifacts and with crisp dp borders."""

    def __init__(
        self,
        bg=PAPER,
        fg=INK,
        line_color=LINE,
        font_size=14,
        button_height=48,
        **kwargs
    ):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.border = (0, 0, 0, 0)
        self.background_color = bg
        self.color = fg
        self.font_name = FONT_MAIN
        self.font_size = sp(font_size)
        self.bold = False
        self.size_hint_y = None
        self.height = dp(button_height)
        self.halign = "center"
        self.valign = "middle"
        self.padding = (dp(8), dp(6))
        self.text_size = (max(dp(1), self.width - dp(16)), max(dp(1), self.height - dp(8)))
        self.bind(size=self._fit_text)

        if line_color is not None:
            with self.canvas.after:
                Color(*line_color)
                self._border = Line(
                    rectangle=(self.x, self.y, self.width, self.height),
                    width=dp(1.15)
                )
            self.bind(pos=self._update_border, size=self._update_border)

    def _fit_text(self, *_):
        self.text_size = (
            max(dp(1), self.width - dp(16)),
            max(dp(1), self.height - dp(8))
        )

    def _update_border(self, *_):
        if hasattr(self, "_border"):
            self._border.rectangle = (self.x, self.y, self.width, self.height)
class Rule(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint_y = None
        self.height = dp(1)
        with self.canvas:
            Color(*LINE)
            self._line = Line(points=[self.x, self.y, self.x + self.width, self.y], width=dp(1.1))
        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *_):
        self._line.points = [self.x, self.y, self.x + self.width, self.y]


class TrigSwissApp(App):
    title = "TRIG."

    def build(self):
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
        self._last_back_time = 0.0

        Window.bind(
            on_keyboard=self._on_keyboard,
            on_key_down=self._on_key_down,
            on_request_close=self._on_request_close
        )

        self.root_box = BoxLayout(
            orientation="vertical",
            padding=[dp(16), dp(30), dp(16), dp(16)],
            spacing=dp(10)
        )
        self.root_box.add_widget(self.header())

        self.body_scroll = ScrollView(
            do_scroll_x=False,
            bar_width=dp(4),
            scroll_type=["bars", "content"]
        )

        self.scroll_anchor = AnchorLayout(
            anchor_x="center",
            anchor_y="center",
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
        self.show_home()
        return self.root_box
    def _register_android_back_callback(self):
        if platform != "android":
            return
        try:
            from jnius import autoclass, PythonJavaClass, java_method

            BuildVersion = autoclass("android.os.Build$VERSION")
            if BuildVersion.SDK_INT < 33:
                return

            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            activity = PythonActivity.mActivity
            dispatcher = activity.getOnBackInvokedDispatcher()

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
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                PythonActivity.mActivity.moveTaskToBack(True)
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
        if key in (27, 4, 270, 1073742094) or scancode in (4, 270):
            return self._go_back()
        return False

    def _on_key_down(self, _window, key, scancode=None, *_args):
        if key in (27, 4, 270, 1073742094) or scancode in (4, 270):
            return self._go_back()
        return False

    def _on_request_close(self, *_args):
        return self._go_back()

    def label(self, text, size=14, color=INK, bold=False, height=None,
              halign="left", **kwargs):
        widget = Label(
            text=text,
            font_name=FONT_MAIN,
            font_size=sp(size),
            color=color,
            bold=bold,
            halign=halign,
            valign="middle",
            size_hint_y=None,
            height=dp(height if height is not None else size * 1.8),
            **kwargs
        )
        widget.bind(size=lambda inst, val: setattr(
            inst, "text_size", (max(dp(1), val[0]), None)
        ))
        return widget
    def header(self):
        top = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(64),
            spacing=dp(6)
        )
        row = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(46),
            spacing=dp(8)
        )
        row.add_widget(self.label("TRIG.", 28, INK, True, 44))
        row.add_widget(Widget())
        row.add_widget(self.label("ТРЕНАЖЁР ФОРМУЛ", 10, MUTED, False, 42, halign="right"))
        top.add_widget(row)
        top.add_widget(Rule())
        return top

    def reset_body(self):
        self.body.clear_widgets()
        self.body_scroll.scroll_y = 1.0

    def set_footer(self, widgets, height=56):
        self.footer.clear_widgets()
        self.footer.height = dp(height if widgets else 0)
        for widget in widgets:
            self.footer.add_widget(widget)

    def add_spacer(self, height=8):
        self.body.add_widget(Widget(size_hint_y=None, height=dp(height)))

    def show_home(self):
        self.screen_state = "home"
        self.current = None
        self.current_section = None
        self.set_footer([])
        self.reset_body()
        self.body.add_widget(self.label("TRIGONOMETRY", 11, GREEN, True, 24))
        self.body.add_widget(self.label("Запомни формулу.", 26, INK, True, 50))
        self.body.add_widget(self.label(
            "Выбери тему или начни случайную тренировку.",
            13, MUTED, False, 42
        ))

        actions = BoxLayout(
            size_hint_y=None,
            height=dp(52),
            spacing=dp(8)
        )
        actions.add_widget(FlatButton(
            text="СЛУЧАЙНЫЕ 10",
            bg=GREEN,
            fg=PAPER,
            line_color=GREEN,
            font_size=13,
            button_height=50,
            on_release=lambda *_: self.start_random()
        ))
        actions.add_widget(FlatButton(
            text="ВСЕ ФОРМУЛЫ",
            bg=PAPER,
            fg=INK,
            line_color=LINE,
            font_size=13,
            button_height=50,
            on_release=lambda *_: self.show_catalog()
        ))
        self.body.add_widget(actions)
        self.add_spacer(8)
        self.body.add_widget(self.label("РАЗДЕЛЫ", 11, MUTED, True, 24))

        for section in self.db.sections():
            count = len(self.db.by_section(section))
            button = FlatButton(
                text=f"{section.upper()}   /   {count:02d}",
                bg=PAPER,
                fg=INK,
                line_color=LINE,
                font_size=13,
                button_height=52,
                halign="left",
                on_release=lambda _, s=section: self.show_catalog(s)
            )
            self.body.add_widget(button)

    def show_catalog(self, section=None):
        self.screen_state = "catalog"
        self.current = None
        self.current_section = section
        self.set_footer([])
        self.reset_body()
        self.body.add_widget(self.label("КАТАЛОГ", 11, GREEN, True, 24))
        self.body.add_widget(self.label(section or "Все формулы", 25, INK, True, 48))
        self.body.add_widget(FlatButton(
            text="←  НА ГЛАВНУЮ",
            bg=KEY_BG,
            fg=INK,
            line_color=LINE,
            font_size=13,
            button_height=46,
            halign="left",
            on_release=lambda *_: self.show_home()
        ))
        items = self.db.by_section(section) if section else self.formulas
        for item in items:
            self.body.add_widget(FlatButton(
                text=item["name"],
                bg=PAPER,
                fg=INK,
                line_color=LINE,
                font_size=14,
                button_height=52,
                halign="left",
                on_release=lambda _, f=item: self.start_formula(
                    f, random_mode=False, section_back=section
                )
            ))
    def start_random(self):
        pool = self.formulas[:]
        random.shuffle(pool)
        self.queue = pool[:10]
        self.queue_index = 0
        self.start_formula(self.queue[0], random_mode=True, section_back=None)

    def start_formula(self, formula, random_mode=False, answer_text="", section_back=None):
        self.screen_state = "formula"
        self.current = formula
        self.current_section = section_back if section_back is not None else formula["section"]
        self.random_mode = random_mode
        self.reset_body()

        progress_text = (
            f"СЛУЧАЙНАЯ ТРЕНИРОВКА  ·  {self.queue_index + 1} / {len(self.queue)}"
            if random_mode else "ВОСПРОИЗВЕДЕНИЕ ФОРМУЛЫ"
        )
        self.body.add_widget(self.label(progress_text, 11, GREEN, True, 24))
        self.body.add_widget(self.label(formula["section"].upper(), 11, MUTED, False, 22))
        self.body.add_widget(self.label(formula["name"], 24, INK, True, 52))

        self.body.add_widget(self.label("ТВОЙ ОТВЕТ", 11, MUTED, True, 22))
        is_scientific = self.input_mode == "scientific"
        self.answer = TextInput(
            text=answer_text,
            hint_text="Нажимай кнопки ниже" if is_scientific else "Введите формулу здесь",
            multiline=False,
            readonly=is_scientific,
            font_name=FONT_MAIN,
            font_size=sp(20),
            foreground_color=INK,
            hint_text_color=MUTED,
            cursor_color=GREEN,
            selection_color=(0, 0.45, 0.2, 0.25),
            background_normal="",
            background_active="",
            background_color=(1, 1, 1, 1),
            padding=[dp(12), dp(14)],
            size_hint_y=None,
            height=dp(58),
            write_tab=False
        )
        with self.answer.canvas.after:
            Color(*LINE)
            self._input_border = Line(
                rectangle=(self.answer.x, self.answer.y, self.answer.width, self.answer.height),
                width=dp(1.2)
            )
        self.answer.bind(
            pos=lambda inst, _: setattr(self._input_border, "rectangle", (inst.x, inst.y, inst.width, inst.height)),
            size=lambda inst, _: setattr(self._input_border, "rectangle", (inst.x, inst.y, inst.width, inst.height)),
        )
        self.body.add_widget(self.answer)

        self.feedback = self.label("", 13, GREEN, False, 34)
        self.body.add_widget(self.feedback)

        mode_row = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(46),
            spacing=dp(8)
        )
        scientific_bg = GREEN if is_scientific else KEY_BG
        scientific_fg = PAPER if is_scientific else INK
        scientific_line = GREEN if is_scientific else LINE
        physical_bg = GREEN if not is_scientific else KEY_BG
        physical_fg = PAPER if not is_scientific else INK
        physical_line = GREEN if not is_scientific else LINE

        mode_row.add_widget(FlatButton(
            text="НАУЧНАЯ",
            bg=scientific_bg,
            fg=scientific_fg,
            line_color=scientific_line,
            font_size=12,
            button_height=46,
            on_release=lambda *_: self.set_input_mode("scientific")
        ))
        mode_row.add_widget(FlatButton(
            text="СИСТЕМНАЯ",
            bg=physical_bg,
            fg=physical_fg,
            line_color=physical_line,
            font_size=12,
            button_height=46,
            on_release=lambda *_: self.set_input_mode("physical")
        ))
        self.body.add_widget(mode_row)

        if is_scientific:
            self.add_keyboard()
        else:
            self.body.add_widget(self.label(
                "Печатай выражение напрямую с клавиатуры устройства.",
                12, MUTED, False, 36
            ))
            Clock.schedule_once(lambda _dt: self._focus_answer(), 0.15)

        back_text = "←  НА ГЛАВНУЮ" if random_mode else "←  К СПИСКУ ФОРМУЛ"
        back_action = (
            (lambda *_: self.show_home())
            if random_mode
            else (lambda *_: self.show_catalog(self.current_section))
        )
        self.body.add_widget(FlatButton(
            text=back_text,
            bg=KEY_BG,
            fg=INK,
            line_color=LINE,
            font_size=13,
            button_height=46,
            halign="left",
            on_release=back_action
        ))

        self._set_default_formula_footer()

    def _set_default_formula_footer(self):
        self.set_footer([
            FlatButton(
                text="ПРОВЕРИТЬ",
                bg=GREEN,
                fg=PAPER,
                line_color=GREEN,
                font_size=13,
                button_height=52,
                size_hint_x=0.44,
                on_release=lambda *_: self.check_answer()
            ),
            FlatButton(
                text="ОТВЕТ",
                bg=KEY_BG,
                fg=INK,
                line_color=LINE,
                font_size=13,
                button_height=52,
                size_hint_x=0.28,
                on_release=lambda *_: self.reveal_answer()
            ),
            FlatButton(
                text="СБРОС",
                bg=PAPER,
                fg=INK,
                line_color=LINE,
                font_size=13,
                button_height=52,
                size_hint_x=0.28,
                on_release=lambda *_: self.clear_answer()
            ),
        ], height=56)

    def _focus_answer(self):
        if self.current is not None and hasattr(self, "answer") and self.input_mode == "physical":
            self.answer.focus = True

    def set_input_mode(self, mode):
        if mode == self.input_mode or self.current is None:
            return
        current_text = self.answer.text
        self.input_mode = mode
        self.start_formula(
            self.current,
            random_mode=self.random_mode,
            answer_text=current_text,
            section_back=self.current_section
        )

    def add_keyboard(self):
        keys = [
            ["7", "8", "9", "DEL"],
            ["4", "5", "6", "("],
            ["1", "2", "3", ")"],
            ["0", ".", "+", "−"],
            ["×", "÷", "^", "π"],
            ["sin(", "cos(", "tan(", "cot("],
            ["sqrt(", "asin(", "acos(", "atan("],
            ["a", "b", "x", "1/"],
        ]
        grid = GridLayout(
            cols=4,
            spacing=dp(6),
            size_hint_y=None,
            row_default_height=dp(46),
            row_force_default=True
        )
        grid.bind(minimum_height=grid.setter("height"))
        for row in keys:
            for key in row:
                shown = "СТЕРЕТЬ" if key == "DEL" else key
                grid.add_widget(FlatButton(
                    text=shown,
                    bg=KEY_BG,
                    fg=INK,
                    line_color=LINE,
                    font_size=11 if len(shown) > 4 else 15,
                    button_height=46,
                    on_release=lambda _, k=key: self.insert_key(k)
                ))
        self.body.add_widget(grid)

    def insert_key(self, key):
        if key == "DEL":
            if self.answer.text:
                self.answer.text = self.answer.text[:-1]
            if self.input_mode == "physical":
                self.answer.focus = True
            return
        mapping = {
            "−": "-",
            "×": "*",
            "÷": "/",
            "π": "pi",
            "sqrt(": "sqrt(",
        }
        inserted = mapping.get(key, key)
        if self.input_mode == "scientific":
            self.answer.text += inserted
        else:
            self.answer.insert_text(inserted)
            self.answer.focus = True

    def reveal_answer(self):
        if not self.current:
            return
        try:
            alts = json.loads(self.current.get("alternatives") or "[]")
        except Exception:
            alts = []
        solution = alts[0] if alts else self.current["canonical"]
        self.answer.text = solution
        self.feedback.color = MUTED
        self.feedback.text = "Эталонная формула подставлена в поле."

    def clear_answer(self):
        self.answer.text = ""
        self.feedback.text = ""
        if self.input_mode == "physical":
            self.answer.focus = True

    def check_answer(self):
        ok, message = self.checker.check(self.answer.text, self.current)
        self.feedback.color = GREEN if ok else ERROR
        self.feedback.text = message

        if ok and self.random_mode:
            self.set_footer([
                FlatButton(
                    text="СЛЕДУЮЩАЯ ФОРМУЛА  →",
                    bg=GREEN,
                    fg=PAPER,
                    line_color=GREEN,
                    font_size=14,
                    button_height=52,
                    on_release=lambda *_: self.next_random_formula()
                )
            ], height=56)

    def next_random_formula(self):
        self.queue_index += 1
        if self.queue_index < len(self.queue):
            self.start_formula(
                self.queue[self.queue_index],
                random_mode=True,
                section_back=None
            )
        else:
            self.screen_state = "finished"
            self.reset_body()
            self.body.add_widget(self.label("ТРЕНИРОВКА ЗАВЕРШЕНА", 12, GREEN, True, 28))
            self.body.add_widget(self.label("Все 10 формул пройдены.", 25, INK, True, 52))
            self.set_footer([
                FlatButton(
                    text="НА ГЛАВНУЮ",
                    bg=GREEN,
                    fg=PAPER,
                    line_color=GREEN,
                    font_size=14,
                    button_height=52,
                    on_release=lambda *_: self.show_home()
                )
            ], height=56)

    def on_stop(self):
        self.db.close()


if __name__ == "__main__":
    TrigSwissApp().run()
    
