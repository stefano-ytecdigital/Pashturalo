#!/usr/bin/env python3
"""
Il Pashturalo - Uninstall (Cross-Platform)
Rimuove il sistema multi-agent dal progetto target.

Usage:
    cd /path/to/project
    python /path/to/pashturalo/uninstall.py
"""

import shutil
import sys
import os
from pathlib import Path

if sys.platform == "win32":
    os.system("")

RED = "\033[0;31m"
GREEN = "\033[0;32m"
YELLOW = "\033[1;33m"
PURPLE = "\033[0;35m"
NC = "\033[0m"

AGENT_FILES = [
    "pashturalo.md",
    "chain-of-doubt.md",
    "failure-audit.md",
    "anti-expert.md",
    "edge-case-stress-test.md",
    "constraint-flip.md",
    "role-collision.md",
    "silent-assumption-extractor.md",
]


def main():
    project_root = Path.cwd().resolve()

    print(f"{PURPLE}")
    print("  +==========================================+")
    print("  |     IL PASHTURALO - UNINSTALL            |")
    print("  +==========================================+")
    print(f"{NC}")

    # 1. Rimuovi agent files da .claude/agents/
    print(f"{RED}[1/3] Rimuovendo agent files...{NC}")
    agents_dir = project_root / ".claude" / "agents"
    for name in AGENT_FILES:
        f = agents_dir / name
        if f.exists():
            f.unlink()
            print(f"       x .claude/agents/{name}")
    # Rimuovi .claude/agents/ se vuota
    try:
        agents_dir.rmdir()
        print("       x .claude/agents/ (vuota, rimossa)")
    except (OSError, FileNotFoundError):
        pass

    # 2. Rimuovi runtime
    print(f"{RED}[2/3] Rimuovendo runtime (.pashturalo/)...{NC}")
    pash_dir = project_root / ".pashturalo"
    if pash_dir.exists():
        shutil.rmtree(pash_dir)
        print("       x .pashturalo/")

    # 3. Preserva memory
    print(f"{YELLOW}[3/3] Preservando agent memory...{NC}")
    memory_dir = project_root / "agent-memory" / "pashturalo"
    if memory_dir.exists():
        print("       -> agent-memory/pashturalo/ PRESERVATA (contiene i tuoi dati)")
        print("       -> Per rimuoverla manualmente: elimina agent-memory/pashturalo/")

    print()
    print(f"{PURPLE}=========================================={NC}")
    print(f"{GREEN}  DISINSTALLAZIONE COMPLETATA!{NC}")
    print(f"{PURPLE}=========================================={NC}")
    print()


if __name__ == "__main__":
    main()
