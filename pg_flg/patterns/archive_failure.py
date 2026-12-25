from pg_flg.pattern import Pattern


def run(context) -> None:
    with context.connect(autocommit=True) as conn:
        try:
            conn.execute("ALTER SYSTEM SET archive_command = '/bin/false'")
            conn.execute("SELECT pg_reload_conf()")
            conn.execute("CREATE TABLE IF NOT EXISTS flg_wal (id bigint GENERATED ALWAYS AS IDENTITY)")
            conn.execute(
                "INSERT INTO flg_wal (id) OVERRIDING SYSTEM VALUE "
                "SELECT i FROM generate_series(1, 10000) AS i"
            )
            conn.execute("SELECT pg_switch_wal()")
        finally:
            conn.execute("ALTER SYSTEM RESET archive_command")
            conn.execute("SELECT pg_reload_conf()")


PATTERN = Pattern(
    "archive-failure",
    1,
    run,
    requires_pgdata=True,
    requires_superuser=True,
    exclusive=True,
)

