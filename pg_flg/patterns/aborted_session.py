from pg_flg.pattern import Pattern


def run(context) -> None:
    conn = context.connect()
    conn.execute(
        "UPDATE pgbench_accounts SET abalance = abalance WHERE aid = 1"
    )
    conn.close()


PATTERN = Pattern("aborted-session", 2, run)

