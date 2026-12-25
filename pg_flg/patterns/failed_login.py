import psycopg

from pg_flg.pattern import Pattern


def run(context) -> None:
    conninfo = f"{context.conninfo} user=flg_login_that_does_not_exist"
    try:
        psycopg.connect(conninfo, connect_timeout=2)
    except psycopg.OperationalError:
        return
    raise RuntimeError("failed-login workload unexpectedly connected")


PATTERN = Pattern("failed-login", 1, run)

