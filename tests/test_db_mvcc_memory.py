import json

from db_mvcc_memory import MVCCStore
from db_mvcc_memory.cli import main


def test_snapshot_isolation():
    store = MVCCStore()
    store.put("k", "v1")
    snap = store.begin()
    store.put("k", "v2")
    assert store.get("k", snap) == "v1"
    assert store.get("k") == "v2"
    assert store.snapshot(snap) == {"k": "v1"}


def test_transaction_conflict_and_gc():
    store = MVCCStore()
    store.put("acct", 100)
    tx1 = store.transaction()
    tx2 = store.transaction()
    tx1.put("acct", 90)
    tx1.commit()
    tx2.put("acct", 80)
    import pytest

    with pytest.raises(RuntimeError):
        tx2.commit()
    store.put("x", 1)
    store.put("x", 2)
    collected = store.garbage_collect(store.begin())
    assert collected["removed_versions"] >= 1
    assert store.get("x") == 2


def test_cli(capsys):
    assert main(["--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload == {"snapshot_value": 100, "latest_value": 80}
