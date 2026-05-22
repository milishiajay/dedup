#!/usr/bin/env python3
"""
dedup — find and manage duplicate files.

Usage:
  dedup scan <directory>             Find duplicate files (by hash)
  dedup scan --min-size 1M <dir>     Only check files larger than 1M
  dedup report <directory>           Show duplicate file report
  dedup clean --dry-run <directory>  Show what would be deleted (Pro only)
  dedup clean <directory>            Auto-clean duplicates, keep one copy (Pro only)
  dedup --pro                        Show pro upgrade wallet addresses
  dedup --version                    Show version
  dedup --help                       Show this help
"""

import argparse
import hashlib
import os
import sys
from collections import defaultdict
from typing import Dict, List, Tuple

VERSION = "1.0.0"

PRO_WALLETS = {
    "ETH/Arbitrum": "0xCCB45f967133BfA2a15300dFB9f11b838c717Aa7",
    "SOL":          "5au1npXjnAJzAaUZPJjocmguvKfeQAqZDcj1L2uW8b1a",
}

PRO_PRICE = "$3-5 one-time"

RED = "\033[91m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
GREEN = "\033[92m"
DIM = "\033[2m"
BOLD = "\033[1m"
RESET = "\033[0m"


def show_pro():
    """Display pro upgrade information and wallet addresses."""
    print(f"{BOLD}{CYAN}╔══════════════════════════════════════════╗{RESET}")
    print(f"{BOLD}{CYAN}║        dedup Pro Upgrade                 ║{RESET}")
    print(f"{BOLD}{CYAN}╚══════════════════════════════════════════╝{RESET}")
    print()
    print(f"  {BOLD}Price:{RESET} {PRO_PRICE}")
    print()
    print(f"  {BOLD}Pro Features:{RESET}")
    print(f"  {GREEN}✦{RESET} Auto-cleanup — automatically replace dupes with hardlinks/symlinks")
    print(f"  {GREEN}✦{RESET} Dry-run reports — preview savings before acting")
    print(f"  {GREEN}✦{RESET} Partial-hash mode — skip full hashes for unmatched files")
    print(f"  {GREEN}✦{RESET} Delete, hardlink, or symlink duplicate resolution")
    print(f"  {GREEN}✦{RESET} Recursive dedup across nested directories")
    print(f"  {GREEN}✦{RESET} JSON/CSV export of duplicate reports")
    print()
    print(f"  {BOLD}To upgrade, send {PRO_PRICE} to:{RESET}")
    print()
    for chain, addr in PRO_WALLETS.items():
        print(f"  {YELLOW}{chain:>14}{RESET}: {addr}")
    print()
    print(f"  {DIM}After payment, email tx hash to pro@dedup.dev{RESET}")
    print(f"  {DIM}Include your ETH/SOL address for license key generation.{RESET}")
    print()


def parse_size(size_str: str) -> int:
    """Parse human-readable size string to bytes."""
    size_str = size_str.strip().upper()
    multipliers = {"B": 1, "K": 1024, "KB": 1024, "M": 1024**2, "MB": 1024**2,
                   "G": 1024**3, "GB": 1024**3, "T": 1024**4, "TB": 1024**4}
    for suffix, mult in sorted(multipliers.items(), key=lambda x: -len(x[0])):
        if size_str.endswith(suffix):
            try:
                return int(float(size_str[:-len(suffix)]) * mult)
            except ValueError:
                pass
    try:
        return int(size_str)
    except ValueError:
        return 0


def format_size(size: int) -> str:
    """Format bytes to human-readable string."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if abs(size) < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} PB"


def file_hash(path: str, partial: bool = False) -> str:
    """Compute SHA-256 hash of a file. Partial mode reads first 4KB only."""
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            if partial:
                h.update(f.read(4096))
            else:
                for chunk in iter(lambda: f.read(65536), b""):
                    h.update(chunk)
        return h.hexdigest()
    except (OSError, PermissionError) as e:
        return f"ERROR:{e}"


def find_duplicates(directory: str, min_size: int = 0) -> Dict[str, List[str]]:
    """Scan directory and return dict of hash -> list of file paths."""
    size_map: Dict[int, List[str]] = defaultdict(list)

    print(f"{DIM}Scanning files in {directory}...{RESET}")
    file_count = 0
    for root, dirs, files in os.walk(directory):
        for fname in files:
            fpath = os.path.join(root, fname)
            try:
                fsize = os.path.getsize(fpath)
                if fsize >= min_size:
                    size_map[fsize].append(fpath)
                    file_count += 1
            except OSError:
                continue

    # Only hash files that share a size with at least one other file
    candidates = {s: paths for s, paths in size_map.items() if len(paths) > 1}
    if not candidates:
        print(f"{YELLOW}No potential duplicates found (scanned {file_count} files).{RESET}")
        return {}

    total_candidates = sum(len(v) for v in candidates.values())
    print(f"{DIM}Found {total_candidates} candidate files across {len(candidates)} size groups.{RESET}")
    print(f"{DIM}Computing SHA-256 hashes...{RESET}")

    hash_map: Dict[str, List[str]] = defaultdict(list)
    done = 0
    for paths in candidates.values():
        for path in paths:
            fh = file_hash(path)
            hash_map[fh].append(path)
            done += 1
            if done % 10 == 0 or done == total_candidates:
                print(f"\r{DIM}  Hashed {done}/{total_candidates} files...{RESET}", end="", flush=True)
    print()

    # Only return groups with actual duplicates
    return {h: paths for h, paths in hash_map.items() if len(paths) > 1}


def print_report(dupes: Dict[str, List[str]], directory: str):
    """Print a human-readable duplicate file report."""
    if not dupes:
        print(f"{GREEN}No duplicate files found in {directory}.{RESET}")
        return

    total_wasted = 0
    group_count = len(dupes)
    dup_count = sum(len(v) - 1 for v in dupes.values())

    print(f"\n{BOLD}{CYAN}═══ Duplicate File Report ═══{RESET}\n")
    print(f"{BOLD}Directory:{RESET} {directory}")
    print(f"{BOLD}Duplicate groups:{RESET} {group_count}")
    print(f"{BOLD}Duplicate files:{RESET} {dup_count} (copies beyond the first)")
    print()

    for i, (h, paths) in enumerate(dupes.items(), 1):
        sizes = set()
        for p in paths:
            try:
                sizes.add(os.path.getsize(p))
            except OSError:
                pass
        fsize = max(sizes) if sizes else 0
        wasted = fsize * (len(paths) - 1)
        total_wasted += wasted

        print(f"{BOLD}Group {i}:{RESET} {len(paths)} copies, {format_size(fsize)} each "
              f"({RED}{format_size(wasted)} wasted{RESET})")
        for p in paths:
            print(f"  {DIM}{p}{RESET}")
        print()

    print(f"{BOLD}Total wasted space:{RESET} {RED}{format_size(total_wasted)}{RESET}")
    print()
    print(f"{YELLOW}{DIM}To clean up duplicates, upgrade to dedup Pro: dedup --pro{RESET}")


def pro_clean(directory: str, dry_run: bool = False):
    """Pro feature: clean up duplicates. Not available in free version."""
    print(f"{RED}{BOLD}Pro feature not available in free version.{RESET}")
    print(f"{DIM}The 'clean' command requires dedup Pro.{RESET}")
    print()
    show_pro()
    sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="dedup — find and manage duplicate files",
        add_help=False,
    )
    parser.add_argument("command", nargs="?", default=None,
                        help="Command: scan, report, clean")
    parser.add_argument("directory", nargs="?", default=".",
                        help="Directory to scan")
    parser.add_argument("--min-size", type=str, default="0",
                        help="Minimum file size to check (e.g. 1M, 100K)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Preview what would be deleted (clean command)")
    parser.add_argument("--pro", action="store_true",
                        help="Show pro upgrade information")
    parser.add_argument("--version", action="store_true",
                        help="Show version")
    parser.add_argument("--help", action="store_true",
                        help="Show help")

    args = parser.parse_args()

    if args.help:
        print(__doc__)
        sys.exit(0)

    if args.version:
        print(f"dedup v{VERSION}")
        sys.exit(0)

    if args.pro:
        show_pro()
        sys.exit(0)

    if args.command is None:
        print(__doc__)
        sys.exit(0)

    command = args.command.lower()

    if command == "scan":
        min_size = parse_size(args.min_size)
        dupes = find_duplicates(args.directory, min_size)
        print_report(dupes, args.directory)

    elif command == "report":
        dupes = find_duplicates(args.directory)
        print_report(dupes, args.directory)

    elif command == "clean":
        pro_clean(args.directory, args.dry_run)

    else:
        print(f"{RED}Unknown command: {command}{RESET}")
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
