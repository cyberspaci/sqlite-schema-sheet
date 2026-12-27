import contextlib
import io
import sqlite3
import tempfile
import unittest
from pathlib import Path

from sqlite_schema_doc import main, render_schema


class SchemaDocTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db_path = Path(self.temp.name) / "sample #1.sqlite"
        with sqlite3.connect(self.db_path) as db:
            db.executescript(
                '''
                CREATE TABLE "odd"" table" (
                    "source|id" INTEGER PRIMARY KEY,
                    label TEXT NOT NULL,
                    optional_value TEXT
                );
                CREATE UNIQUE INDEX uq_label ON "odd"" table" (label);
                CREATE INDEX ix_present ON "odd"" table" (optional_value)
                    WHERE optional_value IS NOT NULL;
                INSERT INTO "odd"" table" VALUES
                    (1, 'ROW_SECRET_SENTINEL', NULL);
                CREATE TABLE empty_table (id INTEGER);
                '''
            )

    def test_documents_tables_columns_and_index_metadata_without_rows(self):
        output = render_schema(self.db_path)
        self.assertIn('## `odd" table`', output)
        self.assertIn("source\\|id", output)
        self.assertIn("Primary key position", output)
        self.assertIn("uq_label", output)
        self.assertIn("| yes | c | no | label |", output)
        self.assertIn("ix_present", output)
        self.assertIn("| no | c | yes | optional_value |", output)
        self.assertIn("empty_table", output)
        self.assertNotIn("ROW_SECRET_SENTINEL", output)

    def test_nonexistent_file_fails_without_creating_it(self):
        missing = Path(self.temp.name) / "missing.sqlite"
        with self.assertRaises(FileNotFoundError):
            render_schema(missing)
        self.assertFalse(missing.exists())

    def test_cli_missing_file_reports_error_and_nonzero(self):
        missing = Path(self.temp.name) / "also-missing.sqlite"
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = main([str(missing)])
        self.assertEqual(status, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("error:", stderr.getvalue())
        self.assertFalse(missing.exists())

    def test_empty_database_is_documented(self):
        empty = Path(self.temp.name) / "empty.sqlite"
        sqlite3.connect(empty).close()
        self.assertIn("No user tables found.", render_schema(empty))


if __name__ == "__main__":
    unittest.main()
