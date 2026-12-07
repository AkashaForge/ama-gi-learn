# Copyright (C) 2026 AkashaForge
# SPDX-License-Identifier: AGPL-3.0-or-later


import json
import sqlite3
from pathlib import Path
from kivy.utils import platform
from formulas import FORMULAS


class FormulaDatabase:
    def __init__(self, path=None):
        if path:
            self.path = Path(path)
        elif platform == "android":
            from kivy.app import App
            app = App.get_running_app()
            data_dir = Path(app.user_data_dir) if app else Path(".")
            data_dir.mkdir(parents=True, exist_ok=True)
            self.path = data_dir / "trig_formulas.sqlite3"
        else:
            base = Path(__file__).resolve().parent
            self.path = base / "trig_formulas.sqlite3"

        self.conn = sqlite3.connect(str(self.path))
        self.conn.row_factory = sqlite3.Row
        self._create()
        self._seed()

    def _create(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS formulas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                section TEXT NOT NULL,
                canonical TEXT NOT NULL,
                alternatives TEXT NOT NULL DEFAULT ''
            )
        """)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS progress (
                formula_name TEXT PRIMARY KEY,
                solved_count INTEGER NOT NULL DEFAULT 0,
                wrong_count INTEGER NOT NULL DEFAULT 0
            )
        """)
        self.conn.commit()

    def _seed(self):
        # Automatically inserts new formulas and updates existing ones on app update.
        self.conn.executemany(
            """
            INSERT INTO formulas(name, section, canonical, alternatives)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(name) DO UPDATE SET
                section = excluded.section,
                canonical = excluded.canonical,
                alternatives = excluded.alternatives
            """,
            [(n, s, c, json.dumps(a, ensure_ascii=False)) for n, s, c, a in FORMULAS]
        )
        valid_names = [n for n, _, _, _ in FORMULAS]
        if valid_names:
            placeholders = ",".join("?" for _ in valid_names)
            self.conn.execute(
                f"DELETE FROM formulas WHERE name NOT IN ({placeholders})",
                valid_names
            )
        self.conn.commit()

    def all(self):
        return [dict(r) for r in self.conn.execute("SELECT * FROM formulas ORDER BY section, name")]

    def by_section(self, section):
        if not section:
            return self.all()
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM formulas WHERE section=? ORDER BY name", (section,))]

    def sections(self):
        return [r[0] for r in self.conn.execute("SELECT DISTINCT section FROM formulas ORDER BY section")]

    def record_result(self, formula_name, success):
        if success:
            self.conn.execute("""
                INSERT INTO progress(formula_name, solved_count, wrong_count)
                VALUES (?, 1, 0)
                ON CONFLICT(formula_name) DO UPDATE SET
                    solved_count = solved_count + 1
            """, (formula_name,))
        else:
            self.conn.execute("""
                INSERT INTO progress(formula_name, solved_count, wrong_count)
                VALUES (?, 0, 1)
                ON CONFLICT(formula_name) DO UPDATE SET
                    wrong_count = wrong_count + 1
            """, (formula_name,))
        self.conn.commit()

    def close(self):
        self.conn.close()
