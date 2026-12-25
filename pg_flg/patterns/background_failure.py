import psycopg

from pg_flg.pattern import Pattern


def run(context) -> None:
    target = context.connect(autocommit=True)
    try:
        pid = target.execute("SELECT pg_backend_pid()").fetchone()[0]
        with context.connect(autocommit=True) as killer:
            if not killer.execute(
                "SELECT pg_terminate_backend(%s)", (pid,)
            ).fetchone()[0]:
                raise RuntimeError("could not terminate workload backend")
        try:
            target.execute("SELECT 1")
        except psycopg.OperationalError:
            pass
    finally:
        target.close()


PATTERN = Pattern("background-worker-failure", 1, run)

