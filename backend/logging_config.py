"""
構造化ログ設定
JSON形式のログ出力（CloudWatch Logs対応）
"""

import logging
import json
import os
import sys
from datetime import datetime, timezone

LEVEL_COLORS = {
    "DEBUG": "\033[36m",  # cyan
    "INFO": "\033[32m",  # green
    "WARNING": "\033[33m",  # yellow
    "ERROR": "\033[31m",  # red
    "CRITICAL": "\033[35m",  # magenta
}
RESET = "\033[0m"
BOLD = "\033[1m"


class ColorFormatter(logging.Formatter):
    """Human-readable colored formatter for local development."""

    FMT = "%(asctime)s  {bold}{color}%(levelname)-8s{reset}  %(name)s  %(message)s"

    def format(self, record: logging.LogRecord) -> str:
        color = LEVEL_COLORS.get(record.levelname, "")
        fmt = self.FMT.format(bold=BOLD, color=color, reset=RESET)
        formatter = logging.Formatter(fmt, datefmt="%H:%M:%S")
        return formatter.format(record)


class JsonFormatter(logging.Formatter):
    """JSON形式のログフォーマッター（CloudWatch Logs対応）"""

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        if record.exc_info and record.exc_info[1]:
            log_entry["exception"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else None,
                "message": str(record.exc_info[1]),
                "traceback": self.formatException(record.exc_info),
            }

        # 追加フィールド（extra で渡された値）
        for key in (
            "request_id",
            "user_id",
            "method",
            "path",
            "status_code",
            "duration_ms",
        ):
            if hasattr(record, key):
                log_entry[key] = getattr(record, key)

        return json.dumps(log_entry, ensure_ascii=False)


def setup_logging(log_level: str = "INFO") -> None:
    """
    アプリケーション全体のログ設定を初期化

    Args:
        log_level: ログレベル (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    level = getattr(logging, log_level.upper(), logging.INFO)

    # ルートロガー設定
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # 既存ハンドラーをクリア（重複防止）
    root_logger.handlers.clear()

    # JSON フォーマッターでstdoutに出力
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)
    if os.getenv("LOG_FORMAT", "json").lower() == "color":
        handler.setFormatter(ColorFormatter())
    else:
        handler.setFormatter(JsonFormatter())

    root_logger.addHandler(handler)

    # uvicorn のログレベルも合わせる
    for logger_name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        uv_logger = logging.getLogger(logger_name)
        uv_logger.setLevel(level)
        uv_logger.handlers.clear()
        uv_logger.addHandler(handler)
        uv_logger.propagate = False

    logging.info("ログ設定を初期化しました (level=%s)", log_level.upper())
