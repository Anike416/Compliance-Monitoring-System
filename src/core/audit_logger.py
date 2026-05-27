"""
Audit-grade observability and logging system.
Provides complete event tracking, trace management, and compliance audit trails.
"""

import json
import sqlite3
import threading
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from ..utils.data_models import AuditLog


class AuditLogger:
    """Production-grade audit logging with SQLite backend."""

    def __init__(self, db_path: str = "audit_logs.db"):
        """Initialize audit logger with database."""
        self.db_path = db_path
        self._local = threading.local()
        self._init_db()

    def _init_db(self) -> None:
        """Initialize database schema."""
        with self._get_connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_logs (
                    log_id TEXT PRIMARY KEY,
                    timestamp TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    action TEXT NOT NULL,
                    entity_id TEXT,
                    entity_type TEXT,
                    details TEXT,
                    trace_id TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_timestamp
                ON audit_logs(timestamp DESC)
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_trace_id
                ON audit_logs(trace_id)
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_event_type
                ON audit_logs(event_type)
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_actor
                ON audit_logs(actor)
                """
            )
            conn.commit()

    @contextmanager
    def _get_connection(self):
        """Thread-safe database connection."""
        if not hasattr(self._local, "connection") or self._local.connection is None:
            self._local.connection = sqlite3.connect(self.db_path)
        conn = self._local.connection
        try:
            yield conn
        finally:
            pass  # Keep connection open for reuse

    def close(self) -> None:
        """Close database connection gracefully."""
        if hasattr(self._local, "connection") and self._local.connection is not None:
            try:
                self._local.connection.close()
            except Exception:
                pass  # Already closed
            self._local.connection = None

    def log_event(
        self,
        event_type: str,
        actor: str,
        action: str,
        entity_id: str = "",
        entity_type: str = "",
        details: Optional[Dict[str, Any]] = None,
        trace_id: Optional[str] = None,
    ) -> str:
        """Log an audit event."""
        if trace_id is None:
            trace_id = str(uuid4())

        log_entry = AuditLog(
            event_type=event_type,
            actor=actor,
            action=action,
            entity_id=entity_id,
            entity_type=entity_type,
            details=details or {},
            trace_id=trace_id,
        )

        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO audit_logs
                (log_id, timestamp, event_type, actor, action, entity_id, entity_type, details, trace_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    log_entry.log_id,
                    log_entry.timestamp.isoformat(),
                    log_entry.event_type,
                    log_entry.actor,
                    log_entry.action,
                    log_entry.entity_id,
                    log_entry.entity_type,
                    json.dumps(log_entry.details),
                    log_entry.trace_id,
                ),
            )
            conn.commit()

        return trace_id

    def get_trace(self, trace_id: str) -> List[Dict[str, Any]]:
        """Retrieve complete audit trace for a transaction."""
        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT log_id, timestamp, event_type, actor, action, entity_id, entity_type, details
                FROM audit_logs
                WHERE trace_id = ?
                ORDER BY timestamp ASC
                """,
                (trace_id,),
            )
            rows = cursor.fetchall()

        result = []
        for row in rows:
            result.append(
                {
                    "log_id": row[0],
                    "timestamp": row[1],
                    "event_type": row[2],
                    "actor": row[3],
                    "action": row[4],
                    "entity_id": row[5],
                    "entity_type": row[6],
                    "details": json.loads(row[7]),
                }
            )
        return result

    def get_events_by_type(
        self, event_type: str, limit: int = 100, offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Get audit events by type."""
        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT log_id, timestamp, event_type, actor, action, entity_id, entity_type, details, trace_id
                FROM audit_logs
                WHERE event_type = ?
                ORDER BY timestamp DESC
                LIMIT ? OFFSET ?
                """,
                (event_type, limit, offset),
            )
            rows = cursor.fetchall()

        result = []
        for row in rows:
            result.append(
                {
                    "log_id": row[0],
                    "timestamp": row[1],
                    "event_type": row[2],
                    "actor": row[3],
                    "action": row[4],
                    "entity_id": row[5],
                    "entity_type": row[6],
                    "details": json.loads(row[7]),
                    "trace_id": row[8],
                }
            )
        return result

    def get_entity_history(self, entity_id: str) -> List[Dict[str, Any]]:
        """Get complete history of an entity."""
        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT log_id, timestamp, event_type, actor, action, entity_type, details, trace_id
                FROM audit_logs
                WHERE entity_id = ?
                ORDER BY timestamp DESC
                """,
                (entity_id,),
            )
            rows = cursor.fetchall()

        result = []
        for row in rows:
            result.append(
                {
                    "log_id": row[0],
                    "timestamp": row[1],
                    "event_type": row[2],
                    "actor": row[3],
                    "action": row[4],
                    "entity_type": row[5],
                    "details": json.loads(row[6]),
                    "trace_id": row[7],
                }
            )
        return result

    def get_actor_history(self, actor: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get history of actions by an actor."""
        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT log_id, timestamp, event_type, action, entity_id, entity_type, details, trace_id
                FROM audit_logs
                WHERE actor = ?
                ORDER BY timestamp DESC
                LIMIT ?
                """,
                (actor, limit),
            )
            rows = cursor.fetchall()

        result = []
        for row in rows:
            result.append(
                {
                    "log_id": row[0],
                    "timestamp": row[1],
                    "event_type": row[2],
                    "action": row[3],
                    "entity_id": row[4],
                    "entity_type": row[5],
                    "details": json.loads(row[6]),
                    "trace_id": row[7],
                }
            )
        return result

    def get_statistics(self) -> Dict[str, Any]:
        """Get audit log statistics."""
        with self._get_connection() as conn:
            # Total events
            total = conn.execute(
                "SELECT COUNT(*) FROM audit_logs"
            ).fetchone()[0]

            # Events by type
            event_types = conn.execute(
                """
                SELECT event_type, COUNT(*) as count
                FROM audit_logs
                GROUP BY event_type
                """
            ).fetchall()

            # Events by actor
            actors = conn.execute(
                """
                SELECT actor, COUNT(*) as count
                FROM audit_logs
                GROUP BY actor
                ORDER BY count DESC
                LIMIT 10
                """
            ).fetchall()

        return {
            "total_events": total,
            "event_types": {row[0]: row[1] for row in event_types},
            "top_actors": {row[0]: row[1] for row in actors},
        }

    def export_audit_report(
        self, start_time: datetime, end_time: datetime, output_file: str
    ) -> None:
        """Export audit report for compliance."""
        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT log_id, timestamp, event_type, actor, action, entity_id, entity_type, details, trace_id
                FROM audit_logs
                WHERE timestamp BETWEEN ? AND ?
                ORDER BY timestamp ASC
                """,
                (start_time.isoformat(), end_time.isoformat()),
            )
            rows = cursor.fetchall()

        report = {
            "export_timestamp": datetime.utcnow().isoformat(),
            "period_start": start_time.isoformat(),
            "period_end": end_time.isoformat(),
            "total_records": len(rows),
            "events": [],
        }

        for row in rows:
            report["events"].append(
                {
                    "log_id": row[0],
                    "timestamp": row[1],
                    "event_type": row[2],
                    "actor": row[3],
                    "action": row[4],
                    "entity_id": row[5],
                    "entity_type": row[6],
                    "details": json.loads(row[7]),
                    "trace_id": row[8],
                }
            )

        Path(output_file).write_text(json.dumps(report, indent=2))

    def close(self) -> None:
        """Close database connection."""
        if hasattr(self._local, "connection") and self._local.connection:
            self._local.connection.close()
