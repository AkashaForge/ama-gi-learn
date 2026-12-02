import random

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from database import FormulaDatabase
from checker import FormulaChecker


PAPER = (246 / 255, 245 / 255, 241 / 255, 1)
INK = (20 / 255, 22 / 255, 21 / 255, 1)
GREEN = (0 / 255, 138 / 255, 62 / 255, 1)
MUTED = (105 / 255, 108 / 255, 104 / 255, 1)
LINE = (215 / 255, 214 / 255, 207 / 255, 1)
KEY_BG = (235 / 255, 234 / 255, 228 / 255, 1)
ERROR = (0.66, 0.18, 0.14, 1)

Window.clearcolor = PAPER


class FlatButton(Button):
    """High-contrast square button with text constrained to its own area."""

    def __init__(
        self,
        bg=PAPER,
        fg=INK,
        line_color=None,
        font_size=15,
        button_height=48,
        **kwargs
    ):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = bg
        self.color = fg
        self.font_size = sp(font_size)
        self.bold = False
        self.size_hint_y = None
        self.height = dp(button_height)
        self.halign = "center"
        self.valign = "middle"
        self.padding = (dp(6), dp(6))
        self.text_size = (self.width - dp(12), self.height - dp(8))
        self.bind(size=self._fit_text)

        if line_color:
            from kivy.graphics import Color, Line
            with self.canvas.after:
                Color(*line_color)
                self._border = Line(
                    rectangle=(self.x, self.y, self.width, self.height),
                    width=1
                )
            self.bind(pos=self._update_border, size=self._update_border)

    def _fit_text(self, *_):
        self.text_size = (max(dp(1), self.width - dp(12)),
                          max(dp(1), self.height - dp(8)))

    def _update_border(self, *_):
        if hasattr(self, "_border"):
            self._border.rectangle = (self.x, self.y, self.width, self.height)


class Rule(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint_y = None
        self.height = dp(1)
        from kivy.graphics import Color, Line
        with self.canvas:
            Color(*LINE)
            self._line = Line(points=[self.x, self.y, self.x + self.width, self.y], width=1)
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
        self.random_mode = False
        self.input_mode = "scientific"
        self.queue = []
        self.queue_index = 0

        # Header and action bar stay visible. The central area scrolls on
        # short windows and phones, so the keyboard never covers the actions.
        self.root_box = BoxLayout(
            orientation="vertical",
            padding=[dp(16), dp(12), dp(16), dp(12)],
            spacing=dp(8)
        )
        self.root_box.add_widget(self.header())

        self.body_scroll = ScrollView(
            do_scroll_x=False,
            bar_width=dp(4),
            scroll_type=["bars", "content"]
        )
        self.body = BoxLayout(
            orientation="vertical",
            spacing=dp(10),
            size_hint_y=None
        )
        self.body.bind(minimum_height=self.body.setter("height"))
        self.body_scroll.add_widget(self.body)
        self.root_box.add_widget(self.body_scroll)

        self.footer = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(0),
            spacing=dp(8)
        )
        self.root_box.add_widget(self.footer)

        self.show_home()
        return self.root_box

    def label(self, text, size=14, color=INK, bold=False, height=None,
              halign="left", **kwargs):
        widget = Label(
            text=text,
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
            height=dp(66),
            spacing=dp(5)
        )
        row = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(48),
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

    def set_footer(self, widgets, height=58):
        self.footer.clear_widgets()
        self.footer.height = dp(height if widgets else 0)
        for widget in widgets:
            self.footer.add_widget(widget)

    def add_spacer(self, height=8):
        self.body.add_widget(Widget(size_hint_y=None, height=dp(height)))

    def show_home(self):
        self.current = None
        self.set_footer([])
        self.reset_body()
        self.body.add_widget(self.label("TRIGONOMETRY", 11, GREEN, True, 24))
        self.body.add_widget(self.label("Запомни формулу.", 27, INK, True, 52))
        self.body.add_widget(self.label(
            "Выбери тему или начни случайную тренировку.",
            14, MUTED, False, 42
        ))

        actions = BoxLayout(
            size_hint_y=None,
            height=dp(50),
            spacing=dp(8)
        )
        actions.add_widget(FlatButton(
            text="СЛУЧАЙНЫЕ 10",
            bg=GREEN,
            fg=PAPER,
            font_size=14,
            on_release=lambda *_: self.start_random()
        ))
        actions.add_widget(FlatButton(
            text="ВСЕ ФОРМУЛЫ",
            bg=PAPER,
            fg=INK,
            line_color=LINE,
            font_size=14,
            on_release=lambda *_: self.show_catalog()
        ))
        self.body.add_widget(actions)
        self.add_spacer(8)
        self.body.add_widget(self.label("РАЗДЕЛЫ", 11, MUTED, True, 24))

        for section in self.db.sections():
            count = len(self.db.by_section(section))
            button = FlatButton(
                text=f"{section.upper()}     /     {count:02d}",
                bg=PAPER,
                fg=INK,
                line_color=LINE,
                font_size=14,
                button_height=52,
                halign="left",
                on_release=lambda _, s=section: self.show_catalog(s)
            )
            self.body.add_widget(button)

    def show_catalog(self, section=None):
        self.current = None
        self.set_footer([])
        self.reset_body()
        self.body.add_widget(self.label("КАТАЛОГ", 11, GREEN, True, 24))
        self.body.add_widget(self.label(section or "Все формулы", 25, INK, True, 48))
        self.body.add_widget(FlatButton(
            text="←  НА ГЛАВНУЮ",
            bg=PAPER,
            fg=MUTED,
            font_size=13,
            button_height=42,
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
                button_height=50,
                halign="left",
                on_release=lambda _, f=item: self.start_formula(f, random_mode=False)
            ))

    def start_random(self):
        pool = self.formulas[:]
        random.shuffle(pool)
        self.queue = pool[:10]
        self.queue_index = 0
        self.start_formula(self.queue[0], random_mode=True)

    def start_formula(self, formula, random_mode=False, answer_text=""):
        self.current = formula
        self.random_mode = random_mode
        self.reset_body()
        self.body.add_widget(self.label("ВОСПРОИЗВЕДЕНИЕ ФОРМУЛЫ", 11, GREEN, True, 24))
        self.body.add_widget(self.label(formula["section"].upper(), 11, MUTED, False, 24))
        self.body.add_widget(self.label(formula["name"], 25, INK, True, 54))

        self.body.add_widget(self.label("ТВОЙ ОТВЕТ", 11, MUTED, True, 24))
        self.answer = TextInput(
            text=answer_text,
            hint_text="Введите формулу здесь",
            multiline=False,
            font_size=sp(21),
            foreground_color=INK,
            hint_text_color=MUTED,
            cursor_color=GREEN,
            selection_color=(0, 0.45, 0.2, 0.25),
            background_normal="",
            background_active="",
            background_color=(1, 1, 1, 1),
            padding=[dp(12), dp(14)],
            size_hint_y=None,
            height=dp(62),
            write_tab=False
        )
        self.body.add_widget(self.answer)
        self.feedback = self.label("", 13, GREEN, False, 34)
        self.body.add_widget(self.feedback)

        mode_row = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(48),
            spacing=dp(6)
        )
        scientific_bg = GREEN if self.input_mode == "scientific" else KEY_BG
        scientific_fg = PAPER if self.input_mode == "scientific" else INK
        physical_bg = GREEN if self.input_mode == "physical" else KEY_BG
        physical_fg = PAPER if self.input_mode == "physical" else INK

        mode_row.add_widget(FlatButton(
            text="НАУЧНАЯ",
            bg=scientific_bg,
            fg=scientific_fg,
            font_size=11,
            button_height=46,
            on_release=lambda *_: self.set_input_mode("scientific")
        ))
        mode_row.add_widget(FlatButton(
            text="КЛАВИАТУРА ПК",
            bg=physical_bg,
            fg=physical_fg,
            font_size=11,
            button_height=46,
            on_release=lambda *_: self.set_input_mode("physical")
        ))
        self.body.add_widget(mode_row)

        if self.input_mode == "scientific":
            self.body.add_widget(self.label(
                "Нажимай кнопки — символы появятся в поле ответа.",
                12, MUTED, False, 34
            ))
            self.add_keyboard()
        else:
            self.body.add_widget(self.label(
                "Печатай выражение напрямую. На телефоне откроется системная клавиатура.",
                12, MUTED, False, 42
            ))
            Clock.schedule_once(lambda _dt: self._focus_answer(), 0.15)

        self.body.add_widget(FlatButton(
            text="←  К СПИСКУ ФОРМУЛ",
            bg=PAPER,
            fg=MUTED,
            font_size=13,
            button_height=42,
            halign="left",
            on_release=lambda *_: self.show_catalog(formula["section"])
        ))

        self.set_footer([
            FlatButton(
                text="ПРОВЕРИТЬ ОТВЕТ",
                bg=GREEN,
                fg=PAPER,
                font_size=14,
                button_height=52,
                on_release=lambda *_: self.check_answer()
            ),
            FlatButton(
                text="ОЧИСТИТЬ",
                bg=PAPER,
                fg=INK,
                line_color=LINE,
                font_size=13,
                button_height=52,
                on_release=lambda *_: self.clear_answer()
            )
        ], height=60)

    def _focus_answer(self):
        if self.current is not None and hasattr(self, "answer"):
            self.answer.focus = True

    def set_input_mode(self, mode):
        if mode == self.input_mode or self.current is None:
            return
        current_text = self.answer.text
        self.input_mode = mode
        self.start_formula(
            self.current,
            random_mode=self.random_mode,
            answer_text=current_text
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
            ["a", "b", "x", "="],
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
                    font_size=11 if len(shown) > 4 else 16,
                    button_height=46,
                    on_release=lambda _, k=key: self.insert_key(k)
                ))
        self.body.add_widget(grid)

    def insert_key(self, key):
        if key == "DEL":
            self.answer.do_backspace()
            self.answer.focus = True
            return
        mapping = {
            "−": "-",
            "×": "*",
            "÷": "/",
            "π": "pi",
            "sqrt(": "sqrt(",
        }
        self.answer.insert_text(mapping.get(key, key))
        self.answer.focus = True

    def clear_answer(self):
        self.answer.text = ""
        self.feedback.text = ""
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
                    font_size=14,
                    button_height=52,
                    on_release=lambda *_: self.next_random_formula()
                )
            ], height=60)

    def next_random_formula(self):
        self.queue_index += 1
        if self.queue_index < len(self.queue):
            self.start_formula(self.queue[self.queue_index], random_mode=True)
        else:
            self.reset_body()
            self.body.add_widget(self.label("ТРЕНИРОВКА ЗАВЕРШЕНА", 12, GREEN, True, 28))
            self.body.add_widget(self.label("Все 10 формул пройдены.", 25, INK, True, 52))
            self.set_footer([
                FlatButton(
                    text="НА ГЛАВНУЮ",
                    bg=GREEN,
                    fg=PAPER,
                    font_size=14,
                    button_height=52,
                    on_release=lambda *_: self.show_home()
                )
            ], height=60)

    def on_stop(self):
        self.db.close()


if __name__ == "__main__":
    TrigSwissApp().run()
