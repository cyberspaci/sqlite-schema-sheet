"""Read-only, dependency-free SQLite schema-to-Markdown documentation."""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path
from typing import Sequence


def _cell(value: object) -> str:
    """Escape a value for a Markdown table cell without interpreting it."""
    text = "" if value is None else str(value)
    return text.replace("\\", "\\\\").replace("|", "\\|").replace("\r\n", "<br>").replace("\n", "<br>").replace("\r", "<br>")


def _quote_identifier(identifier: str) -> str:
    """Quote an SQLite identifier for use in a PRAGMA statement."""
    return '"' + identifier.replace('"', '""') + '"'


def render_schema(database: Path) -> str:
    """Return Markdown describing tables, columns, and indexes only.

    The input must already exist and be a regular file. SQLite is opened with
    mode=ro, and this function reads schema metadata only; it never selects
    application rows or modifies the database.
    """
    path = Path(database).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"database file does not exist or is not a regular file: {path}")

    # as_uri safely percent-encodes spaces, #, ?, and other URI characters.
    uri = path.resolve().as_uri() + "?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    try:
        tables = connection.execute(
            "SELECT name FROM sqlite_schema "
            "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' "
            "ORDER BY name COLLATE NOCASE, name"
        ).fetchall()

        lines = ["# SQLite schema", "", f"Database: `{_cell(path.name)}`", ""]
        if not tables:
            lines.extend(["No user tables found.", ""])
            return "\n".join(lines)

        for (table_name,) in tables:
            lines.extend([f"## `{_cell(table_name)}`", "", "### Columns", ""])
            lines.extend([
                "| Name | Declared type | Not null | Primary key position |",
                "| --- | --- | --- | ---: |",
            ])
            columns = connection.execute(
                f"PRAGMA table_info({_quote_identifier(table_name)})"
            ).fetchall()
            if columns:
                for _cid, name, declared_type, not_null, _default, pk_position in columns:
                    lines.append(
                        f"| {_cell(name)} | {_cell(declared_type)} | "
                        f"{'yes' if not_null else 'no'} | {pk_position or ''} |"
                    )
            else:
                lines.append("| _(no visible columns)_ | | | |")

            lines.extend(["", "### Indexes", ""])
            indexes = connection.execute(
                f"PRAGMA index_list({_quote_identifier(table_name)})"
            ).fetchall()
            if not indexes:
                lines.extend(["No indexes.", ""])
                continue
            lines.extend([
                "| Name | Unique | Origin | Partial | Key columns |",
                "| --- | --- | --- | --- | --- |",
            ])
            for _seq, index_name, unique, origin, partial in sorted(indexes, key=lambda row: row[1].casefold()):
                index_info = connection.execute(
                    f"PRAGMA index_xinfo({_quote_identifier(index_name)})"
                ).fetchall()
                key_parts = []
                for _seqno, _cid, column_name, _descending, _collation, is_key in index_info:
                    if not is_key:
                        continue
                    key_parts.append(_cell(column_name) if column_name is not None else "_(expression)_")
                lines.append(
                    f"| {_cell(index_name)} | {'yes' if unique else 'no'} | "
                    f"{_cell(origin)} | {'yes' if partial else 'no'} | "
                    f"{', '.join(key_parts) if key_parts else '_(none)_'} |"
                )
            lines.append("")
        return "\n".join(lines)
    finally:
        connection.close()


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sqlite-schema-doc",
        description="Document SQLite tables, columns, and indexes as Markdown (read-only; no row data).",
    )
    parser.add_argument("database", type=Path, help="path to an existing SQLite database file")
    args = parser.parse_args(argv)
    try:
        document = render_schema(args.database)
    except (FileNotFoundError, sqlite3.Error, OSError) as exc:
        print(f"sqlite-schema-doc: error: {exc}", file=sys.stderr)
        return 2
    sys.stdout.write(document)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
