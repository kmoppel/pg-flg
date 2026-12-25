import subprocess

from pg_flg.pattern import Pattern


def run(context) -> None:
    subprocess.run(
        ["pg_ctl", "-D", str(context.pgdata), "-m", "immediate", "restart", "-w"],
        check=True,
        stdout=subprocess.DEVNULL,
    )


PATTERN = Pattern(
    "restart-immediate", 1, run, requires_pgdata=True, exclusive=True
)

