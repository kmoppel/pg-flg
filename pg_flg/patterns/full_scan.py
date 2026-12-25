from pg_flg.pattern import Pattern


def run(context) -> None:
    context.execute(
        "SET enable_indexscan = off; "
        "SELECT count(*) FROM pgbench_accounts WHERE abalance > 0"
    )


PATTERN = Pattern("full-scan", 3, run)

