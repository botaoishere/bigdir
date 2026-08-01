#!/usr/bin/env python3
"""bigdir: rank what is eating your disk, as a bar chart in the terminal.

Python 3 stdlib only. Works anywhere Python does, including Windows.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

VERSION = "1.0.0"
BLOCKS = "▏▎▍▌▋▊▉█"
UNITS = (("TB", 1 << 40), ("GB", 1 << 30), ("MB", 1 << 20), ("KB", 1 << 10))


class Scan:
    def __init__(self):
        self.denied = 0
        self.files = 0


def human(size):
    for suffix, factor in UNITS:
        if size >= factor:
            value = size / factor
            return f"{value:,.1f} {suffix}" if value < 100 else f"{value:,.0f} {suffix}"
    return f"{size} B"


def parse_size(text):
    """'10MB', '512k', '2 GB', '4096' -> bytes."""
    raw = text.strip().upper().replace(" ", "")
    for suffix, factor in (("TB", 1 << 40), ("GB", 1 << 30), ("MB", 1 << 20),
                           ("KB", 1 << 10), ("T", 1 << 40), ("G", 1 << 30),
                           ("B", 1 << 20), ("K", 1 << 10)):
        if raw.endswith(suffix) and raw[: -len(suffix)]:
            body = raw[: -len(suffix)]
            if suffix == "B" and not body[-1].isdigit():
                continue
            try:
                return int(float(body) * factor)
            except ValueError:
                break
    try:
        return int(float(raw.rstrip("B")))
    except ValueError:
        raise argparse.ArgumentTypeError(f"cannot read size {text!r}")


def is_traversable(entry, scan):
    """Skip symlinks, junctions and other reparse points so we cannot loop."""
    try:
        if entry.is_symlink():
            return False
        return entry.is_dir(follow_symlinks=False)
    except OSError:
        scan.denied += 1
        return False


def entry_size(entry, scan):
    try:
        return entry.stat(follow_symlinks=False).st_size
    except OSError:
        scan.denied += 1
        return 0


def walk_size(path, scan):
    """Total bytes under path, iteratively so deep trees cannot blow the stack."""
    total = 0
    stack = [path]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as it:
                for entry in it:
                    if is_traversable(entry, scan):
                        stack.append(entry.path)
                    elif not entry.is_symlink():
                        total += entry_size(entry, scan)
                        scan.files += 1
        except (PermissionError, OSError):
            scan.denied += 1
    return total


def rank_children(root, scan):
    rows = []
    try:
        entries = list(os.scandir(root))
    except (PermissionError, OSError) as exc:
        print(f"bigdir: cannot read {root}: {exc}", file=sys.stderr)
        return None
    for entry in entries:
        if is_traversable(entry, scan):
            rows.append((entry.name + os.sep, walk_size(entry.path, scan)))
        elif not entry.is_symlink():
            size = entry_size(entry, scan)
            scan.files += 1
            rows.append((entry.name, size))
    return rows


def rank_files(root, scan):
    rows = []
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as it:
                for entry in it:
                    if is_traversable(entry, scan):
                        stack.append(entry.path)
                    elif not entry.is_symlink():
                        size = entry_size(entry, scan)
                        scan.files += 1
                        rows.append((os.path.relpath(entry.path, root), size))
        except (PermissionError, OSError):
            scan.denied += 1
    return rows


def bar(fraction, width=28):
    if fraction <= 0:
        return " " * width
    filled = fraction * width
    whole = int(filled)
    out = "█" * whole
    remainder = filled - whole
    if whole < width and remainder > 0:
        out += BLOCKS[min(int(remainder * len(BLOCKS)), len(BLOCKS) - 1)]
    return out.ljust(width)


def render(rows, total, limit, name_width=40):
    shown = rows[:limit]
    if not shown:
        return
    width = min(name_width, max(len(n) for n, _ in shown))
    for name, size in shown:
        label = name if len(name) <= width else "…" + name[-(width - 1):]
        share = (size / total) if total else 0
        print(f"{label.ljust(width)}  {human(size).rjust(9)}  {share * 100:5.1f}%  {bar(share)}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="bigdir",
        description="Find what is eating your disk, ranked, with bars.",
        epilog="examples: bigdir.py | bigdir.py C:\\Users -n 15 | bigdir.py . --files --min 100MB",
    )
    parser.add_argument("path", nargs="?", default=".", help="directory to scan (default: .)")
    parser.add_argument("-n", type=int, default=20, metavar="N", help="how many rows (default: 20)")
    parser.add_argument("--files", action="store_true", help="rank individual files instead of folders")
    parser.add_argument("--min", type=parse_size, default=0, metavar="SIZE",
                        help="hide anything smaller, e.g. 10MB")
    parser.add_argument("--json", action="store_true", help="machine readable output")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args(argv)

    root = os.path.abspath(args.path)
    if not os.path.isdir(root):
        print(f"bigdir: {root} is not a directory", file=sys.stderr)
        return 1

    scan = Scan()
    started = time.time()
    rows = rank_files(root, scan) if args.files else rank_children(root, scan)
    if rows is None:
        return 1
    elapsed = time.time() - started

    total = sum(size for _, size in rows)
    rows = [r for r in rows if r[1] >= args.min]
    rows.sort(key=lambda r: r[1], reverse=True)

    if args.json:
        print(json.dumps({
            "path": root,
            "total_bytes": total,
            "files_scanned": scan.files,
            "unreadable": scan.denied,
            "seconds": round(elapsed, 3),
            "entries": [{"name": n, "bytes": s} for n, s in rows[: args.n]],
        }, indent=2))
        return 0

    print(f"\n{root}\n")
    if not rows:
        print("Nothing here above the size filter.")
        return 0
    render(rows, total, args.n)

    hidden = len(rows) - args.n
    print()
    summary = f"{human(total)} total  ·  {scan.files:,} files  ·  {elapsed:.1f}s"
    if hidden > 0:
        summary += f"  ·  {hidden} more row(s) hidden"
    if scan.denied:
        summary += f"  ·  {scan.denied} unreadable"
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
