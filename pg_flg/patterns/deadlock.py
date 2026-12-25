from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor

import psycopg

from pg_flg.pattern import Pattern


def run(context) -> None:
    ready = threading.Barrier(2)

    def update(first: int, second: int) -> None:
        with context.connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "UPDATE pgbench_accounts SET abalance = abalance WHERE aid = %s",
                    (first,),
                )
                ready.wait(timeout=5)
                cursor.execute(
                    "UPDATE pgbench_accounts SET abalance = abalance WHERE aid = %s",
                    (second,),
                )
            conn.commit()

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(update, 1, 2), executor.submit(update, 2, 1)]
        errors = 0
        for future in futures:
            try:
                future.result(timeout=10)
            except psycopg.errors.DeadlockDetected:
                errors += 1
        if errors == 0:
            raise RuntimeError("deadlock scenario did not produce a deadlock")


PATTERN = Pattern("deadlock", 1, run, exclusive=True)

