# -*- coding: utf-8 -*-
"""MySQL Database Tool Plugin Entry Point."""

import importlib.util
import logging
import os

from qwenpaw.plugins.api import PluginApi

logger = logging.getLogger(__name__)

_PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))


def _load_tool_module():
    """Load mysql_database_tool.py from this plugin's directory via importlib."""
    tool_path = os.path.join(_PLUGIN_DIR, "mysql_database_tool.py")
    spec = importlib.util.spec_from_file_location(
        "mysql_database_tool",
        tool_path,
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class MySQLDatabaseToolPlugin:
    """MySQL Database Tool Plugin.

    Registers execute_sql and test_mysql_connection tools into
    the Agent's toolkit.
    """

    def register(self, api: PluginApi):
        """Register MySQL database tools.

        Args:
            api: PluginApi instance.
        """
        tool = _load_tool_module()

        api.register_tool(
            tool_name="execute_sql",
            tool_func=tool.execute_sql,
            description=(
                "Execute read-only SQL queries on configured MySQL databases.\n"
                "\n"
                "Use cases:\n"
                "  - Query business data: user info, product catalogs, order records, inventory levels\n"
                "  - Analytics and reporting: sales trends, user growth, conversion rates, revenue summaries\n"
                "  - Lookup operations: check order status, verify customer details, search records\n"
                "  - Data validation: confirm data integrity, check for duplicates, verify sync status\n"
                "\n"
                "Connection selection:\n"
                "  - Pass 'connection_name' to choose which database to query (default: \"default\")\n"
                "  - Each configured connection has a 'description' indicating its business domain\n"
                "  - If the connection_name is not found, the error response lists all available\n"
                "    connections with their descriptions so you can pick the right one\n"
                "\n"
                "SQL safety restrictions:\n"
                "  - Only SELECT, WITH, SHOW, DESCRIBE, and EXPLAIN statements are allowed\n"
                "  - INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, TRUNCATE, RENAME are blocked\n"
                "\n"
                "Returns:\n"
                "  - Number of rows returned\n"
                "  - Column names\n"
                "  - Row-by-row results, or a message if no rows match"
            ),
            icon="🗄️",
        )

        api.register_tool(
            tool_name="test_mysql_connection",
            tool_func=tool.test_mysql_connection,
            description=(
                "Test whether a configured MySQL database connection is reachable.\n"
                "\n"
                "Use cases:\n"
                "  - Verify connection parameters before running queries\n"
                "  - Debug connectivity issues with a specific database\n"
                "  - Confirm which databases are currently accessible\n"
                "\n"
                "Pass 'connection_name' to select which connection to test (default: \"default\").\n"
                "Returns success or failure message with host, port, and database details."
            ),
            icon="🔌",
        )

        logger.info("MySQL Database tool plugin registered")


# Export plugin instance
plugin = MySQLDatabaseToolPlugin()
