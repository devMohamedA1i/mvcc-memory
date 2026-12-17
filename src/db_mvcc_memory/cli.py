"""CLI for db-mvcc-memory."""

from __future__ import annotations

import argparse
import json

from . import __version__
from .core import MVCCStore


def build_parser():
    p = argparse.ArgumentParser(prog="db-mvcc-memory", description="MVCC snapshot demo.")
    p.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    store = MVCCStore()
    store.put("balance", 100)
    snap = store.begin()
    tx = store.transaction()
    tx.put("balance", 80)
    tx.commit()
    result = {"snapshot_value": store.get("balance", snap), "latest_value": store.get("balance")}
    print(json.dumps(result, indent=2) if args.json else result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
