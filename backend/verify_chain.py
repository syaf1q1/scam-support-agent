"""Verify a complete JSONL export, optionally against its authenticated head."""
import argparse
import json
from pathlib import Path

if __package__:
    from .audit import first_broken_record, verify_head
else:
    from audit import first_broken_record, verify_head


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--key", type=Path)
    parser.add_argument("--anchor", type=Path)
    args = parser.parse_args()
    lines = args.file.read_text(encoding="utf-8-sig").splitlines()
    broken = first_broken_record(lines)
    if args.key and not broken:
        anchor = args.anchor or args.file.with_suffix(".anchor")
        try:
            broken = verify_head(lines, json.loads(anchor.read_text()), args.key.read_bytes())
        except (OSError, ValueError):
            broken = 1
    print("OK" if broken is None else f"BROKEN at record {broken}")
    return int(broken is not None)


if __name__ == "__main__":
    raise SystemExit(main())
