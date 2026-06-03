#!/usr/bin/env python3
"""
Astral Core Memory — Odysseus Integration Setup
Generation Timestamp: 2026-06-03T18:30:00Z
Version: 1.0.0

Repository: Suo-commerce/memory-odysseus

Setup script that configures Astral Core as an MCP memory backend
for the Odysseus AI workspace. Handles detection, configuration,
skill installation, and optional ChromaDB memory import.

Repository structure:
    memory-odysseus/
    ├── README.md                        ← SEO-optimised GitHub README
    ├── LICENSE                          ← MIT
    ├── pyproject.toml                   ← modern Python packaging
    ├── astral_odysseus_setup.py         ← THIS FILE — setup entry point
    ├── skills/
    │   └── astral-memory.md             ← agent skill instructions
    ├── importers/
    │   └── chromadb_import.py           ← ChromaDB → Astral Core migration
    ├── docs/
    │   └── STRATEGY.md                  ← integration strategy (internal)
    └── .github/
        └── workflows/
            └── ci.yml                   ← lint + smoke test

Usage:
    # Auto-detect everything and configure
    python astral_odysseus_setup.py

    # Specify paths explicitly
    python astral_odysseus_setup.py --astral-core ./astral-core --odysseus-dir ./odysseus

    # Generate MCP config only (print to stdout)
    python astral_odysseus_setup.py --config-only

    # Import existing ChromaDB memories into Astral Core
    python astral_odysseus_setup.py --import-chromadb ./data/chroma/

    # Verify existing setup
    python astral_odysseus_setup.py --verify
"""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime, timezone


# ─── Constants ────────────────────────────────────────────────────────────────

VERSION = "1.0.0"
ASTRAL_CORE_DEFAULT_PORT = 8090
ASTRAL_CORE_MCP_COMMAND = "astral-core"
SKILL_FILENAME = "astral-memory.md"

# Common Odysseus install locations
ODYSSEUS_SEARCH_PATHS = [
    Path.cwd() / "odysseus",
    Path.cwd(),
    Path.home() / "odysseus",
    Path.home() / "projects" / "odysseus",
    Path("/opt/odysseus"),
]

# Common Astral Core binary locations
ASTRAL_CORE_SEARCH_PATHS = [
    Path.cwd() / "astral-core",
    Path.home() / ".local" / "bin" / "astral-core",
    Path("/usr/local/bin/astral-core"),
    Path.home() / ".astral-core" / "astral-core",
]

# Platform-specific binary names
if platform.system() == "Windows":
    ASTRAL_CORE_BINARY = "astral-core.exe"
else:
    ASTRAL_CORE_BINARY = "astral-core"


# ─── Detection ────────────────────────────────────────────────────────────────

def find_astral_core_binary() -> Path | None:
    """Locate the Astral Core binary on the system."""

    # 1. Check PATH first (most common for installed binaries)
    which_result = shutil.which(ASTRAL_CORE_BINARY)
    if which_result:
        return Path(which_result)

    # 2. Check common locations
    for search_path in ASTRAL_CORE_SEARCH_PATHS:
        candidate = search_path if search_path.name == ASTRAL_CORE_BINARY else search_path
        if candidate.exists() and candidate.is_file():
            return candidate
        # Also check with platform extension
        with_ext = search_path.with_name(ASTRAL_CORE_BINARY)
        if with_ext.exists() and with_ext.is_file():
            return with_ext

    # 3. Check current directory
    local = Path.cwd() / ASTRAL_CORE_BINARY
    if local.exists():
        return local

    return None


def find_odysseus_dir() -> Path | None:
    """Locate the Odysseus installation directory."""

    for search_path in ODYSSEUS_SEARCH_PATHS:
        # Odysseus has a distinctive file structure
        if (search_path / "app.py").exists() and (
            (search_path / "services").exists()
            or (search_path / "routes").exists()
            or (search_path / "docker-compose.yml").exists()
        ):
            return search_path

    return None


def check_astral_core_running(port: int = ASTRAL_CORE_DEFAULT_PORT) -> bool:
    """Check if Astral Core's REST API is already running."""
    try:
        url = f"http://localhost:{port}/health"
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode())
            return data.get("status") in ("ok", "healthy", "degraded")
    except (urllib.error.URLError, ConnectionRefusedError, TimeoutError, Exception):
        return False


def check_chromadb_data(odysseus_dir: Path) -> Path | None:
    """Check if Odysseus has existing ChromaDB data to import."""
    chroma_dir = odysseus_dir / "data" / "chroma"
    if chroma_dir.exists() and any(chroma_dir.iterdir()):
        return chroma_dir
    return None


def get_astral_core_version(binary_path: Path) -> str | None:
    """Get the version string from the Astral Core binary."""
    try:
        result = subprocess.run(
            [str(binary_path), "--version"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError, PermissionError):
        pass
    return None


# ─── Configuration Generation ─────────────────────────────────────────────────

def generate_mcp_config(
    binary_path: Path | None = None,
    data_dir: str = "./data/astral/",
    use_rust_binary: bool = True,
) -> dict:
    """Generate the MCP server configuration block for Odysseus settings."""

    if use_rust_binary and binary_path:
        command = str(binary_path)
        args = ["mcp", "--data-dir", data_dir]
    else:
        # Fallback: assume astral-core is in PATH
        command = ASTRAL_CORE_MCP_COMMAND
        args = ["mcp"]

    return {
        "mcpServers": {
            "astral-core": {
                "type": "local",
                "command": command,
                "args": args,
                "env": {
                    "ASTRAL_DATA_DIR": data_dir,
                },
                "enabled": True,
            }
        }
    }


def generate_docker_mcp_config() -> dict:
    """Generate MCP config for Docker Compose deployments."""
    return {
        "mcpServers": {
            "astral-core": {
                "type": "local",
                "command": "/app/astral-core",
                "args": ["mcp", "--data-dir", "/data/astral/"],
                "env": {
                    "ASTRAL_DATA_DIR": "/data/astral/",
                },
                "enabled": True,
            }
        }
    }


# ─── Skill Installation ──────────────────────────────────────────────────────

def install_skill(odysseus_dir: Path) -> bool:
    """Copy the Astral Core skill file to Odysseus's skills directory."""

    # Find the skill file relative to this script
    script_dir = Path(__file__).parent
    skill_source = script_dir / "skills" / SKILL_FILENAME

    if not skill_source.exists():
        print(f"  ✗ Skill file not found at {skill_source}")
        print(f"    Download from: https://github.com/Suo-commerce/memory-odysseus")
        return False

    # Odysseus skills can be in different locations
    skills_candidates = [
        odysseus_dir / "skills",
        odysseus_dir / "data" / "skills",
        odysseus_dir / "static" / "skills",
    ]

    target_dir = None
    for candidate in skills_candidates:
        if candidate.exists():
            target_dir = candidate
            break

    if target_dir is None:
        # Create skills directory if none exists
        target_dir = odysseus_dir / "skills"
        target_dir.mkdir(parents=True, exist_ok=True)
        print(f"  ✓ Created skills directory: {target_dir}")

    target_path = target_dir / SKILL_FILENAME
    shutil.copy2(skill_source, target_path)
    print(f"  ✓ Skill installed: {target_path}")
    return True


# ─── ChromaDB Import ─────────────────────────────────────────────────────────

def import_chromadb(
    chroma_dir: Path,
    astral_port: int = ASTRAL_CORE_DEFAULT_PORT,
    dry_run: bool = False,
) -> dict:
    """
    Import memories from Odysseus's ChromaDB into Astral Core.

    This reads ChromaDB's persistent storage and sends each document
    through Astral Core's ingest endpoint (which applies the surprise
    gate — duplicates are automatically filtered).

    Returns import statistics.
    """
    stats = {"found": 0, "imported": 0, "filtered": 0, "errors": 0}

    # Try to read ChromaDB data
    # ChromaDB stores data in SQLite + parquet files
    memory_json = chroma_dir.parent / "memory.json"

    if memory_json.exists():
        # Odysseus also keeps a memory.json alongside ChromaDB
        try:
            with open(memory_json, "r", encoding="utf-8") as f:
                memories = json.load(f)

            if isinstance(memories, list):
                items = memories
            elif isinstance(memories, dict):
                items = memories.get("memories", memories.get("items", []))
            else:
                items = []

            stats["found"] = len(items)
            print(f"\n  Found {len(items)} memories in memory.json")

            if dry_run:
                print("  [DRY RUN] Would import these memories into Astral Core")
                for i, item in enumerate(items[:5]):
                    text = item.get("text", item.get("content", str(item)))[:80]
                    print(f"    {i+1}. {text}...")
                if len(items) > 5:
                    print(f"    ... and {len(items) - 5} more")
                return stats

            # Send each memory through Astral Core's ingest endpoint
            for item in items:
                text = item.get("text", item.get("content", ""))
                if not text or not text.strip():
                    continue

                payload = json.dumps({
                    "text": text,
                    "source": "odysseus-chromadb-import",
                    "category": item.get("category", "fact"),
                }).encode("utf-8")

                try:
                    req = urllib.request.Request(
                        f"http://localhost:{astral_port}/v1/memory/ingest",
                        data=payload,
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        result = json.loads(resp.read().decode())
                        if result.get("stored", False):
                            stats["imported"] += 1
                        else:
                            stats["filtered"] += 1
                except Exception as e:
                    stats["errors"] += 1
                    if stats["errors"] <= 3:
                        print(f"  ✗ Import error: {e}")

        except (json.JSONDecodeError, IOError) as e:
            print(f"  ✗ Could not read memory.json: {e}")
            stats["errors"] += 1
    else:
        print(f"\n  No memory.json found at {memory_json}")
        print("  ChromaDB direct import requires the 'chromadb' Python package.")
        print("  Install with: pip install chromadb")
        print("  Then run: python -m importers.chromadb_import {chroma_dir}")

    return stats


# ─── Verification ─────────────────────────────────────────────────────────────

def verify_setup(
    binary_path: Path | None,
    odysseus_dir: Path | None,
    port: int = ASTRAL_CORE_DEFAULT_PORT,
) -> list[tuple[str, bool, str]]:
    """Run verification checks on the integration setup."""

    checks = []

    # 1. Astral Core binary exists
    if binary_path and binary_path.exists():
        version = get_astral_core_version(binary_path) or "unknown"
        checks.append(("Astral Core binary", True, f"{binary_path} ({version})"))
    else:
        checks.append(("Astral Core binary", False, "Not found in PATH or common locations"))

    # 2. Astral Core REST API running
    running = check_astral_core_running(port)
    if running:
        checks.append(("Astral Core API", True, f"Healthy on port {port}"))
    else:
        checks.append(("Astral Core API", False, f"Not responding on port {port}"))

    # 3. Odysseus directory found
    if odysseus_dir and odysseus_dir.exists():
        checks.append(("Odysseus directory", True, str(odysseus_dir)))
    else:
        checks.append(("Odysseus directory", False, "Not found"))

    # 4. Skill file installed
    if odysseus_dir:
        skill_candidates = [
            odysseus_dir / "skills" / SKILL_FILENAME,
            odysseus_dir / "data" / "skills" / SKILL_FILENAME,
        ]
        skill_found = any(p.exists() for p in skill_candidates)
        if skill_found:
            found_path = next(p for p in skill_candidates if p.exists())
            checks.append(("Skill file", True, str(found_path)))
        else:
            checks.append(("Skill file", False, "Not installed — run setup to install"))

    # 5. MCP config present in Odysseus settings
    if odysseus_dir:
        settings_path = odysseus_dir / "data" / "settings.json"
        if settings_path.exists():
            try:
                with open(settings_path, "r") as f:
                    settings = json.load(f)
                mcp_servers = settings.get("mcpServers", {})
                if "astral-core" in mcp_servers:
                    checks.append(("MCP config", True, "astral-core registered in settings.json"))
                else:
                    checks.append(("MCP config", False, "astral-core not in settings.json mcpServers"))
            except (json.JSONDecodeError, IOError):
                checks.append(("MCP config", False, "Could not read settings.json"))
        else:
            checks.append(("MCP config", False, "settings.json not found — add config manually"))

    # 6. ChromaDB data available for import
    if odysseus_dir:
        chroma = check_chromadb_data(odysseus_dir)
        if chroma:
            checks.append(("ChromaDB data", True, f"Found at {chroma} — available for import"))
        else:
            checks.append(("ChromaDB data", False, "No existing ChromaDB data (fresh install)"))

    return checks


# ─── Main CLI ─────────────────────────────────────────────────────────────────

def print_banner():
    """Print the setup banner."""
    print()
    print("  ╔══════════════════════════════════════════════════════════╗")
    print("  ║  Astral Core Memory — Odysseus Integration Setup v1.0   ║")
    print("  ║  Local-first AI memory that decides what matters        ║")
    print("  ╚══════════════════════════════════════════════════════════╝")
    print()


def print_check(name: str, passed: bool, detail: str):
    """Print a verification check result."""
    icon = "✓" if passed else "✗"
    color_start = "\033[92m" if passed else "\033[91m"
    color_end = "\033[0m"
    print(f"  {color_start}{icon}{color_end} {name}: {detail}")


def main():
    parser = argparse.ArgumentParser(
        description="Configure Astral Core as an MCP memory backend for Odysseus",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python astral_odysseus_setup.py                    # Auto-detect and configure
  python astral_odysseus_setup.py --config-only      # Print MCP config JSON
  python astral_odysseus_setup.py --verify            # Check existing setup
  python astral_odysseus_setup.py --import-chromadb   # Import ChromaDB memories
        """,
    )

    parser.add_argument(
        "--astral-core", type=Path, default=None,
        help="Path to astral-core binary (auto-detected if not specified)",
    )
    parser.add_argument(
        "--odysseus-dir", type=Path, default=None,
        help="Path to Odysseus installation directory (auto-detected if not specified)",
    )
    parser.add_argument(
        "--port", type=int, default=ASTRAL_CORE_DEFAULT_PORT,
        help=f"Astral Core REST API port (default: {ASTRAL_CORE_DEFAULT_PORT})",
    )
    parser.add_argument(
        "--data-dir", type=str, default="./data/astral/",
        help="Astral Core data directory (default: ./data/astral/)",
    )
    parser.add_argument(
        "--config-only", action="store_true",
        help="Print MCP config JSON to stdout and exit",
    )
    parser.add_argument(
        "--docker", action="store_true",
        help="Generate config for Docker Compose deployment",
    )
    parser.add_argument(
        "--verify", action="store_true",
        help="Verify existing integration setup",
    )
    parser.add_argument(
        "--import-chromadb", type=Path, nargs="?", const=True, default=None,
        help="Import ChromaDB memories into Astral Core (optionally specify chroma dir)",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Preview import without making changes",
    )
    parser.add_argument(
        "--skip-skill", action="store_true",
        help="Skip skill file installation",
    )

    args = parser.parse_args()

    # ── Config-only mode ──────────────────────────────────────────────────
    if args.config_only:
        if args.docker:
            config = generate_docker_mcp_config()
        else:
            binary = args.astral_core or find_astral_core_binary()
            config = generate_mcp_config(
                binary_path=binary,
                data_dir=args.data_dir,
                use_rust_binary=binary is not None,
            )
        print(json.dumps(config, indent=2))
        return 0

    print_banner()

    # ── Detection phase ───────────────────────────────────────────────────
    print("  Detecting environment...")
    print()

    binary_path = args.astral_core or find_astral_core_binary()
    odysseus_dir = args.odysseus_dir or find_odysseus_dir()

    if binary_path:
        version = get_astral_core_version(binary_path) or "detected"
        print(f"  ✓ Astral Core: {binary_path} ({version})")
    else:
        print("  ✗ Astral Core binary not found")
        print("    Download from: https://github.com/Suo-commerce/astralcore/releases")
        print("    Or specify with: --astral-core /path/to/astral-core")
        print()

    if odysseus_dir:
        print(f"  ✓ Odysseus: {odysseus_dir}")
    else:
        print("  ✗ Odysseus directory not found")
        print("    Specify with: --odysseus-dir /path/to/odysseus")
        print()

    api_running = check_astral_core_running(args.port)
    if api_running:
        print(f"  ✓ Astral Core API: running on port {args.port}")
    else:
        print(f"  ○ Astral Core API: not running on port {args.port} (optional for MCP)")

    print()

    # ── Verify mode ───────────────────────────────────────────────────────
    if args.verify:
        print("  Running verification checks...")
        print()
        checks = verify_setup(binary_path, odysseus_dir, args.port)
        passed = 0
        total = len(checks)
        for name, ok, detail in checks:
            print_check(name, ok, detail)
            if ok:
                passed += 1
        print()
        print(f"  Result: {passed}/{total} checks passed")
        return 0 if passed == total else 1

    # ── Import mode ───────────────────────────────────────────────────────
    if args.import_chromadb is not None:
        if not api_running:
            print("  ✗ Astral Core API must be running for import")
            print(f"    Start with: {binary_path or 'astral-core'} serve --port {args.port}")
            return 1

        if isinstance(args.import_chromadb, Path):
            chroma_dir = args.import_chromadb
        elif odysseus_dir:
            chroma_dir = odysseus_dir / "data" / "chroma"
        else:
            print("  ✗ Specify ChromaDB directory or Odysseus path")
            return 1

        print(f"  Importing from: {chroma_dir}")
        stats = import_chromadb(chroma_dir, args.port, dry_run=args.dry_run)
        print()
        print(f"  Import complete:")
        print(f"    Found:    {stats['found']}")
        print(f"    Imported: {stats['imported']} (passed surprise gate)")
        print(f"    Filtered: {stats['filtered']} (already known)")
        print(f"    Errors:   {stats['errors']}")
        return 0

    # ── Setup mode (default) ──────────────────────────────────────────────

    # 1. Generate MCP config
    print("  ── Step 1: MCP Configuration ──")
    print()

    if args.docker:
        config = generate_docker_mcp_config()
    else:
        config = generate_mcp_config(
            binary_path=binary_path,
            data_dir=args.data_dir,
            use_rust_binary=binary_path is not None,
        )

    config_json = json.dumps(config, indent=2)
    print("  Add this to your Odysseus MCP settings:")
    print()
    for line in config_json.split("\n"):
        print(f"    {line}")
    print()

    # Try to write to Odysseus settings if directory found
    if odysseus_dir:
        settings_path = odysseus_dir / "data" / "settings.json"
        if settings_path.exists():
            try:
                with open(settings_path, "r") as f:
                    settings = json.load(f)
                existing_mcp = settings.get("mcpServers", {})
                if "astral-core" not in existing_mcp:
                    existing_mcp.update(config["mcpServers"])
                    settings["mcpServers"] = existing_mcp
                    with open(settings_path, "w") as f:
                        json.dump(settings, f, indent=2)
                    print(f"  ✓ MCP config written to {settings_path}")
                else:
                    print(f"  ○ astral-core already configured in {settings_path}")
            except (json.JSONDecodeError, IOError, PermissionError) as e:
                print(f"  ✗ Could not update settings.json: {e}")
                print("    Add the config manually via Odysseus Settings > MCP Servers")
        else:
            print("  ○ settings.json not found — add config via Odysseus UI Settings")

    print()

    # 2. Install skill file
    if not args.skip_skill:
        print("  ── Step 2: Agent Skill Installation ──")
        print()
        if odysseus_dir:
            install_skill(odysseus_dir)
        else:
            script_dir = Path(__file__).parent
            skill_path = script_dir / "skills" / SKILL_FILENAME
            if skill_path.exists():
                print(f"  ○ Skill file available at: {skill_path}")
                print("    Copy to your Odysseus skills directory manually")
            else:
                print("  ○ Skill file will be available after cloning the full repo")
        print()

    # 3. Check for importable ChromaDB data
    if odysseus_dir:
        chroma = check_chromadb_data(odysseus_dir)
        if chroma:
            print("  ── Step 3: Existing Memory Import ──")
            print()
            print(f"  Found ChromaDB data at: {chroma}")
            print("  To import existing Odysseus memories into Astral Core:")
            print(f"    python {__file__} --import-chromadb --dry-run")
            print(f"    python {__file__} --import-chromadb")
            print()
            print("  The surprise gate will automatically filter duplicates.")
            print()

    # 4. Summary and next steps
    print("  ── Setup Complete ──")
    print()
    print("  Next steps:")
    print()
    if not binary_path:
        print("  1. Download Astral Core:")
        print("     https://github.com/Suo-commerce/astralcore/releases")
        print()
    if not api_running:
        cmd = str(binary_path) if binary_path else "astral-core"
        print(f"  {'1' if binary_path else '2'}. Start Astral Core:")
        print(f"     {cmd} serve --port {args.port}")
        print()
    print(f"  {'2' if binary_path else '3'}. Restart Odysseus:")
    print("     docker compose restart odysseus")
    print("     # or: python -m uvicorn app:app --host 127.0.0.1 --port 7000")
    print()
    print(f"  {'3' if binary_path else '4'}. Verify in Odysseus:")
    print("     Open Agent tab → the agent now has Astral Core memory tools")
    print("     Try: 'Use astral core to remember that I prefer dark mode'")
    print()
    print("  Verify setup at any time:")
    print(f"    python {__file__} --verify")
    print()
    print("  ─────────────────────────────────────────────────────")
    print("  Astral Core Memory — local-first AI memory")
    print("  that decides what matters.")
    print("  https://orbitalfortress.com")
    print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
