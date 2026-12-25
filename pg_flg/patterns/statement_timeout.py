import psycopg

from pg_flg.pattern import Pattern


def run(context) -> None:
    with context.connect() as conn:
        conn.execute("SET statement_timeout = '10ms'")
        try:
            conn.execute("SELECT pg_sleep(0.1)")
            conn.commit()
        except psycopg.errors.QueryCanceled:
            conn.rollback()


PATTERN = Pattern("statement-timeout", 2, run)

