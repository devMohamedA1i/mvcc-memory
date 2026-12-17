# db-mvcc-memory

In-memory Multi-Version Concurrency Control store demonstrating snapshot isolation, first-committer-wins conflicts, and version garbage collection. Built with Python for storage engines, SQLite internals, and caching, it is designed to run locally and be exercised entirely offline in tests.

## Problem

Readers should not block writers and writers should not silently clobber. MVCC versions every key by commit timestamp; transactions read snapshots and conflict on concurrent writes.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Snapshot demo:

```bash
db-mvcc-memory --json
```

3. Transaction API:

```bash
python3 -c "from db_mvcc_memory import MVCCStore; s=MVCCStore(); s.put('k',1); t=s.transaction(); t.put('k',2); print(t.commit(), s.get('k'))"
```

## Architecture

Each key holds `(commit_ts, value)` versions; reads pick the newest at/below the snapshot. Commits check for newer versions of written keys (first-committer-wins); GC collapses versions below the oldest live snapshot.

## Usage

```python
from db_mvcc_memory import MVCCStore

store = MVCCStore()
snap = store.begin()
store.put("k", "new")
print(store.get("k", snap))
```

CLI flags: `--json`.

## License

Apache-2.0. See [LICENSE](LICENSE).
