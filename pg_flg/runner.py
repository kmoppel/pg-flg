from __future__ import annotations

import concurrent.futures
import logging
import random
import time
from threading import Lock
from typing import Sequence

from .pattern import Pattern, WorkloadContext

LOGGER = logging.getLogger("pg_flg")


class WorkerStopped(Exception):
    pass


def _eligible_patterns(
    patterns: Sequence[Pattern], context: WorkloadContext
) -> list[Pattern]:
    eligible = [
        pattern
        for pattern in patterns
        if not pattern.requires_pgdata or context.pgdata is not None
        if not pattern.requires_superuser or context.superuser
    ]
    if not eligible:
        raise RuntimeError("no eligible workload patterns")
    return eligible


def _worker(
    worker_id: int,
    patterns: Sequence[Pattern],
    weights: Sequence[int],
    context: WorkloadContext,
    deadline: float | None,
    transactions: int | None,
) -> int:
    completed = 0
    seed = random.Random(worker_id ^ time.monotonic_ns())
    while (deadline is None or time.monotonic() < deadline) and (
        transactions is None or completed < transactions
    ):
        pattern = seed.choices(patterns, weights=weights, k=1)[0]
        try:
            with context.pattern_slot(exclusive=pattern.exclusive):
                pattern.run(context)
            completed += 1
            LOGGER.debug("job %d completed %s", worker_id, pattern.name)
        except Exception:
            LOGGER.warning(
                "job %d failed in %s",
                worker_id,
                pattern.name,
                exc_info=context.verbose,
            )
    return completed


def run_workload(
    patterns: Sequence[Pattern],
    context: WorkloadContext,
    *,
    jobs: int,
    duration: float | None,
    transactions: int | None,
) -> int:
    eligible = _eligible_patterns(patterns, context)
    weights = [pattern.weight for pattern in eligible]
    deadline = time.monotonic() + duration if duration is not None else None
    with concurrent.futures.ThreadPoolExecutor(
        max_workers=jobs, thread_name_prefix="flg"
    ) as executor:
        futures = [
            executor.submit(
                _worker,
                worker_id,
                eligible,
                weights,
                context,
                deadline,
                transactions,
            )
            for worker_id in range(jobs)
        ]
        return sum(future.result() for future in futures)

