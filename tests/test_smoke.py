import os
import shutil
import tempfile
import unittest
from pathlib import Path

from pg_flg.cli import main


@unittest.skipUnless(
    all(shutil.which(tool) for tool in ("initdb", "pg_ctl", "pgbench")),
    "PostgreSQL command-line tools are required",
)
class SmokeTests(unittest.TestCase):
    def test_fresh_instance_scale_ten_for_sixty_seconds_with_four_jobs(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            previous = Path.cwd()
            os.chdir(temporary_directory)
            try:
                result = main(
                    ["--scale", "10", "--jobs", "4", "--time", "60"]
                )
                data_dir = Path(temporary_directory) / "flg_data"
                self.assertEqual(result, 0)
                self.assertTrue(
                    (data_dir / "pg_log" / "postgresql.log").is_file()
                )
                self.assertTrue((data_dir / "PG_VERSION").is_file())
            finally:
                os.chdir(previous)


if __name__ == "__main__":
    unittest.main()

