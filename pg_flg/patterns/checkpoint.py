from pg_flg.pattern import Pattern


def run(context) -> None:
    with context.connect(autocommit=True) as conn:
        conn.execute("CHECKPOINT")


PATTERN = Pattern("checkpoint", 1, run, requires_superuser=True, exclusive=True)

