from pg_flg.pattern import Pattern


def run(context) -> None:
    with context.connect() as conn:
        conn.execute("BEGIN")
        conn.execute(
            "CREATE TABLE flg_schema_change (id integer, payload integer)"
        )
        conn.execute("ALTER TABLE flg_schema_change ADD COLUMN note text")
        conn.execute("ALTER TABLE flg_schema_change RENAME note TO comment")
        conn.execute(
            "ALTER TABLE flg_schema_change ALTER COLUMN payload TYPE bigint"
        )
        conn.rollback()


PATTERN = Pattern("schema-evolution", 2, run)

