import sqlite3
from pathlib import Path
from formulas import FORMULAS

class FormulaDatabase:
    def __init__(self, path=None):
        base = Path(__file__).resolve().parent
        self.path = Path(path) if path else base / "trig_formulas.sqlite3"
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
        self.conn.commit()

    def _seed(self):
        import json
        existing = self.conn.execute("SELECT COUNT(*) FROM formulas").fetchone()[0]
        if existing:
            return
        self.conn.executemany(
            "INSERT INTO formulas(name, section, canonical, alternatives) VALUES (?, ?, ?, ?)",
            [(n, s, c, json.dumps(a, ensure_ascii=False)) for n, s, c, a in FORMULAS]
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

    def close(self):
        self.conn.close()
