from __future__ import annotations

import argparse
from pathlib import Path

from dtiv.infrastructure.database import Database
from dtiv.infrastructure.paths import AppPaths


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=None)
    args = parser.parse_args()
    paths = AppPaths.discover(args.data_dir)
    paths.ensure()
    db = Database(paths.database / "dtiv.sqlite")
    db.create_schema_for_dev()
    print(paths.database / "dtiv.sqlite")


if __name__ == "__main__":
    main()
