from pg_flg.pattern import Pattern


def run(context) -> None:
    with context.connect() as conn:
        conn.execute("BEGIN")
        conn.execute(
            "CREATE TABLE flg_partitioned (id integer, made_at date) "
            "PARTITION BY RANGE (made_at)"
        )
        conn.execute(
            "CREATE TABLE flg_partition_old PARTITION OF flg_partitioned "
            "FOR VALUES FROM ('2020-01-01') TO ('2021-01-01')"
        )
        conn.execute("ALTER TABLE flg_partitioned DETACH PARTITION flg_partition_old")
        conn.execute("DROP TABLE flg_partition_old")
        conn.rollback()


PATTERN = Pattern("partition-evolution", 1, run, exclusive=True)

