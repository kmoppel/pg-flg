from __future__ import annotations

import importlib
import pkgutil
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from threading import Condition
from typing import Callable

import psycopg
from psycopg import Connection

Runner = Callable[["WorkloadContext"], None]


@dataclass(frozen=True)
class Pattern:
    name: str
    weight: int
    run: Runner
    requires_pgdata: bool = False
    requires_superuser: bool = False
    exclusive: bool = False


@dataclass
class WorkloadContext:
    conninfo: str
    scale: int
    pgdata: Path | None = None
    verbose: bool = False
    superuser: bool = True
    _activity: Condition = field(default_factory=Condition, repr=False)
    _active_patterns: int = field(default=0, init=False, repr=False)
    _exclusive_active: bool = field(default=False, init=False, repr=False)
    _exclusive_waiters: int = field(default=0, init=False, repr=False)

    def connect(self, *, autocommit: bool = False) -> Connection:
        return psycopg.connect(self.conninfo, autocommit=autocommit, connect_timeout=5)

    def execute(self, sql: str, params: tuple | None = None) -> None:
        with self.connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, params)
            conn.commit()

    @contextmanager
    def pattern_slot(self, *, exclusive: bool):
        with self._activity:
            if exclusive:
                self._exclusive_waiters += 1
                try:
                    self._activity.wait_for(
                        lambda: self._active_patterns == 0
                        and not self._exclusive_active
                    )
                finally:
                    self._exclusive_waiters -= 1
                self._exclusive_active = True
            else:
                self._activity.wait_for(
                    lambda: not self._exclusive_active
                    and self._exclusive_waiters == 0
                )
                self._active_patterns += 1
        try:
            yield
        finally:
            with self._activity:
                if exclusive:
                    self._exclusive_active = False
                else:
                    self._active_patterns -= 1
                self._activity.notify_all()


def discover_patterns() -> list[Pattern]:
    package = importlib.import_module("pg_flg.patterns")
    patterns: list[Pattern] = []
    for module_info in pkgutil.iter_modules(package.__path__):
        if module_info.name.startswith("_"):
            continue
        module = importlib.import_module(f"{package.__name__}.{module_info.name}")
        pattern = getattr(module, "PATTERN", None)
        if not isinstance(pattern, Pattern):
            continue
        if pattern.weight <= 0:
            raise ValueError(f"{module_info.name}: pattern weight must be positive")
        patterns.append(pattern)
    return sorted(patterns, key=lambda pattern: pattern.name)

