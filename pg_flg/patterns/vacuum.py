from pg_flg.pattern import Pattern


def run(context) -> None:
    with context.connect(autocommit=True) as conn:
        conn.execute("SET vacuum_cost_delay = 1")
        conn.execute("VACUUM (ANALYZE) pgbench_accounts")


PATTERN = Pattern("vacuum", 1, run, exclusive=True)

