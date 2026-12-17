"""In-memory MVCC store demonstrating snapshot isolation."""

from __future__ import annotations

import threading


class MVCCStore:
    def __init__(self):
        self._versions = {}  # key -> list of (commit_ts, value|tombstone)
        self._commit_counter = 0
        self._lock = threading.Lock()

    def begin(self):
        with self._lock:
            return self._commit_counter

    def _visible(self, key, snapshot_ts):
        versions = self._versions.get(key, [])
        visible = None
        found = False
        for commit_ts, value in versions:
            if commit_ts <= snapshot_ts:
                visible = value
                found = True
            else:
                break
        return found, visible

    def get(self, key, snapshot_ts=None):
        if snapshot_ts is None:
            snapshot_ts = self._commit_counter
        found, value = self._visible(str(key), snapshot_ts)
        return value if found else None

    def put(self, key, value):
        with self._lock:
            self._commit_counter += 1
            self._versions.setdefault(str(key), []).append((self._commit_counter, value))
            return self._commit_counter

    def delete(self, key):
        with self._lock:
            self._commit_counter += 1
            self._versions.setdefault(str(key), []).append((self._commit_counter, None))
            return self._commit_counter

    def transaction(self):
        return Transaction(self)

    def snapshot(self, snapshot_ts):
        out = {}
        for key in self._versions:
            found, value = self._visible(key, snapshot_ts)
            if found and value is not None:
                out[key] = value
        return out

    def garbage_collect(self, min_snapshot):
        removed = 0
        for key, versions in list(self._versions.items()):
            keep = []
            last_visible = None
            for commit_ts, value in versions:
                if commit_ts <= min_snapshot:
                    last_visible = (commit_ts, value)
                else:
                    keep.append((commit_ts, value))
            new_versions = ([last_visible] if last_visible else []) + keep
            removed += len(versions) - len(new_versions)
            if new_versions:
                self._versions[key] = new_versions
            else:
                del self._versions[key]
        return {"removed_versions": removed}


class Transaction:
    def __init__(self, store):
        self.store = store
        self.snapshot_ts = store.begin()
        self.writes = {}
        self.deletes = set()

    def get(self, key):
        key = str(key)
        if key in self.writes:
            return self.writes[key]
        if key in self.deletes:
            return None
        return self.store.get(key, self.snapshot_ts)

    def put(self, key, value):
        self.writes[str(key)] = value
        self.deletes.discard(str(key))

    def delete(self, key):
        self.writes.pop(str(key), None)
        self.deletes.add(str(key))

    def commit(self):
        with self.store._lock:
            # first-committer-wins write-write conflict detection
            for key in list(self.writes) + list(self.deletes):
                versions = self.store._versions.get(key, [])
                if versions and versions[-1][0] > self.snapshot_ts:
                    raise RuntimeError(f"write conflict on key: {key}")
            self.store._commit_counter += 1
            ts = self.store._commit_counter
            for key, value in self.writes.items():
                self.store._versions.setdefault(key, []).append((ts, value))
            for key in self.deletes:
                self.store._versions.setdefault(key, []).append((ts, None))
            return ts
