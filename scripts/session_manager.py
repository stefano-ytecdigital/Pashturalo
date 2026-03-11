#!/usr/bin/env python3
"""
Il Pashturalo - Session Manager
Gestisce il lifecycle delle sessioni di analisi.

Usage:
    python session_manager.py init [--sessions-dir DIR]
    python session_manager.py list [--sessions-dir DIR]
    python session_manager.py status <session_dir>
    python session_manager.py cleanup [--older-than DAYS] [--sessions-dir DIR]
"""

import sys
import json
import shutil
from pathlib import Path
from datetime import datetime, timedelta


def get_sessions_dir(args):
    """Trova la directory sessions. Cerca --sessions-dir flag o usa default."""
    for i, arg in enumerate(args):
        if arg == "--sessions-dir" and i + 1 < len(args):
            return Path(args[i + 1])
    # Default: .pashturalo/sessions/ relativo a cwd
    return Path.cwd() / ".pashturalo" / "sessions"


def cmd_init(args):
    """Crea una nuova session directory con la struttura necessaria."""
    sessions_dir = get_sessions_dir(args)
    sessions_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    session_dir = sessions_dir / f"session_{timestamp}"
    session_dir.mkdir(parents=True)
    (session_dir / "findings").mkdir()

    # Scrivi metadata sessione
    meta = {
        "created": datetime.now().isoformat(),
        "status": "active",
        "agents_requested": [],
        "agents_completed": []
    }
    (session_dir / "meta.json").write_text(json.dumps(meta, indent=2))

    # Output il path per il caller
    print(str(session_dir).replace("\\", "/"))


def cmd_list(args):
    """Lista tutte le sessioni esistenti."""
    sessions_dir = get_sessions_dir(args)
    if not sessions_dir.exists():
        print("Nessuna sessione trovata.")
        return

    sessions = sorted(sessions_dir.iterdir(), reverse=True)
    sessions = [s for s in sessions if s.is_dir() and s.name.startswith("session_")]

    if not sessions:
        print("Nessuna sessione trovata.")
        return

    print(f"{'Sessione':<30} {'Findings':<10} {'Status':<10}")
    print("-" * 50)
    for s in sessions:
        findings_count = len(list((s / "findings").glob("*.json"))) if (s / "findings").exists() else 0
        meta_file = s / "meta.json"
        status = "unknown"
        if meta_file.exists():
            meta = json.loads(meta_file.read_text())
            status = meta.get("status", "unknown")
        print(f"{s.name:<30} {findings_count:<10} {status:<10}")


def cmd_status(args):
    """Mostra lo stato di una sessione specifica."""
    if not args:
        print("Error: specificare il path della sessione", file=sys.stderr)
        sys.exit(1)

    session_dir = Path(args[0])
    if not session_dir.exists():
        print(f"Error: sessione non trovata: {session_dir}", file=sys.stderr)
        sys.exit(1)

    all_agents = [
        "chain-of-doubt", "failure-audit", "anti-expert",
        "edge-case-stress-test", "constraint-flip",
        "role-collision", "silent-assumption-extractor"
    ]

    findings_dir = session_dir / "findings"
    present = []
    missing = []

    for agent in all_agents:
        f = findings_dir / f"{agent}.json"
        if f.exists():
            present.append(agent)
        else:
            missing.append(agent)

    result = {
        "session": str(session_dir),
        "findings_present": present,
        "findings_missing": missing,
        "has_cross_references": (session_dir / "cross-references.json").exists(),
        "has_conflicts": (session_dir / "conflicts.json").exists(),
        "has_round2": (session_dir / "round2").exists(),
        "has_report": (session_dir / "final_report.md").exists()
    }

    print(json.dumps(result, indent=2))


def cmd_cleanup(args):
    """Rimuove sessioni vecchie."""
    sessions_dir = get_sessions_dir(args)
    days = 7  # Default

    for i, arg in enumerate(args):
        if arg == "--older-than" and i + 1 < len(args):
            days = int(args[i + 1])

    if not sessions_dir.exists():
        print("Nessuna sessione da pulire.")
        return

    cutoff = datetime.now() - timedelta(days=days)
    removed = 0

    for s in sessions_dir.iterdir():
        if s.is_dir() and s.name.startswith("session_"):
            try:
                # Estrai timestamp dal nome
                ts_str = s.name.replace("session_", "")
                ts = datetime.strptime(ts_str, "%Y%m%d_%H%M%S")
                if ts < cutoff:
                    shutil.rmtree(s)
                    print(f"  Rimossa: {s.name}")
                    removed += 1
            except (ValueError, OSError) as e:
                print(f"  Skip {s.name}: {e}", file=sys.stderr)

    print(f"\nRimosse {removed} sessioni (piu' vecchie di {days} giorni).")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    command = sys.argv[1]
    args = sys.argv[2:]

    commands = {
        "init": cmd_init,
        "list": cmd_list,
        "status": cmd_status,
        "cleanup": cmd_cleanup,
    }

    if command not in commands:
        print(f"Comando sconosciuto: {command}", file=sys.stderr)
        print(f"Comandi disponibili: {', '.join(commands.keys())}")
        sys.exit(1)

    commands[command](args)


if __name__ == "__main__":
    main()
