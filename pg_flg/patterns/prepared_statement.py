from pg_flg.pattern import Pattern


def run(context) -> None:
    with context.connect() as conn:
        conn.execute(
            "PREPARE flg_balance_lookup(integer) AS "
            "SELECT abalance FROM pgbench_accounts WHERE aid = $1"
        )
        conn.execute("EXECUTE flg_balance_lookup(1)").fetchone()
        conn.commit()


PATTERN = Pattern("prepared-statement", 3, run)

