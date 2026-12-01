"""
Nexora Labs — Monitoring, Structured Logging, Critical Alerts & Blue-Green Telemetry
Covers:
  8. Monitoring (Live structured logs + critical failure alerts via email/webhook/DB)
  9. Blue-Green Rollback Readiness (Slot metadata, readiness draining, uptime/error telemetry)
"""

import json
import logging
import os
import sys
import threading
import time
import urllib.request
from collections import deque
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler

from flask import g, has_request_context

from security import escape_html, new_uuid


START_TIME = time.time()


class _RequestIdFilter(logging.Filter):
    """Attach active Flask request_id (or 'system') to every log record."""

    def filter(self, record):
        if has_request_context():
            record.request_id = getattr(g, "request_id", "req")
        else:
            record.request_id = "system"
        return True


class _RingBufferHandler(logging.Handler):
    """Keep recent formatted logs in memory for live Admin Monitoring visibility."""

    def __init__(self, maxlen: int = 250):
        super().__init__()
        self.buffer: deque[dict] = deque(maxlen=maxlen)
        self._lock = threading.Lock()

    def emit(self, record):
        try:
            entry = {
                "ts": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                "level": record.levelname,
                "request_id": getattr(record, "request_id", "system"),
                "message": record.getMessage(),
            }
            with self._lock:
                self.buffer.appendleft(entry)
        except Exception:
            pass

    def recent(self, limit: int = 80) -> list[dict]:
        with self._lock:
            return list(self.buffer)[:limit]


class MonitoringManager:
    """Centralized structured logging, request telemetry, critical alerting & blue-green state."""

    def __init__(self):
        self.logger = logging.getLogger("nexora")
        self.ring_handler = _RingBufferHandler(maxlen=250)
        self._alerts_buffer: deque[dict] = deque(maxlen=100)
        self._alert_cooldowns: dict[str, float] = {}
        self._lock = threading.Lock()

        self.request_count = 0
        self.pageview_count = 0
        self.error_4xx_count = 0
        self.error_5xx_count = 0
        self.cors_blocked_count = 0
        self.draining = os.environ.get("DRAINING", "0") == "1"

        self.deploy_color = self._resolve_deploy_color()
        self.app_version = self._resolve_app_version()

        self._db_query_fn = None
        self._send_email_fn = None
        self._admin_email = os.environ.get("ADMIN_EMAIL", "nexorainnovationshub@gmail.com")
        self._configure_logging()

    @staticmethod
    def _resolve_deploy_color() -> str:
        raw = (os.environ.get("DEPLOY_COLOR") or "blue").strip().lower()
        return raw if raw in ("blue", "green") else "blue"

    @staticmethod
    def _resolve_app_version() -> str:
        for key in ("APP_VERSION", "RENDER_GIT_COMMIT", "RAILWAY_GIT_COMMIT_SHA", "GIT_COMMIT"):
            val = (os.environ.get(key) or "").strip()
            if val:
                return val[:12] if len(val) > 12 else val
        return "v6.0-production"

    def _configure_logging(self):
        if self.logger.handlers:
            return
        level_name = os.environ.get("LOG_LEVEL", "INFO").upper()
        level = getattr(logging, level_name, logging.INFO)
        self.logger.setLevel(level)
        self.logger.propagate = False

        req_filter = _RequestIdFilter()
        fmt = logging.Formatter(
            "%(asctime)s [%(levelname)s] [req:%(request_id)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        stream_handler = logging.StreamHandler(sys.stdout)
        stream_handler.setLevel(level)
        stream_handler.setFormatter(fmt)
        stream_handler.addFilter(req_filter)
        self.logger.addHandler(stream_handler)

        self.ring_handler.setLevel(level)
        self.ring_handler.addFilter(req_filter)
        self.logger.addHandler(self.ring_handler)

        log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
        try:
            os.makedirs(log_dir, exist_ok=True)
            file_handler = RotatingFileHandler(
                os.path.join(log_dir, "nexora.log"),
                maxBytes=2 * 1024 * 1024,
                backupCount=5,
                encoding="utf-8",
            )
            file_handler.setLevel(level)
            file_handler.setFormatter(fmt)
            file_handler.addFilter(req_filter)
            self.logger.addHandler(file_handler)
        except Exception as exc:
            self.logger.warning(f"File logging unavailable, using stdout + memory buffer: {exc}")

    def attach_callbacks(self, query_db_fn, send_email_fn, admin_email: str):
        """Bind DB persistence and email delivery functions after app initialization."""
        self._db_query_fn = query_db_fn
        self._send_email_fn = send_email_fn
        if admin_email:
            self._admin_email = admin_email

    def record_request(self, status_code: int, is_pageview: bool = False):
        with self._lock:
            self.request_count += 1
            if is_pageview and status_code < 400:
                self.pageview_count += 1
            if 400 <= status_code < 500:
                self.error_4xx_count += 1
            elif status_code >= 500:
                self.error_5xx_count += 1

    def record_cors_block(self):
        with self._lock:
            self.cors_blocked_count += 1

    def set_draining(self, draining: bool):
        with self._lock:
            self.draining = bool(draining)
        self.logger.warning(f"Blue-Green draining state changed: draining={self.draining} slot={self.deploy_color}")

    def trigger_critical_alert(
        self,
        alert_type: str,
        summary: str,
        details: str = "",
        severity: str = "critical",
        cooldown_seconds: int = 300,
        persist_db: bool = True,
    ) -> dict:
        """
        Log a critical failure, persist in memory + DB, and dispatch email/webhook alert
        with per-type cooldown throttling to prevent alert storms.
        """
        now = time.time()
        alert_uuid = new_uuid()
        ts_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

        alert_record = {
            "alert_uuid": alert_uuid,
            "alert_type": alert_type,
            "severity": severity,
            "summary": summary,
            "details": details[:1000] if details else "",
            "acknowledged": False,
            "created_at": ts_str,
        }

        with self._lock:
            self._alerts_buffer.appendleft(alert_record)
            last_sent = self._alert_cooldowns.get(alert_type, 0.0)
            should_notify = (now - last_sent) >= cooldown_seconds
            if should_notify:
                self._alert_cooldowns[alert_type] = now

        log_fn = self.logger.critical if severity == "critical" else self.logger.error
        log_fn(f"[ALERT:{alert_type}] {summary} | {details[:300]}")

        if persist_db and self._db_query_fn and alert_type != "DB_UNREACHABLE":
            try:
                self._db_query_fn(
                    """INSERT INTO system_alerts (alert_uuid, alert_type, severity, summary, details)
                       VALUES (%s, %s, %s, %s, %s) RETURNING id""",
                    (alert_uuid, alert_type[:80], severity[:20], summary[:255], details[:2000]),
                    commit=True,
                )
            except Exception:
                pass

        if should_notify:
            self._dispatch_alert_notifications(alert_record)

        return alert_record

    def _dispatch_alert_notifications(self, alert: dict):
        if self._send_email_fn and self._admin_email:
            subject = f"[NEXORA ALERT • {alert['severity'].upper()}] {alert['alert_type']}: {alert['summary']}"
            body_html = f"""
            <div style="font-family:Inter,Arial,sans-serif;background:#0a0a0d;color:#f5f5f7;padding:20px;border-radius:12px;">
              <h2 style="color:#f87171;margin-top:0;">Critical System Alert — Nexora Labs</h2>
              <p><b>Type:</b> {escape_html(alert['alert_type'])}</p>
              <p><b>Slot / Version:</b> {escape_html(self.deploy_color.upper())} ({escape_html(self.app_version)})</p>
              <p><b>Summary:</b> {escape_html(alert['summary'])}</p>
              <p><b>Details:</b><br/><pre style="white-space:pre-wrap;color:#d4d4d8;">{escape_html(alert['details'])}</pre></p>
              <p style="color:#a1a1aa;font-size:12px;">Alert UUID: {escape_html(alert['alert_uuid'])} • {escape_html(alert['created_at'])}</p>
            </div>
            """
            try:
                self._send_email_fn(self._admin_email, subject, body_html)
            except Exception:
                pass

        webhook_url = (os.environ.get("ALERT_WEBHOOK_URL") or "").strip()
        if webhook_url.startswith(("https://", "http://")):
            payload = {
                "text": f"[NEXORA {alert['severity'].upper()}] {alert['alert_type']}: {alert['summary']}",
                "alert": alert,
                "slot": self.deploy_color,
                "version": self.app_version,
            }
            threading.Thread(
                target=self._post_webhook,
                args=(webhook_url, payload),
                daemon=True,
            ).start()

    @staticmethod
    def _post_webhook(url: str, payload: dict):
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json", "User-Agent": "NexoraMonitoring/1.0"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5):
                pass
        except Exception:
            pass

    def get_snapshot(self, rate_limiter_stats: dict | None = None) -> dict:
        """Return live telemetry, alerts, and recent logs for Admin Monitoring console."""
        with self._lock:
            mem_alerts = list(self._alerts_buffer)
            metrics = {
                "uptime_seconds": int(time.time() - START_TIME),
                "request_count": self.request_count,
                "pageview_count": self.pageview_count,
                "error_4xx_count": self.error_4xx_count,
                "error_5xx_count": self.error_5xx_count,
                "cors_blocked_count": self.cors_blocked_count,
                "deploy_color": self.deploy_color,
                "app_version": self.app_version,
                "draining": self.draining,
            }
        if rate_limiter_stats:
            metrics["rate_limiter"] = rate_limiter_stats

        db_alerts = []
        if self._db_query_fn:
            try:
                rows = self._db_query_fn(
                    """SELECT id, alert_uuid, alert_type, severity, summary, details, acknowledged, created_at
                       FROM system_alerts ORDER BY created_at DESC LIMIT 50"""
                ) or []
                for r in rows:
                    item = dict(r)
                    ca = item.get("created_at")
                    if ca is not None:
                        item["created_at"] = ca.strftime("%Y-%m-%d %H:%M:%S") if hasattr(ca, "strftime") else str(ca)
                    db_alerts.append(item)
            except Exception:
                db_alerts = []

        return {
            "metrics": metrics,
            "alerts": db_alerts if db_alerts else mem_alerts,
            "logs": self.ring_handler.recent(60),
        }
