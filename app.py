import json
import random
import time

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import platform

from checker import FormulaChecker
from database import FormulaDatabase
from ui_native import (
    ACHIEVEMENTS, FONT_MATH, FONT_UI, THEMES,
    HeaderPill, TapButton, ThinProgress, pretty_math, raw_math
)


class AchievementRow(BoxLayout):
    """Чистая двухуровневая карточка достижения."""

    def __init__(self, theme, title, desc, unlocked, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(66),
            padding=[dp(14), dp(10)],
            spacing=dp(12),
            **kwargs
        )
        bg = theme["ok_bg"] if unlocked else theme["card"]
        with self.canvas.before:
            Color(*bg)
            self._r = RoundedRectangle(radius=[dp(14)], segments=24)
        self.bind(pos=self._sync, size=self._sync)

        badge = Label(
            text="✓" if unlocked else "○", font_name=FONT_UI, font_size=sp(16), bold=True,
            color=theme["ok_fg"] if unlocked else theme["muted"], size_hint_x=None, width=dp(22),
            halign="center", valign="middle"
        )
        self.add_widget(badge)

        col = BoxLayout(orientation="vertical", spacing=dp(2))
        t_lbl = Label(text=title, font_name=FONT_UI, font_size=sp(14), bold=True, color=theme["ink"] if unlocked else theme["muted"], halign="left", valign="bottom")
        t_lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        d_lbl = Label(text=desc, font_name=FONT_UI, font_size=sp(12), color=theme["muted"], halign="left", valign="top")
        d_lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        col.add_widget(t_lbl)
        col.add_widget(d_lbl)
        self.add_widget(col)

    def _sync(self, *_):
        self._r.pos = self.pos
        self._r.size = self.size
class TrigNativeApp(App):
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

        self.stage = FloatLayout()
        self.root_box = BoxLayout(orientation="vertical", padding=[dp(16), dp(26), dp(16), dp(14)], spacing=dp(10))
        self.header_box = BoxLayout(size_hint_y=None, height=dp(44))
        self.root_box.add_widget(self.header_box)

        self.body_scroll = ScrollView(do_scroll_x=False, bar_width=dp(3), scroll_type=["bars", "content"])
        self.scroll_anchor = AnchorLayout(anchor_x="center", anchor_y="top", size_hint_y=None)
        self.body = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
        self.body.bind(minimum_height=self._sync_scroll_height)
        self.body_scroll.bind(height=self._sync_scroll_height)

        self.scroll_anchor.add_widget(self.body)
        self.body_scroll.add_widget(self.scroll_anchor)
        self.root_box.add_widget(self.body_scroll)

        self.footer = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(0), spacing=dp(8))
        self.root_box.add_widget(self.footer)
        self.stage.add_widget(self.root_box)

        self.toast_box = AnchorLayout(anchor_x="center", anchor_y="top", padding=[dp(16), dp(22), dp(16), 0])
        self.stage.add_widget(self.toast_box)

        self._register_android_back_callback()
        self.rebuild_header()
        self.show_home()
        return self.stage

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
        if code in self._unlocked_set():
            return
        self.db.conn.execute("INSERT INTO achievements(code, unlocked_at) VALUES(?, ?)", (code, int(time.time())))
        self.db.conn.commit()
        title = next((t for c, t, _ in ACHIEVEMENTS if c == code), code)
        self._show_toast(f"Достижение: {title}")

    def _show_toast(self, text):
        self.toast_box.clear_widgets()
        pill = TapButton(self.T, tone="primary", text=text, font_size=13, bold=True, button_height=38, radius=19, size_hint=(None, None), width=min(Window.width - dp(32), dp(310)))
        pill.opacity = 0.0
        self.toast_box.add_widget(pill)
        anim = Animation(opacity=1.0, duration=0.2) + Animation(opacity=1.0, duration=2.0) + Animation(opacity=0.0, duration=0.25)
        anim.bind(on_complete=lambda *_: self.toast_box.clear_widgets())
        anim.start(pill)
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
            height=dp(height if height is not None else size * 1.6), **kwargs
        )
        w.bind(size=lambda inst, val: setattr(inst, "text_size", (max(dp(1), val[0]), None)))
        return w

    def rebuild_header(self):
        self.header_box.clear_widgets()
        row = BoxLayout(orientation="horizontal", spacing=dp(8))
        row.add_widget(self.label("TRIG.", 24, self.T["ink"], True, 40))
        row.add_widget(Widget())
        streak = self._get_stat("streak")
        unlocked = len(self._unlocked_set())
        row.add_widget(HeaderPill(self.T, "bolt", str(streak), width_dp=60))
        row.add_widget(HeaderPill(self.T, "trophy", f"{unlocked}/{len(ACHIEVEMENTS)}", width_dp=76, on_release=lambda *_: self.show_achievements()))
        row.add_widget(HeaderPill(self.T, "sun" if self.theme_name == "dark" else "moon", width_dp=38, on_release=lambda *_: self.toggle_theme()))
        self.header_box.add_widget(row)

    def reset_body(self):
        self.body.clear_widgets()
        self.body_scroll.scroll_y = 1.0
        self.body.opacity = 0.0
        Animation(opacity=1.0, duration=0.18, t="out_quad").start(self.body)

    def set_footer(self, widgets, height=52):
        self.footer.clear_widgets()
        self.footer.height = dp(height if widgets else 0)
        for w in widgets:
            self.footer.add_widget(w)

    def _solved_map(self):
        return {r["formula_name"]: r["solved_count"] for r in self.db.conn.execute("SELECT formula_name, solved_count FROM progress").fetchall()}

    def show_home(self):
        self.screen_state, self.current, self.current_section = "home", None, None
        self.set_footer([])
        self.reset_body()
        solved = self._solved_map()
        total = len(self.formulas)
        mastered = sum(1 for f in self.formulas if solved.get(f["name"], 0) > 0)

        self.body.add_widget(self.label(f"Освоено {mastered} из {total}", 26, self.T["ink"], True, 36))
        self.body.add_widget(ThinProgress(self.T, mastered / total if total else 0))

        actions = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        actions.add_widget(TapButton(self.T, tone="primary", text="Случайные 10", font_size=14, bold=True, button_height=50, radius=14, on_release=lambda *_: self.start_random()))
        actions.add_widget(TapButton(self.T, tone="card", text="Все формулы", font_size=14, button_height=50, radius=14, on_release=lambda *_: self.show_catalog()))
        self.body.add_widget(actions)

        self.body.add_widget(self.label("Разделы", 13, self.T["muted"], True, 24))
        for sec in self.db.sections():
            items = self.db.by_section(sec)
            done = sum(1 for f in items if solved.get(f["name"], 0) > 0)
            self.body.add_widget(TapButton(self.T, tone="card", text=f"{sec}  ({done}/{len(items)})", font_size=15, button_height=50, radius=14, halign="left", on_release=lambda _, s=sec: self.show_catalog(s)))

    def show_achievements(self):
        self.screen_state = "achievements"
        self.set_footer([])
        self.reset_body()
        unlocked = self._unlocked_set()
        self.body.add_widget(TapButton(self.T, tone="ghost", text="←  Назад", font_size=14, bold=True, button_height=36, halign="left", pad_x=0, on_release=lambda *_: self.show_home()))
        self.body.add_widget(self.label(f"Достижения ({len(unlocked)}/{len(ACHIEVEMENTS)})", 24, self.T["ink"], True, 36))
        for code, title, desc in ACHIEVEMENTS:
            self.body.add_widget(AchievementRow(self.T, title, desc, code in unlocked))

    def show_catalog(self, section=None):
        self.screen_state, self.current, self.current_section = "catalog", None, section
        self.set_footer([])
        self.reset_body()
        solved = self._solved_map()
        self.body.add_widget(TapButton(self.T, tone="ghost", text="←  Назад", font_size=14, bold=True, button_height=36, halign="left", pad_x=0, on_release=lambda *_: self.show_home()))
        self.body.add_widget(self.label(section or "Все формулы", 24, self.T["ink"], True, 36))
        for item in (self.db.by_section(section) if section else self.formulas):
            mark = "✓  " if solved.get(item["name"], 0) > 0 else ""
            self.body.add_widget(TapButton(self.T, tone="card", text=f"{mark}{item['name']}", font_size=15, button_height=50, radius=14, halign="left", on_release=lambda _, f=item: self.start_formula(f, False, "", section)))
    def start_random(self):
        pool = self.formulas[:]
        random.shuffle(pool)
        self.queue, self.queue_index, self.round_clean, self.round_start = pool[:10], 0, 0, time.monotonic()
        self.start_formula(self.queue[0], True)

    def start_formula(self, formula, random_mode=False, answer_text="", section_back=None):
        self.screen_state, self.current, self.random_mode, self.used_hint = "formula", formula, random_mode, False
        self.current_section = section_back if section_back is not None else formula["section"]
        self.reset_body()
        self.body.add_widget(TapButton(self.T, tone="ghost", text="←  На главную" if random_mode else "←  К списку", font_size=14, bold=True, button_height=36, halign="left", pad_x=0, on_release=(lambda *_: self.show_home()) if random_mode else (lambda *_: self.show_catalog(self.current_section))))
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
            background_normal="", background_active="", background_color=self.T["card"],
            padding=[dp(12), dp(14)], size_hint_y=None, height=dp(54), write_tab=False
        )
        self.body.add_widget(self.answer)
        self.feedback = self.label("", 13, self.T["muted"], False, 24)
        self.body.add_widget(self.feedback)

        mode_row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        mode_row.add_widget(TapButton(self.T, tone="primary" if is_sci else "func", text="Научная", font_size=13, bold=is_sci, button_height=40, radius=10, on_release=lambda *_: self.set_input_mode("scientific")))
        mode_row.add_widget(TapButton(self.T, tone="primary" if not is_sci else "func", text="Системная", font_size=13, bold=not is_sci, button_height=40, radius=10, on_release=lambda *_: self.set_input_mode("physical")))
        self.body.add_widget(mode_row)

        if is_sci:
            keys = [["7", "8", "9", "DEL"], ["4", "5", "6", "("], ["1", "2", "3", ")"], ["0", ".", "+", "−"], ["·", "÷", "²", "π"], ["sin(", "cos(", "tan(", "cot("], ["√(", "asin(", "acos(", "atan("], ["a", "b", "x", "^"]]
            grid = GridLayout(cols=4, spacing=dp(5), size_hint_y=None, row_default_height=dp(44), row_force_default=True)
            grid.bind(minimum_height=grid.setter("height"))
            for row in keys:
                for k in row:
                    tone = "func" if k in ("sin(", "cos(", "tan(", "cot(", "√(", "asin(", "acos(", "atan(", "DEL") else "key"
                    grid.add_widget(TapButton(self.T, tone=tone, font_name=FONT_MATH, text=k, font_size=14, button_height=44, radius=10, on_release=lambda _, key=k: self._insert_key(key)))
            self.body.add_widget(grid)
        else:
            Clock.schedule_once(lambda _dt: self._focus_answer(), 0.15)

        self.set_footer([
            TapButton(self.T, tone="primary", text="Проверить", font_size=14, bold=True, button_height=50, size_hint_x=0.46, radius=14, on_release=lambda *_: self.check_answer()),
            TapButton(self.T, tone="card", text="Ответ", font_size=13, button_height=50, size_hint_x=0.27, radius=14, on_release=lambda *_: self.reveal_answer()),
            TapButton(self.T, tone="card", text="Сброс", font_size=13, button_height=50, size_hint_x=0.27, radius=14, on_release=lambda *_: self.clear_answer()),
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
        self.feedback.color = self.T["ok_fg"] if ok else self.T["err_fg"]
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
                self._evaluate_achievements()
                self.rebuild_header()
            if self.random_mode:
                self.set_footer([TapButton(self.T, tone="primary", text="Далее  →", font_size=14, bold=True, button_height=50, radius=14, on_release=lambda *_: self.next_random_formula())], height=52)
        else:
            self.db.record_result(self.current["name"], False)
            self._set_stat("streak", 0)
            self.rebuild_header()
            x0 = self.answer.x
            (Animation(x=x0 - dp(6), duration=0.04) + Animation(x=x0 + dp(6), duration=0.04) + Animation(x=x0, duration=0.04)).start(self.answer)

    def next_random_formula(self):
        self.queue_index += 1
        self.start_formula(self.queue[self.queue_index], True) if self.queue_index < len(self.queue) else self.show_finished()

    def show_finished(self):
        self.screen_state = "finished"
        self.reset_body()
        elapsed = int(time.monotonic() - self.round_start)
        self._evaluate_achievements(True, elapsed)
        self.rebuild_header()
        self.body.add_widget(self.label("Сет завершён", 14, self.T["muted"], False, 24))
        self.body.add_widget(self.label(f"{self.round_clean} из {len(self.queue)} чисто", 28, self.T["ink"], True, 42))
        self.body.add_widget(self.label(f"Время: {elapsed // 60} мин {elapsed % 60} сек", 15, self.T["muted"], False, 24))
        self.set_footer([TapButton(self.T, tone="primary", text="На главную", font_size=14, bold=True, button_height=50, radius=14, on_release=lambda *_: self.show_home())], height=52)

    def on_stop(self):
        self.db.close()


if __name__ == "__main__":
    TrigNativeApp().run()
