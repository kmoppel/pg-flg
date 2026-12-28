from __future__ import annotations

import argparse
import logging
from pathlib import Path

from .pattern import WorkloadContext, discover_patterns
from .postgres import PostgreSQLInstance, bootstrap, initialize_database
from .runner import run_workload


def positive_int(value: str) -> int:
    parsed = int(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return parsed


def positive_float(value: str) -> float:
    parsed = float(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be positive")
    return parsed


def parser() -> argparse.ArgumentParser:
    argument_parser = argparse.ArgumentParser(
        prog="pg-flg", description="Postgres Funky Load Generator"
    )
    argument_parser.add_argument(
        "-s",
        "--scale",
        type=positive_int,
        required=True,
        help="pgbench initialization scale",
    )
    argument_parser.add_argument("--jobs", type=positive_int, default=4)
    limit = argument_parser.add_mutually_exclusive_group(required=True)
    limit.add_argument("-T", "--time", type=positive_float, help="wall-clock seconds")
    limit.add_argument(
        "-t",
        "--transactions",
        type=positive_int,
        help="workload transactions per job",
    )
    argument_parser.add_argument("--conn-str")
    argument_parser.add_argument(
        "--clear",
        action="store_true",
        help="stop and remove the existing local flg_data directory before startup",
    )
    argument_parser.add_argument("--verbose", action="store_true")
    return argument_parser


def _positive_args(arguments: argparse.Namespace) -> None:
    if arguments.clear and arguments.conn_str:
        raise ValueError("--clear cannot be used with --conn-str")
    if arguments.scale <= 0:
        raise ValueError("--scale must be positive")
    if arguments.jobs <= 0:
        raise ValueError("--jobs must be positive")
    if arguments.time is not None and arguments.time <= 0:
        raise ValueError("--time must be positive")
    if arguments.transactions is not None and arguments.transactions <= 0:
        raise ValueError("--transactions must be positive")


def main(argv: list[str] | None = None) -> int:
    arguments = parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if arguments.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    try:
        _positive_args(arguments)
        instance: PostgreSQLInstance | None = None
        if arguments.conn_str:
            conninfo = arguments.conn_str
            pgdata = None
        else:
            instance = bootstrap(Path.cwd(), clear=arguments.clear)
            conninfo = instance.conninfo
            pgdata = instance.data_dir
        initialize_database(conninfo, arguments.scale)
        context = WorkloadContext(
            conninfo=conninfo,
            scale=arguments.scale,
            pgdata=pgdata,
            verbose=arguments.verbose,
            superuser=database_is_superuser(conninfo),
        )
        completed = run_workload(
            discover_patterns(),
            context,
            jobs=arguments.jobs,
            duration=arguments.time,
            transactions=arguments.transactions,
        )
        logging.getLogger("pg_flg").info("completed %d workload operations", completed)
        return 0
    except (ValueError, RuntimeError) as error:
        logging.getLogger("pg_flg").error("%s", error)
        return 2
    finally:
        if "instance" in locals() and instance is not None:
            instance.stop()


def database_is_superuser(conninfo: str) -> bool:
    import psycopg

    with psycopg.connect(conninfo) as conn:
        return bool(conn.execute("SHOW is_superuser").fetchone()[0] == "on")

