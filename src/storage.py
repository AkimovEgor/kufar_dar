import sqlite3
from pathlib import Path


class Storage:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS seen_ads (
                    ad_id INTEGER PRIMARY KEY,
                    list_time TEXT,
                    first_seen_at TEXT NOT NULL DEFAULT (datetime('now'))
                )
                """
            )
            conn.commit()

    def is_empty(self) -> bool:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM seen_ads").fetchone()
            return row["cnt"] == 0

    def has_ad(self, ad_id: int) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM seen_ads WHERE ad_id = ?",
                (ad_id,),
            ).fetchone()
            return row is not None

    def add_ads(self, ads: list[tuple[int, str]]) -> None:
        if not ads:
            return
        with self._connect() as conn:
            conn.executemany(
                "INSERT OR IGNORE INTO seen_ads (ad_id, list_time) VALUES (?, ?)",
                ads,
            )
            conn.commit()

    def filter_new(self, ad_ids: list[int]) -> list[int]:
        if not ad_ids:
            return []
        placeholders = ",".join("?" * len(ad_ids))
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT ad_id FROM seen_ads WHERE ad_id IN ({placeholders})",
                ad_ids,
            ).fetchall()
        seen = {row["ad_id"] for row in rows}
        return [ad_id for ad_id in ad_ids if ad_id not in seen]
