# -*- coding: utf-8 -*-
"""MySQL database tool functions.

Provides execute_sql and test_mysql_connection tools backed by
a connection pool (PooledDB) configured through the QwenPaw UI.
Supports multiple named database connections.
"""

import logging
import re
from typing import Any, Dict, List, Optional, Tuple

import pymysql
from .message import TextBlock
from .tool import ToolResponse
from dbutils.pooled_db import PooledDB
from qwenpaw.plugins import get_tool_config

logger = logging.getLogger(__name__)

_TOOL_NAME_EXECUTE = "execute_sql"
_TOOL_NAME_TEST = "test_mysql_connection"
_CONNECTION_NAMES = ["db1", "db2", "db3", "db4"]

_DANGEROUS_KEYWORDS = [
    "drop", "delete", "truncate", "alter",
    "update", "insert", "replace", "create", "rename",
]
_DANGEROUS_PATTERNS = [re.compile(rf"\b{kw}\b") for kw in _DANGEROUS_KEYWORDS]

_pool_cache: Dict[str, PooledDB] = {}


def _connection_fields(prefix: str) -> Tuple[str, ...]:
    return (
        f"{prefix}_name", f"{prefix}_description", f"{prefix}_host",
        f"{prefix}_port", f"{prefix}_user", f"{prefix}_password",
        f"{prefix}_database", f"{prefix}_charset",
    )


def _list_connections(config: dict) -> List[Dict[str, Any]]:
    connections = []
    for prefix in _CONNECTION_NAMES:
        name = config.get(f"{prefix}_name", "").strip()
        if not name:
            continue
        if not config.get(f"{prefix}_host"):
            continue
        conn = {
            "name": name,
            "description": config.get(f"{prefix}_description", "").strip(),
            "host": config[f"{prefix}_host"],
            "port": config.get(f"{prefix}_port", 3306),
            "user": config.get(f"{prefix}_user", ""),
            "password": config.get(f"{prefix}_password", ""),
            "database": config.get(f"{prefix}_database", ""),
            "charset": config.get(f"{prefix}_charset", "utf8mb4"),
        }
        connections.append(conn)
    return connections


def _find_connection(config: dict, connection_name: str) -> Optional[Dict[str, Any]]:
    for conn in _list_connections(config):
        if conn["name"] == connection_name:
            return conn
        if connection_name == "default" and conn["name"] in ("default", "db1"):
            return conn
    return None


def _available_connections(config: dict) -> str:
    conns = _list_connections(config)
    if not conns:
        return "none configured"
    lines = []
    for c in conns:
        desc = c.get("description", "")
        if desc:
            lines.append(f"  - {c['name']}: {desc}")
        else:
            lines.append(f"  - {c['name']}")
    return "\n".join(lines)


def _host_fingerprint(conn: dict) -> str:
    parts = (
        str(conn.get("host", "")),
        str(conn.get("port", "")),
        str(conn.get("user", "")),
        str(conn.get("charset", "utf8mb4")),
    )
    return ":".join(parts)


def _get_pool(conn: dict, global_config: dict) -> PooledDB:
    fingerprint = _host_fingerprint(conn)
    if fingerprint in _pool_cache:
        return _pool_cache[fingerprint]

    pool = PooledDB(
        creator=pymysql,
        maxconnections=int(global_config.get("pool_max_connections", 10)),
        mincached=int(global_config.get("pool_min_cached", 2)),
        maxcached=int(global_config.get("pool_max_connections", 10)),
        blocking=True,
        host=conn["host"],
        port=int(conn["port"]),
        user=conn["user"],
        password=conn["password"],
        database="",
        charset=conn.get("charset", "utf8mb4"),
        connect_timeout=int(global_config.get("pool_timeout", 30)),
        autocommit=True,
    )
    _pool_cache[fingerprint] = pool
    logger.info(
        "Created connection pool for %s@%s:%s",
        conn["user"], conn["host"], conn["port"],
    )
    return pool


def _is_dangerous(sql: str) -> Optional[str]:
    stripped = sql.strip()
    if not stripped:
        return "empty statement"

    lower = stripped.lower()

    allowed_prefixes = ("select", "with", "show", "describe", "explain")
    if not any(lower.startswith(p) for p in allowed_prefixes):
        return "statement must begin with SELECT, WITH, SHOW, DESCRIBE, or EXPLAIN"

    for pattern, kw in zip(_DANGEROUS_PATTERNS, _DANGEROUS_KEYWORDS):
        if pattern.search(lower):
            return kw

    return None


async def execute_sql(sql: str, connection_name: str = "default") -> ToolResponse:
    """Execute a SELECT query on a configured MySQL database.

    Only read-only statements are allowed (SELECT, WITH, SHOW,
    DESCRIBE, EXPLAIN). All DDL/DML operations are blocked.

    Args:
        sql (str):
            The SQL query to execute. Must be a SELECT,
            WITH, SHOW, DESCRIBE, or EXPLAIN statement.
        connection_name (str, optional):
            Which configured database connection to use.
            Defaults to "default".

    Returns:
        ToolResponse:
            Query results as a list of rows, or an error message.
    """
    config = get_tool_config(_TOOL_NAME_EXECUTE)
    if not config:
        return ToolResponse(
            content=[TextBlock(type="text", text="Error: Tool not configured. Please set your MySQL connection parameters in the tool settings.")],
        )

    conn = _find_connection(config, connection_name)
    if not conn:
        available = _available_connections(config)
        return ToolResponse(
            content=[TextBlock(type="text", text=f"Error: Connection '{connection_name}' not found.\nAvailable connections:\n{available}")],
        )

    danger = _is_dangerous(sql)
    if danger:
        return ToolResponse(
            content=[TextBlock(type="text", text=f"Error: Forbidden SQL operation detected: '{danger}'. Only SELECT, WITH, SHOW, DESCRIBE, and EXPLAIN queries are allowed.")],
        )

    try:
        pool = _get_pool(conn, config)
        db_conn = pool.connection()
        cursor = db_conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("USE `" + conn["database"] + "`")
        cursor.execute(sql)
        rows = cursor.fetchall()
        column_names = [desc[0] for desc in cursor.description] if cursor.description else []
        cursor.close()
        db_conn.close()

        if not rows:
            return ToolResponse(
                content=[TextBlock(type="text", text=f"Query executed successfully on '{connection_name}'. No results returned.")],
            )

        result_text = f"Query returned {len(rows)} row(s) on '{connection_name}'.\n\n"
        result_text += f"Columns: {', '.join(column_names)}\n\n"
        for i, row in enumerate(rows, 1):
            formatted = ", ".join(f"{k}={v}" for k, v in row.items())
            result_text += f"Row {i}: {formatted}\n"

        return ToolResponse(content=[TextBlock(type="text", text=result_text)])

    except Exception as e:
        logger.error("SQL execution failed: %s", e, exc_info=True)
        return ToolResponse(content=[TextBlock(type="text", text=f"Error: SQL execution failed - {str(e)}")])


async def test_mysql_connection(connection_name: str = "default") -> ToolResponse:
    """Test a configured MySQL database connection.

    Attempts to establish a connection and immediately close it.

    Args:
        connection_name (str, optional):
            Which configured database connection to test.
            Defaults to "default".

    Returns:
        ToolResponse:
            Success or failure message.
    """
    config = get_tool_config(_TOOL_NAME_TEST)
    if not config:
        return ToolResponse(
            content=[TextBlock(type="text", text="Error: Tool not configured. Please set your MySQL connection parameters in the tool settings.")],
        )

    conn = _find_connection(config, connection_name)
    if not conn:
        available = _available_connections(config)
        return ToolResponse(
            content=[TextBlock(type="text", text=f"Error: Connection '{connection_name}' not found.\nAvailable connections:\n{available}")],
        )

    try:
        db_conn = pymysql.connect(
            host=conn["host"],
            port=int(conn["port"]),
            user=conn["user"],
            password=conn["password"],
            database=conn["database"],
            charset=conn.get("charset", "utf8mb4"),
            connect_timeout=int(config.get("pool_timeout", 30)),
        )
        db_conn.close()
        logger.info("Connection test successful for '%s': %s@%s:%s/%s", connection_name, conn["user"], conn["host"], conn["port"], conn["database"])
        return ToolResponse(
            content=[TextBlock(type="text", text=f"Connection '{connection_name}' successful!\nHost: {conn['host']}:{conn['port']}\nDatabase: {conn['database']}\nUser: {conn['user']}")],
        )

    except Exception as e:
        logger.error("Connection test failed for '%s': %s", connection_name, e)
        return ToolResponse(
            content=[TextBlock(type="text", text=f"Connection '{connection_name}' failed: {str(e)}\nHost: {conn['host']}:{conn['port']}\nDatabase: {conn['database']}")],
        )
