from __future__ import annotations

from pathlib import Path

import mysql.connector
from mysql.connector import MySQLConnection

from app.config import AppConfig


def get_connection(config: AppConfig, include_database: bool = True) -> MySQLConnection:
    kwargs = {
        "host": config.host,
        "port": config.port,
        "user": config.user,
        "password": config.password,
        "charset": "utf8mb4",
        "use_unicode": True,
    }
    if include_database:
        kwargs["database"] = config.database
    return mysql.connector.connect(**kwargs)


def parse_sql_script(script_text: str) -> list[str]:
    statements: list[str] = []
    buffer: list[str] = []

    for raw_line in script_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("--"):
            continue
        buffer.append(raw_line)
        if line.endswith(";"):
            statement = "\n".join(buffer).strip()
            if statement.endswith(";"):
                statement = statement[:-1].strip()
            if statement:
                statements.append(statement)
            buffer = []

    if buffer:
        statement = "\n".join(buffer).strip()
        if statement:
            statements.append(statement)
    return statements


def run_sql_file(connection: MySQLConnection, sql_path: Path) -> None:
    script = sql_path.read_text(encoding="utf-8")
    statements = parse_sql_script(script)
    cursor = connection.cursor()
    try:
        for statement in statements:
            cursor.execute(statement)
        connection.commit()
    finally:
        cursor.close()
