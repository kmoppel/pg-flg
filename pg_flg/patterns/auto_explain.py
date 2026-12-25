from pg_flg.pattern import Pattern


def run(context) -> None:
    context.execute(
        "SELECT count(*) FROM pgbench_accounts a "
        "JOIN pgbench_branches b ON b.bid = a.bid "
        "WHERE a.abalance >= 0 GROUP BY b.bid"
    )


PATTERN = Pattern("auto-explain", 2, run)

