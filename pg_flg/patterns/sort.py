from pg_flg.pattern import Pattern


def run(context) -> None:
    with context.connect() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SET work_mem = '64kB'")
            cursor.execute(
                "SELECT aid, abalance FROM pgbench_accounts "
                "ORDER BY abalance DESC LIMIT 1000"
            )
        conn.rollback()


PATTERN = Pattern("sort", 3, run)

