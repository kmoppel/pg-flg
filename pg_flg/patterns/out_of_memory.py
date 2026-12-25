import psycopg

from pg_flg.pattern import Pattern


def run(context) -> None:
    with context.connect() as conn:
        conn.execute("SET work_mem = '256MB'")
        conn.execute("SET statement_timeout = '5s'")
        try:
            conn.execute(
                "SELECT count(*) FROM ("
                "SELECT aid, repeat('x', 64) AS padding "
                "FROM pgbench_accounts ORDER BY padding, aid"
                ") q"
            )
            conn.rollback()
        except (psycopg.errors.OutOfMemory, psycopg.errors.QueryCanceled):
            conn.rollback()


PATTERN = Pattern("out-of-memory", 1, run)

