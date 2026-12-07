# Copyright (C) 2026 AkashaForge
# SPDX-License-Identifier: AGPL-3.0-or-later


import json
import re
from sympy import (
    Symbol, sin, cos, tan, cot, asin, acos, atan, sqrt, pi, sympify,
    simplify, trigsimp, together, expand_trig
)
from sympy.parsing.sympy_parser import (
    parse_expr, standard_transformations, implicit_multiplication_application,
    convert_xor
)

TRANSFORMS = standard_transformations + (
    implicit_multiplication_application, convert_xor
)
SAFE = {
    "sin": sin, "cos": cos, "tan": tan, "cot": cot,
    "asin": asin, "acos": acos, "atan": atan, "sqrt": sqrt,
    "pi": pi, "abs": abs
}
ALLOWED = re.compile(r"^[0-9a-zA-Z_+\-*/().,^ \t]+$")

class FormulaChecker:
    def _parse(self, source):
        source = source.strip().replace("π", "pi").replace("−", "-").replace("×", "*").replace("÷", "/")
        if not source or len(source) > 300 or not ALLOWED.fullmatch(source):
            raise ValueError("Недопустимые символы")
        if "__" in source or "[" in source or "]" in source or "'" in source:
            raise ValueError("Недопустимое выражение")
        local = dict(SAFE)
        for name in set(re.findall(r"\b[a-zA-Z]\w*\b", source)):
            if name not in SAFE:
                local[name] = Symbol(name)
        return parse_expr(source, local_dict=local, transformations=TRANSFORMS,
                          evaluate=True)

    def check(self, user_text, formula):
        if not user_text.strip():
            return False, "Введите формулу."
        try:
            target = self._parse(formula["canonical"])
            candidates = [target]
            candidates.extend(self._parse(x) for x in json.loads(formula["alternatives"] or "[]"))
            answer = self._parse(user_text)
            for candidate in candidates:
                delta = answer - candidate
                try:
                    if simplify(trigsimp(expand_trig(delta))) == 0:
                        return True, "ВЕРНО  /  Формула совпадает."
                except Exception:
                    if simplify(delta) == 0:
                        return True, "ВЕРНО  /  Формула совпадает."
            return False, "НЕВЕРНО  /  Проверьте знаки и скобки."
        except Exception:
            return False, "Не удалось разобрать запись. Используйте клавиатуру."
