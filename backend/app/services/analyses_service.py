import json
import uuid
from datetime import UTC, datetime
from typing import Any

from app.services.db import DatabaseBackend


class AnalysesService:
    """SQLite/PostgreSQL-backed per-user persistence for BriefReady analyses."""

    def __init__(
        self,
        db_path: str | None = None,
        database_url: str | None = None,
    ) -> None:
        self.db = DatabaseBackend(db_path=db_path, database_url=database_url)
        self.db_path = self.db.db_path
        self.dialect = self.db.dialect
        self._init_db()

    def _init_db(self) -> None:
        with self.db.connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS analyses (
                    id TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    analysis_type TEXT NOT NULL DEFAULT 'standard',
                    source_text TEXT NOT NULL,
                    analysis_json TEXT NOT NULL,
                    edited_brief_json TEXT,
                    deliverables_json TEXT NOT NULL DEFAULT '[]',
                    question_states_json TEXT NOT NULL DEFAULT '{}',
                    conflict_states_json TEXT NOT NULL DEFAULT '{}',
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
                """
            )
            if self.dialect == "postgresql":
                conn.execute(
                    "ALTER TABLE analyses ADD COLUMN IF NOT EXISTS conflict_states_json TEXT NOT NULL DEFAULT '{}'"
                )
            else:
                cols = {
                    row["name"]
                    for row in conn.execute("PRAGMA table_info(analyses)").fetchall()
                }
                if "conflict_states_json" not in cols:
                    conn.execute(
                        "ALTER TABLE analyses ADD COLUMN conflict_states_json TEXT NOT NULL DEFAULT '{}'"
                    )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_analyses_user_created
                ON analyses (user_id, created_at DESC)
                """
            )
            conn.commit()

    @staticmethod
    def _get_row_field(row: Any, key: str, default: Any = None) -> Any:
        """Safely read an optional column from sqlite3.Row or dict_row."""
        try:
            return row[key]
        except (KeyError, IndexError):
            return default

    @staticmethod
    def _row_to_record(row: Any) -> dict[str, Any]:
        raw_conflicts = AnalysesService._get_row_field(row, "conflict_states_json", "{}")
        return {
            "id": row["id"],
            "createdAt": row["created_at"],
            "updatedAt": row["updated_at"],
            "analysisType": row["analysis_type"],
            "sourceText": row["source_text"],
            "analysis": json.loads(row["analysis_json"]),
            "editedBrief": (
                json.loads(row["edited_brief_json"])
                if row["edited_brief_json"] is not None
                else None
            ),
            "deliverables": json.loads(row["deliverables_json"]),
            "questionStates": json.loads(row["question_states_json"]),
            "conflictStates": json.loads(raw_conflicts or "{}"),
        }

    def list_for_user(
        self, user_id: int, limit: int = 50, offset: int = 0
    ) -> tuple[list[dict[str, Any]], int]:
        """Return paginated analyses owned strictly by user_id."""
        safe_limit = max(1, min(int(limit), 100))
        safe_offset = max(0, int(offset))
        with self.db.connect() as conn:
            total_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM analyses WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            total = int(total_row["cnt"]) if total_row else 0

            rows = conn.execute(
                """
                SELECT * FROM analyses
                WHERE user_id = ?
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                (user_id, safe_limit, safe_offset),
            ).fetchall()
        return [self._row_to_record(r) for r in rows], total

    def get_for_user(self, user_id: int, analysis_id: str) -> dict[str, Any] | None:
        """Return a single analysis only if it belongs to user_id."""
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM analyses WHERE id = ? AND user_id = ?",
                (analysis_id, user_id),
            ).fetchone()
        return self._row_to_record(row) if row is not None else None

    def create_for_user(self, user_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        """Create and persist a new analysis record owned by user_id."""
        now = datetime.now(UTC).isoformat()
        record_id = str(uuid.uuid4())
        created_at = str(payload.get("createdAt") or now)
        analysis_type = str(payload.get("analysisType") or "standard")
        source_text = str(payload.get("sourceText") or "")
        analysis = payload.get("analysis") or {}
        edited_brief = payload.get("editedBrief")
        if edited_brief is None and isinstance(analysis, dict):
            edited_brief = analysis.get("project_brief")

        deliverables = payload.get("deliverables")
        if deliverables is None and isinstance(analysis, dict):
            deliverables = [
                {"id": f"del-{idx}", **d, "status": d.get("status", "pending")}
                for idx, d in enumerate(analysis.get("deliverables") or [])
            ]
        deliverables = deliverables if isinstance(deliverables, list) else []
        question_states = payload.get("questionStates")
        question_states = question_states if isinstance(question_states, dict) else {}
        conflict_states = payload.get("conflictStates")
        conflict_states = conflict_states if isinstance(conflict_states, dict) else {}

        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO analyses (
                    id, user_id, created_at, updated_at, analysis_type,
                    source_text, analysis_json, edited_brief_json,
                    deliverables_json, question_states_json, conflict_states_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record_id,
                    user_id,
                    created_at,
                    now,
                    analysis_type,
                    source_text,
                    json.dumps(analysis),
                    json.dumps(edited_brief) if edited_brief is not None else None,
                    json.dumps(deliverables),
                    json.dumps(question_states),
                    json.dumps(conflict_states),
                ),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM analyses WHERE id = ? AND user_id = ?",
                (record_id, user_id),
            ).fetchone()
        return self._row_to_record(row)

    def create_idempotent_for_user(
        self, user_id: int, record_id: str, payload: dict[str, Any]
    ) -> bool:
        """Insert a record with a deterministic ID if absent; safe across concurrent processes."""
        now = datetime.now(UTC).isoformat()
        created_at = str(payload.get("createdAt") or now)
        analysis_type = str(payload.get("analysisType") or "standard")
        source_text = str(payload.get("sourceText") or "")
        analysis = payload.get("analysis") or {}
        edited_brief = payload.get("editedBrief")
        if edited_brief is None and isinstance(analysis, dict):
            edited_brief = analysis.get("project_brief")

        deliverables = payload.get("deliverables")
        if deliverables is None and isinstance(analysis, dict):
            deliverables = [
                {"id": f"del-{idx}", **d, "status": d.get("status", "pending")}
                for idx, d in enumerate(analysis.get("deliverables") or [])
            ]
        deliverables = deliverables if isinstance(deliverables, list) else []
        question_states = payload.get("questionStates")
        question_states = question_states if isinstance(question_states, dict) else {}
        conflict_states = payload.get("conflictStates")
        conflict_states = conflict_states if isinstance(conflict_states, dict) else {}

        if self.dialect == "postgresql":
            sql = """
                INSERT INTO analyses (
                    id, user_id, created_at, updated_at, analysis_type,
                    source_text, analysis_json, edited_brief_json,
                    deliverables_json, question_states_json, conflict_states_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (id) DO NOTHING
            """
        else:
            sql = """
                INSERT OR IGNORE INTO analyses (
                    id, user_id, created_at, updated_at, analysis_type,
                    source_text, analysis_json, edited_brief_json,
                    deliverables_json, question_states_json, conflict_states_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """

        with self.db.connect() as conn:
            cursor = conn.execute(
                sql,
                (
                    record_id,
                    user_id,
                    created_at,
                    now,
                    analysis_type,
                    source_text,
                    json.dumps(analysis),
                    json.dumps(edited_brief) if edited_brief is not None else None,
                    json.dumps(deliverables),
                    json.dumps(question_states),
                    json.dumps(conflict_states),
                ),
            )
            conn.commit()
            return cursor.rowcount > 0

    def update_for_user(
        self, user_id: int, analysis_id: str, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        """Update mutable fields of an analysis only if owned by user_id."""
        with self.db.connect() as conn:
            existing = conn.execute(
                "SELECT * FROM analyses WHERE id = ? AND user_id = ?",
                (analysis_id, user_id),
            ).fetchone()
            if existing is None:
                return None

            now = datetime.now(UTC).isoformat()
            edited_brief_json = (
                json.dumps(updates["editedBrief"])
                if "editedBrief" in updates and updates["editedBrief"] is not None
                else (
                    None
                    if "editedBrief" in updates and updates["editedBrief"] is None
                    else existing["edited_brief_json"]
                )
            )
            deliverables_json = (
                json.dumps(updates["deliverables"])
                if "deliverables" in updates and isinstance(updates["deliverables"], list)
                else existing["deliverables_json"]
            )
            question_states_json = (
                json.dumps(updates["questionStates"])
                if "questionStates" in updates and isinstance(updates["questionStates"], dict)
                else existing["question_states_json"]
            )
            existing_conflicts = self._get_row_field(
                existing, "conflict_states_json", "{}"
            )
            conflict_states_json = (
                json.dumps(updates["conflictStates"])
                if "conflictStates" in updates and isinstance(updates["conflictStates"], dict)
                else existing_conflicts
            )

            conn.execute(
                """
                UPDATE analyses
                SET updated_at = ?,
                    edited_brief_json = ?,
                    deliverables_json = ?,
                    question_states_json = ?,
                    conflict_states_json = ?
                WHERE id = ? AND user_id = ?
                """,
                (
                    now,
                    edited_brief_json,
                    deliverables_json,
                    question_states_json,
                    conflict_states_json,
                    analysis_id,
                    user_id,
                ),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM analyses WHERE id = ? AND user_id = ?",
                (analysis_id, user_id),
            ).fetchone()
        return self._row_to_record(row) if row is not None else None

    def delete_for_user(self, user_id: int, analysis_id: str) -> bool:
        """Delete a single analysis only if owned by user_id."""
        with self.db.connect() as conn:
            cursor = conn.execute(
                "DELETE FROM analyses WHERE id = ? AND user_id = ?",
                (analysis_id, user_id),
            )
            conn.commit()
            return cursor.rowcount > 0

    def delete_all_for_user(self, user_id: int) -> int:
        """Delete all analyses belonging strictly to user_id."""
        with self.db.connect() as conn:
            cursor = conn.execute(
                "DELETE FROM analyses WHERE user_id = ?",
                (user_id,),
            )
            conn.commit()
            return cursor.rowcount
