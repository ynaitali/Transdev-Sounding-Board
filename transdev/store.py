"""SQLite immutable run snapshots and append-only human decisions."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from .models import AnalysisRun, ReviewDecision

class Store:
    def __init__(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS reviews (sequence INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs(id), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, payload TEXT NOT NULL)")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path)
        try:
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                yield db
        finally:
            db.close()

    def save(self, run: AnalysisRun):
        with self.connect() as db:
            db.execute("INSERT OR IGNORE INTO runs VALUES (?, ?)", (run.id, run.model_dump_json()))

    def load(self, run_id: str) -> AnalysisRun:
        with self.connect() as db:
            row = db.execute("SELECT payload FROM runs WHERE id=?", (run_id,)).fetchone()
        if row is None:
            raise ValueError("unknown analysis run")
        return AnalysisRun.model_validate_json(row[0])

    def review(self, run_id: str, decision: ReviewDecision):
        run = self.load(run_id)
        if decision.finding_id not in {f.id for f in run.findings}:
            raise ValueError("finding does not belong to run")
        with self.connect() as db:
            db.execute("INSERT INTO reviews(run_id,payload) VALUES (?,?)", (run_id, decision.model_dump_json()))

    def reviews(self, run_id: str) -> list[ReviewDecision]:
        self.load(run_id)
        with self.connect() as db:
            return [ReviewDecision.model_validate_json(row[0]) for row in db.execute(
                "SELECT payload FROM reviews WHERE run_id=? ORDER BY sequence", (run_id,))]

    def list_runs(self) -> list[dict]:
        with self.connect() as db:
            rows = db.execute("SELECT id, payload FROM runs ORDER BY rowid DESC").fetchall()
        return [dict(id=row[0], name=AnalysisRun.model_validate_json(row[1]).scenario.name) for row in rows]
