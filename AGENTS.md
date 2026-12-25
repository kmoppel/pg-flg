# pg-flg repository instructions

## Build and test commands

- Install/update the locked environment: `uv sync`
- Build the Python package: `uv build`
- Run the CLI from the source checkout: `uv run pg-flg ...`
- Run all focused unit tests: `uv run python -m unittest tests.test_unit`
- Run one unit test:
  `uv run python -m unittest tests.test_unit.RunnerTests.test_transactions_are_applied_per_job`
- Run the single full integration smoke test:
  `uv run python -m unittest tests.test_smoke`

The smoke test initializes a temporary PostgreSQL cluster and runs for 60
seconds at pgbench scale 10 with 4 jobs. It requires `initdb`, `pg_ctl`, and
`pgbench` on `PATH`; keep integration coverage in this one test and put fast
Python behavior tests in `tests/test_unit.py`.

## Architecture

- `flg.py` is the source-tree wrapper. The installed `pg-flg` command and
  package entry point are `pg_flg.cli:main`, declared in `pyproject.toml`.
- `pg_flg.cli` parses the mutually exclusive `--time` and `--transactions`
  limits, bootstraps or connects to PostgreSQL, initializes the default
  pgbench schema, detects superuser status, discovers workloads, and runs them.
- `pg_flg.postgres` owns cluster lifecycle and shell-tool integration. Without
  `--conn-str`, it creates or reuses `$CWD/flg_data`, starts PostgreSQL on the
  Unix socket there at port 6666, creates the `flg` database, and stops the
  server only if this invocation started it. `pgbench --initialize` is run
  before every workload, so a run resets the pgbench tables.
- `pg_flg.pattern` defines `Pattern`, `WorkloadContext`, and dynamic discovery
  for modules in `pg_flg.patterns`.
- `pg_flg.runner` selects patterns by relative weight in one thread per
  configured job. `--transactions` counts successful pattern executions per
  job; failed executions are logged and the worker continues.
- Every workload lives in its own module under `pg_flg/patterns` and receives a
  shared `WorkloadContext`. Patterns may open sub-sessions, so actual database
  concurrency can exceed `--jobs`.

## Workload and concurrency conventions

- Add a workload by exposing a module-level `PATTERN = Pattern(...)`. Modules
  whose `PATTERN` is absent or `None` are skipped. Pattern names must be unique,
  and weights must be positive.
- Keep SQL local to its pattern module. Use `context.connect()` for patterns
  needing explicit transaction/session control and `context.execute()` for a
  simple connect/execute/commit operation. Expected intentionally generated
  failures, such as deadlocks, timeouts, failed logins, or terminated
  backends, should be caught inside the pattern.
- Set `requires_pgdata=True` for behavior that invokes `pg_ctl` or otherwise
  needs a locally managed cluster; these patterns are excluded when
  `--conn-str` is supplied. Set `requires_superuser=True` for commands such as
  `CHECKPOINT` or server configuration changes; the runner filters those
  patterns based on the connected user's actual privileges.
- Set `exclusive=True` for cluster-wide or interference-prone behavior.
  `WorkloadContext.pattern_slot()` waits for all active patterns to drain,
  blocks new work, and then serializes the exclusive pattern. Restarts,
  checkpoints, vacuum, schema-wide operations, and archive configuration
  changes must use this mechanism when concurrency could invalidate the
  workload.
- Prefer per-session settings and rolled-back DDL/queries for patterns with no
  need to persist side effects. Normal pgbench transactions are the main
  committed workload.
- Optional external tools should be discovered at runtime. The sqlsmith
  module follows this convention by publishing `PATTERN = None` when
  `sqlsmith` is unavailable.

## PostgreSQL configuration

Repository-level defaults are in `postgresql.conf`. On first bootstrap,
`pg_flg.postgres` appends that file plus managed pg-flg settings to
`flg_data/postgresql.conf`. The managed block is installed only once, so an
existing cluster does not receive later configuration edits automatically.
Generated cluster data and logs under `flg_data/` are ignored and should not
be edited or committed.
