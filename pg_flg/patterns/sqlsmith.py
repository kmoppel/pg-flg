import shutil
import subprocess

from pg_flg.pattern import Pattern


def run(context) -> None:
    result = subprocess.run(
        ["sqlsmith", "--dry-run", f"--target={context.conninfo}", "--max-queries=1"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    if result.returncode not in (0, 1):
        raise RuntimeError(f"sqlsmith failed: {result.stderr.strip()}")


PATTERN = Pattern("sqlsmith", 1, run) if shutil.which("sqlsmith") else None

