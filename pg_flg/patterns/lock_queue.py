import threading

import psycopg

from pg_flg.pattern import Pattern


def run(context) -> None:
    locked = threading.Event()
    holder = threading.Thread(
        target=_hold_lock, args=(context, locked), name="flg-lock-holder"
    )
    holder.start()
    try:
        if not locked.wait(timeout=5):
            raise RuntimeError("lock holder did not acquire the row lock")
        with context.connect() as conn:
            conn.execute("SET lock_timeout = '150ms'")
            try:
                conn.execute(
                    "UPDATE pgbench_accounts SET abalance = abalance WHERE aid = 1"
                )
                conn.commit()
            except psycopg.errors.LockNotAvailable:
                conn.rollback()
    finally:
        holder.join(timeout=5)


def _hold_lock(context, locked: threading.Event) -> None:
    with context.connect() as conn:
        conn.execute(
            "UPDATE pgbench_accounts SET abalance = abalance + 1 WHERE aid = 1"
        )
        locked.set()
        conn.execute("SELECT pg_sleep(0.3)")
        conn.rollback()


PATTERN = Pattern("lock-queue", 2, run)

