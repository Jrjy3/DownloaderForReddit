"""normalize iso datetime strings

SQLAlchemy's SQLite dialect stores DATETIME as "YYYY-MM-DD HH:MM:SS.ffffff" and its result
processor rejects anything else, so a row written by another tool in ISO form ("...T01:22:01...")
raises ValueError: Couldn't parse datetime string the moment that row is loaded. Rewrites the "T"
separator to a space across every DATETIME column.

Revision ID: f27a8b3c9d14
Revises: d5c2b71e0f43
Create Date: 2026-09-11 18:05:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "f27a8b3c9d14"
down_revision = "d5c2b71e0f43"
branch_labels = None
depends_on = None

# "2025-11-20T01:22:01.389443" -- date, literal T, time. The underscores are single-character
# wildcards in SQLite's LIKE.
_ISO_PATTERN = "____-__-__T%"


def _datetime_columns(connection):
    tables = [
        row[0]
        for row in connection.execute(
            "select name from sqlite_master where type='table' and name not like 'sqlite_%'"
        )
    ]
    for table in tables:
        for row in connection.execute(f"pragma table_info({table})"):
            if "DATE" in (row[2] or "").upper():
                yield table, row[1]


def upgrade():
    connection = op.get_bind()
    # Table/column names are interpolated because SQLite takes no bind parameters for them; they
    # come from sqlite_master, never from user input.
    for table, column in _datetime_columns(connection):
        connection.execute(
            f"UPDATE {table} SET {column} = replace({column}, 'T', ' ') "
            f"WHERE {column} LIKE '{_ISO_PATTERN}'"
        )


def downgrade():
    # One-way: the space-separated form is what every other row already uses, and which rows were
    # rewritten isn't recorded.
    pass
