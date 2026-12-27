# sqlite-schema-sheet

A tiny, offline command-line tool that turns an existing SQLite database's **schema** into readable Markdown. It uses only Python's standard library and does not read table rows.

## What it reports

- User table names
- Column names, declared types, nullability, and primary-key position
- Index names, uniqueness, origin, partial-index status, and key columns

The generated Markdown is written to standard output, so you can redirect it yourself if desired. The tool does not write to the database or to an output file.

## Requirements

- Python 3.10 or newer
- No third-party packages
- Works offline

## Run

From the project directory:

```sh
python -m unittest discover -s tests -v
python sqlite_schema_doc.py path/to/existing.sqlite
python sqlite_schema_doc.py path/to/existing.sqlite > schema.md
```

The input must be an existing regular file. The program opens it with SQLite's read-only URI mode (`mode=ro`); it fails rather than creating a missing database. It queries SQLite schema/PRAGMA metadata only and never selects application rows. As with any Markdown generator, schema names are emitted in the report; inspect that metadata before sharing the generated document.

## Synthetic example

A small database with a `customers` table might produce:

```markdown
# SQLite schema

Database: `demo.sqlite`

## `customers`

### Columns

| Name | Declared type | Not null | Primary key position |
| --- | --- | --- | ---: |
| id | INTEGER | no | 1 |
| email | TEXT | yes | |

### Indexes

| Name | Unique | Origin | Partial | Key columns |
| --- | --- | --- | --- | --- |
| email_lookup | yes | c | no | email |
```

The example is illustrative only; the tool does not ship or publish any database files.

## Limitations

- This is schema documentation, not a data dump, migration planner, or schema-diff tool.
- Views and triggers are intentionally omitted; only tables, columns, and indexes are documented.
- Expression index entries are labeled as expressions; their SQL expressions are not reconstructed.
- Default expressions, constraints beyond primary-key metadata, and foreign keys are not shown.
- `sqlite_%` internal SQLite tables are omitted.

## License

MIT. See [LICENSE](LICENSE).
