#!/usr/bin/env python3
"""Print '<sha256>  <file name>' for every dist/*.tar.gz (the format of a SHA256SUMS file)."""
import glob
import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "dist", "*.tar.gz")))
    if not files:
        print("no dist/*.tar.gz found - run the build first", file=sys.stderr)
        return 1
    for path in files:
        with open(path, "rb") as f:
            digest = hashlib.sha256(f.read()).hexdigest()
        print(f"{digest}  {os.path.basename(path)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
