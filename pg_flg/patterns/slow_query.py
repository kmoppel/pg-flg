import random

from pg_flg.pattern import Pattern


def run(context) -> None:
    context.execute("SELECT pg_sleep(%s)", (random.uniform(0.01, 0.15),))


PATTERN = Pattern("slow-query", 4, run)

