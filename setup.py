#!/usr/bin/env python3
"""
Il Pashturalo - Setup (Cross-Platform)
Installa il sistema multi-agent nel progetto target.

Usage:
    cd /path/to/project
    python /path/to/pashturalo/setup.py
"""

import shutil
import json
import sys
import os
from pathlib import Path
from datetime import datetime, timezone

# Abilita colori ANSI su Windows 10+
if sys.platform == "win32":
    os.system("")

PURPLE = "\033[0;35m"
GREEN = "\033[0;32m"
YELLOW = "\033[1;33m"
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

SCRIPT_FILES = [
    "session_manager.py",
    "tavola_rotonda.py",
    "report_generator.py",
]

MEMORY_TEMPLATE = """# Il Pashturalo - Agent Memory

## Project Context
<!-- Il director aggiorna questa sezione con info sul progetto analizzato -->

## Analysis Patterns
<!-- Pattern ricorrenti trovati nelle analisi -->

## User Preferences
<!-- Preferenze dell'utente: agenti favoriti, profondita' preferita -->

## Session History
<!-- Ultime sessioni: data, soggetto, score, findings critici -->
"""


def main():
    bundle_dir = Path(__file__).resolve().parent
    project_root = Path.cwd().resolve()

    print(f"{PURPLE}")
    print("  +==========================================+")
    print("  |     IL PASHTURALO - SETUP                |")
    print("  |     La Tavola Rotonda Multi-Agent        |")
    print("  +==========================================+")
    print(f"{NC}")

    if bundle_dir == project_root:
        print(f"{YELLOW}[WARN] Stai eseguendo setup nella directory del bundle stesso.{NC}")
        print(f"{YELLOW}       Per installare in un progetto: cd /path/to/project && python {__file__}{NC}")
        resp = input("Continuare comunque? (y/N) ").strip().lower()
        if resp != "y":
            sys.exit(1)

    # 1. Copia agent files in .claude/agents/ (dove Claude Code li scopre)
    print(f"{GREEN}[1/5] Copiando agent files...{NC}")
    agents_dir = project_root / ".claude" / "agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    for name in AGENT_FILES:
        src = bundle_dir / "agents" / name
        if src.exists():
            shutil.copy2(src, agents_dir / name)
            print(f"       -> .claude/agents/{name}")

    # 2. Configura runtime
    print(f"{GREEN}[2/5] Configurando runtime (.pashturalo/)...{NC}")
    pash_dir = project_root / ".pashturalo"
    scripts_dir = pash_dir / "scripts"
    sessions_dir = pash_dir / "sessions"
    scripts_dir.mkdir(parents=True, exist_ok=True)
    sessions_dir.mkdir(parents=True, exist_ok=True)
    for name in SCRIPT_FILES:
        src = bundle_dir / "scripts" / name
        if src.exists():
            shutil.copy2(src, scripts_dir / name)
            print(f"       -> .pashturalo/scripts/{name}")

    # 3. Agent memory
    print(f"{GREEN}[3/5] Configurando agent memory...{NC}")
    memory_dir = project_root / "agent-memory" / "pashturalo"
    memory_dir.mkdir(parents=True, exist_ok=True)
    memory_file = memory_dir / "MEMORY.md"
    if not memory_file.exists():
        memory_file.write_text(MEMORY_TEMPLATE, encoding="utf-8")
        print("       -> agent-memory/pashturalo/MEMORY.md (creato)")
    else:
        print("       -> agent-memory/pashturalo/MEMORY.md (esistente, preservato)")

    # 4. Config
    print(f"{GREEN}[4/5] Salvando configurazione...{NC}")
    config = {
        "source": str(bundle_dir),
        "installed": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "version": "1.0.0",
    }
    (pash_dir / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    print("       -> .pashturalo/config.json")

    # 5. Gitignore
    print(f"{GREEN}[5/5] Aggiornando .gitignore...{NC}")
    gitignore = project_root / ".gitignore"
    entry = ".pashturalo/sessions/"
    if gitignore.exists():
        content = gitignore.read_text(encoding="utf-8")
        if entry not in content:
            with open(gitignore, "a", encoding="utf-8") as f:
                f.write(f"\n# Pashturalo session data\n{entry}\n")
            print("       -> .gitignore aggiornato")
        else:
            print("       -> .gitignore gia' configurato")
    else:
        print("       -> Nessun .gitignore trovato (skip)")

    print()
    print(f"{PURPLE}=========================================={NC}")
    print(f"{GREEN}  INSTALLAZIONE COMPLETATA!{NC}")
    print(f"{PURPLE}=========================================={NC}")
    print()
    print("  Usa: /pashturalo [soggetto]")
    print(f"  Per rimuovere: python {bundle_dir / 'uninstall.py'}")
    print()


if __name__ == "__main__":
    main()
