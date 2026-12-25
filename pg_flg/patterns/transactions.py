import random

from pg_flg.pattern import Pattern


def run(context) -> None:
    aid = random.randint(1, context.scale * 100_000)
    tid = random.randint(1, context.scale * 1_000_000)
    with context.connect() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT abalance FROM pgbench_accounts WHERE aid = %s", (aid,))
            cursor.execute(
                "UPDATE pgbench_accounts SET abalance = abalance + 1 WHERE aid = %s",
                (aid,),
            )
            cursor.execute(
                "INSERT INTO pgbench_history (tid, bid, aid, delta, mtime) "
                "VALUES (%s, 1, %s, 1, clock_timestamp())",
                (tid, aid),
            )
        conn.commit()


PATTERN = Pattern("pgbench-transaction", 24, run)

