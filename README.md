# dedup

**Find and manage duplicate files.** Single-file Python, zero dependencies. Scans directories by size and SHA-256 hash to identify exact duplicates.

## Install

```bash
curl -O https://raw.githubusercontent.com/milishiajay/dedup/main/dedup.py
chmod +x dedup.py
sudo mv dedup.py /usr/local/bin/dedup
```

Or clone and run directly:

```bash
git clone https://github.com/milishiajay/dedup.git
cd dedup
python3 dedup.py --help
```

## Quick Start

```bash
# Scan current directory for duplicates
dedup scan .

# Only check files larger than 1MB
dedup scan --min-size 1M ~/Downloads

# Show a duplicate report
dedup report ~/Documents
```

## How It Works

1. **Size pass** — groups files by size, skips unique-sized files
2. **Hash pass** — SHA-256 hashes only size-duplicate candidates
3. **Report** — shows groups of identical files with wasted space

## Pro Upgrade — $3-5 one-time

Unlock auto-cleanup (delete, hardlink, symlink), dry-run reports, partial-hash mode, and JSON/CSV exports.

Send $3-5 to one of these addresses, then email the transaction hash to `pro@dedup.dev`:

- **ETH / Arbitrum:** `0xCCB45f967133BfA2a15300dFB9f11b838c717Aa7`
- **SOL:** `5au1npXjnAJzAaUZPJjocmguvKfeQAqZDcj1L2uW8b1a`

Include your wallet address for license key generation.

Run `dedup --pro` anytime to see these addresses.

## Requirements

- Python 3.8+
- No pip dependencies (stdlib only)
