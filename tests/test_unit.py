import threading
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from pg_flg.cli import parser
from pg_flg.pattern import Pattern, WorkloadContext, discover_patterns
from pg_flg.postgres import PostgreSQLError, clear_data_directory
from pg_flg.runner import run_workload


class PatternDiscoveryTests(unittest.TestCase):
    def test_discovers_uniquely_named_pattern_modules(self) -> None:
        patterns = discover_patterns()

        self.assertGreater(len(patterns), 10)
        self.assertEqual(len(patterns), len({pattern.name for pattern in patterns}))
        self.assertTrue(all(pattern.weight > 0 for pattern in patterns))


class RunnerTests(unittest.TestCase):
    def test_transactions_are_applied_per_job(self) -> None:
        lock = threading.Lock()
        calls = []

        def increment(_context: WorkloadContext) -> None:
            with lock:
                calls.append(1)

        pattern = Pattern("test", 1, increment)
        completed = run_workload(
            [pattern],
            WorkloadContext("dbname=test", 1),
            jobs=3,
            duration=None,
            transactions=2,
        )

        self.assertEqual(completed, 6)
        self.assertEqual(len(calls), 6)

    def test_rejects_non_positive_scale(self) -> None:
        with self.assertRaises(SystemExit):
            parser().parse_args(["--scale", "0", "--transactions", "1"])

    def test_accepts_short_limit_and_scale_flags(self) -> None:
        transaction_args = parser().parse_args(["-s", "2", "-t", "3"])
        self.assertEqual(transaction_args.scale, 2)
        self.assertEqual(transaction_args.transactions, 3)

        time_args = parser().parse_args(["-s", "4", "-T", "5.5"])
        self.assertEqual(time_args.scale, 4)
        self.assertEqual(time_args.time, 5.5)

    def test_accepts_clear_flag(self) -> None:
        arguments = parser().parse_args(["-s", "1", "-t", "1", "--clear"])
        self.assertTrue(arguments.clear)

    def test_clear_stops_running_instance_before_removal(self) -> None:
        with TemporaryDirectory() as temporary_directory:
            data_dir = Path(temporary_directory) / "flg_data"
            data_dir.mkdir()
            (data_dir / "postmaster.pid").write_text("123\n")

            with (
                patch("pg_flg.postgres.os.kill") as kill,
                patch("pg_flg.postgres.subprocess.run") as run,
            ):
                run.return_value.returncode = 0
                clear_data_directory(data_dir)

            kill.assert_called_once_with(123, 0)
            run.assert_called_once_with(
                ["pg_ctl", "-D", str(data_dir), "-m", "immediate", "stop"],
                stdout=-3,
                stderr=-3,
                check=False,
            )
            self.assertFalse(data_dir.exists())

    def test_clear_preserves_data_when_stop_fails(self) -> None:
        with TemporaryDirectory() as temporary_directory:
            data_dir = Path(temporary_directory) / "flg_data"
            data_dir.mkdir()
            (data_dir / "postmaster.pid").write_text("123\n")

            with (
                patch("pg_flg.postgres.os.kill"),
                patch("pg_flg.postgres.subprocess.run") as run,
            ):
                run.return_value.returncode = 1
                with self.assertRaises(PostgreSQLError):
                    clear_data_directory(data_dir)

            self.assertTrue(data_dir.exists())

    def test_clear_removes_data_with_stale_pid_file(self) -> None:
        with TemporaryDirectory() as temporary_directory:
            data_dir = Path(temporary_directory) / "flg_data"
            data_dir.mkdir()
            (data_dir / "postmaster.pid").write_text("123\n")

            with (
                patch(
                    "pg_flg.postgres.os.kill",
                    side_effect=ProcessLookupError,
                ),
                patch("pg_flg.postgres.subprocess.run") as run,
            ):
                clear_data_directory(data_dir)

            run.assert_not_called()
            self.assertFalse(data_dir.exists())


if __name__ == "__main__":
    unittest.main()

