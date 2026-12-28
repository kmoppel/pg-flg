import threading
import unittest

from pg_flg.cli import parser
from pg_flg.pattern import Pattern, WorkloadContext, discover_patterns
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


if __name__ == "__main__":
    unittest.main()

