from __future__ import annotations

import os
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

import psycopg


class PostgreSQLError(RuntimeError):
    pass


@dataclass(frozen=True)
class PostgreSQLInstance:
    data_dir: Path
    socket_dir: Path
    port: int
    user: str
    database: str = "flg"
    started_here: bool = False

    @property
    def conninfo(self) -> str:
        return (
            f"host={self.socket_dir} port={self.port} user={self.user} "
            f"dbname={self.database}"
        )

    def stop(self) -> None:
        if not self.started_here:
            return
        subprocess.run(
            ["pg_ctl", "-D", str(self.data_dir), "-m", "fast", "stop"],
            check=True,
            stdout=subprocess.DEVNULL,
        )


def require_tool(name: str) -> str:
    tool = shutil.which(name)
    if not tool:
        raise PostgreSQLError(f"required PostgreSQL tool is not on PATH: {name}")
    return tool


def clear_data_directory(data_dir: Path) -> None:
    if not data_dir.exists():
        return

    pid_file = data_dir / "postmaster.pid"
    if pid_file.exists():
        try:
            pid = int(pid_file.read_text().splitlines()[0])
        except (IndexError, OSError, ValueError) as error:
            raise PostgreSQLError(f"cannot read PostgreSQL PID from {pid_file}") from error
        if pid <= 0:
            raise PostgreSQLError(f"invalid PostgreSQL PID in {pid_file}: {pid}")

        running = False
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            pass
        except PermissionError:
            running = True
        except OSError as error:
            raise PostgreSQLError(
                f"cannot determine whether PostgreSQL PID {pid} is running"
            ) from error
        else:
            running = True

        if running:
            result = subprocess.run(
                ["pg_ctl", "-D", str(data_dir), "-m", "immediate", "stop"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            if result.returncode != 0:
                raise PostgreSQLError(
                    f"failed to stop PostgreSQL PID {pid} before clearing {data_dir}"
                )

    shutil.rmtree(data_dir)


def bootstrap(root: Path, *, clear: bool = False) -> PostgreSQLInstance:
    require_tool("initdb")
    require_tool("pg_ctl")
    data_dir = root / "flg_data"
    if clear:
        clear_data_directory(data_dir)
    socket_dir = data_dir / "socket"
    log_dir = data_dir / "pg_log"
    port = 6666
    user = os.environ.get("USER") or os.environ.get("LOGNAME") or "postgres"

    if not (data_dir / "PG_VERSION").exists():
        subprocess.run(
            [
                "initdb",
                "--no-locale",
                "--encoding=UTF8",
                "--username",
                user,
                "-D",
                str(data_dir),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
    socket_dir.mkdir(mode=0o700, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)

    config_path = data_dir / "postgresql.conf"
    marker = "# pg-flg managed settings\n"
    original = config_path.read_text()
    if marker not in original:
        project_config = root / "postgresql.conf"
        supplied_config = (
            f"\n# pg-flg project configuration\n{project_config.read_text()}\n"
            if project_config.is_file()
            else ""
        )
        config_path.write_text(
            original
            + supplied_config
            + marker
            + f"port = {port}\n"
            + "listen_addresses = ''\n"
            + f"unix_socket_directories = '{socket_dir}'\n"
            + "logging_collector = on\n"
            + f"log_directory = '{log_dir}'\n"
            + "log_filename = 'postgresql.log'\n"
            + "log_min_duration_statement = 0\n"
            + "log_connections = on\n"
            + "log_disconnections = on\n"
            + "log_lock_waits = on\n"
            + "log_checkpoints = on\n"
            + "log_temp_files = 0\n"
            + "log_autovacuum_min_duration = 0\n"
            + "shared_preload_libraries = 'auto_explain'\n"
            + "auto_explain.log_min_duration = '10ms'\n"
            + "auto_explain.log_analyze = off\n"
            + "auto_explain.log_buffers = on\n"
        )

    started_here = False
    probe = subprocess.run(
        ["pg_ctl", "-D", str(data_dir), "status"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if probe.returncode != 0:
        subprocess.run(
            [
                "pg_ctl",
                "-D",
                str(data_dir),
                "-l",
                str(data_dir / "pg_ctl.log"),
                "start",
                "-w",
                "-t",
                "30",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        started_here = True

    maintenance = (
        f"host={socket_dir} port={port} user={user} dbname=postgres"
    )
    wait_for_database(maintenance)
    with psycopg.connect(maintenance, autocommit=True) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", ("flg",)
        ).fetchone()
        if not exists:
            conn.execute("CREATE DATABASE flg")
    return PostgreSQLInstance(
        data_dir=data_dir,
        socket_dir=socket_dir,
        port=port,
        user=user,
        started_here=started_here,
    )


def wait_for_database(conninfo: str, timeout: float = 15) -> None:
    deadline = time.monotonic() + timeout
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        try:
            with psycopg.connect(conninfo, connect_timeout=2):
                return
        except psycopg.Error as error:
            last_error = error
            time.sleep(0.1)
    raise PostgreSQLError(f"PostgreSQL did not become ready: {last_error}")


def initialize_database(conninfo: str, scale: int) -> None:
    pgbench = require_tool("pgbench")
    subprocess.run(
        [pgbench, "--initialize", "--scale", str(scale), conninfo],
        check=True,
    )

