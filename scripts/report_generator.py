#!/usr/bin/env python3
"""
Il Pashturalo - Report Generator
Assembla il report finale Markdown dai findings strutturati.

Usage:
    python report_generator.py <session_dir> [--with-round2]
"""

import sys
import json
from pathlib import Path
from datetime import datetime


EMOJI_MAP = {
    "chain-of-doubt": "chains",
    "failure-audit": "skull",
    "anti-expert": "mag",
    "edge-case-stress-test": "boom",
    "constraint-flip": "arrows_counterclockwise",
    "role-collision": "crossed_swords",
    "silent-assumption-extractor": "eye",
}

DISPLAY_EMOJI_MAP = {
    "chain-of-doubt": "Chain of Doubt",
    "failure-audit": "Failure Audit",
    "anti-expert": "Anti Expert",
    "edge-case-stress-test": "Edge Case Stress Test",
    "constraint-flip": "Constraint Flip",
    "role-collision": "Role Collision",
    "silent-assumption-extractor": "Silent Assumption Extractor",
}


def load_json(path):
    """Carica un file JSON se esiste."""
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None
    return None


def generate_agent_section(agent_name, data):
    """Genera la sezione Markdown per un singolo agente."""
    display = data.get("agent_display_name", DISPLAY_EMOJI_MAP.get(agent_name, agent_name))
    summary = data.get("summary", "Nessun sommario disponibile.")
    confidence = data.get("confidence_score", 0)
    findings = data.get("findings", [])

    lines = []
    lines.append(f"### {display}")
    lines.append(f"**Confidence Score**: {confidence:.0%}")
    lines.append(f"**Summary**: {summary}")
    lines.append("")

    if findings:
        lines.append("| ID | Finding | Severity | Category | Recommendation |")
        lines.append("|---|---|---|---|---|")
        for f in sorted(findings, key=lambda x: x.get("severity", 0), reverse=True):
            fid = f.get("id", "?")
            title = f.get("title", "").replace("|", "/")
            sev = f.get("severity", 0)
            cat = f.get("category", "?")
            rec = f.get("recommendation", "").replace("|", "/")
            # Tronca per leggibilita'
            if len(title) > 60:
                title = title[:57] + "..."
            if len(rec) > 60:
                rec = rec[:57] + "..."
            lines.append(f"| {fid} | {title} | {sev}/10 | {cat} | {rec} |")
        lines.append("")

    # Metadata speciali per alcuni agenti
    metadata = data.get("metadata", {})

    if agent_name == "role-collision" and "debate_transcript" in metadata:
        lines.append("**Debate Transcript:**")
        lines.append("")
        lines.append(metadata["debate_transcript"])
        lines.append("")
        if "agreement_points" in metadata:
            lines.append("**Agreement Points:**")
            for p in metadata["agreement_points"]:
                lines.append(f"- {p}")
            lines.append("")
        if "disagreement_points" in metadata:
            lines.append("**Disagreement Points:**")
            for p in metadata["disagreement_points"]:
                lines.append(f"- {p}")
            lines.append("")

    if agent_name == "chain-of-doubt" and "weakest_link" in metadata:
        wl = metadata["weakest_link"]
        lines.append(f"**Weakest Link**: Step {wl.get('step', '?')} - {wl.get('description', '?')} (Confidence: {wl.get('confidence', '?')}%)")
        lines.append("")

    if agent_name == "silent-assumption-extractor" and "fragility_distribution" in metadata:
        dist = metadata["fragility_distribution"]
        lines.append(f"**Fragility Distribution**: SOLID: {dist.get('SOLID', 0)}, PLAUSIBLE: {dist.get('PLAUSIBLE', 0)}, FRAGILE: {dist.get('FRAGILE', 0)}, DANGEROUS: {dist.get('DANGEROUS', 0)}")
        lines.append("")

    return "\n".join(lines)


def generate_cross_ref_section(cross_refs_data):
    """Genera la sezione Tavola Rotonda cross-references."""
    refs = cross_refs_data.get("cross_references", [])
    if not refs:
        return "Nessuna cross-reference trovata.\n"

    lines = []
    lines.append("| Finding A | Finding B | Relationship | Similarity |")
    lines.append("|---|---|---|---|")

    for ref in refs[:20]:  # Limita a 20 per leggibilita'
        fa = ref["finding_a"]
        fb = ref["finding_b"]
        rel = ref["relationship"]
        sim = ref.get("similarity_score", 0)
        a_str = f"{fa['id']} ({fa['agent_display']})"
        b_str = f"{fb['id']} ({fb['agent_display']})"
        lines.append(f"| {a_str} | {b_str} | {rel} | {sim:.1%} |")

    lines.append("")
    stats = cross_refs_data.get("statistics", {})
    if stats:
        lines.append(f"**Findings Totali**: {stats.get('total_findings', 0)}")
        cat_dist = stats.get("category_distribution", {})
        if cat_dist:
            top_cats = sorted(cat_dist.items(), key=lambda x: x[1], reverse=True)[:3]
            lines.append(f"**Categorie Principali**: {', '.join(f'{c[0]} ({c[1]})' for c in top_cats)}")
    lines.append("")

    return "\n".join(lines)


def generate_conflicts_section(conflicts_data):
    """Genera la sezione Tavola Rotonda conflitti."""
    conflicts = conflicts_data.get("conflicts", [])
    if not conflicts:
        return "Nessun conflitto identificato.\n"

    lines = []
    lines.append("| Topic | Agent A | Agent B | Type | Severity Delta |")
    lines.append("|---|---|---|---|---|")

    for c in conflicts:
        topic = c.get("topic", "?")[:50]
        a = c.get("agent_displays", c.get("agents", ["?", "?"]))[0]
        b = c.get("agent_displays", c.get("agents", ["?", "?"]))[1]
        ctype = c.get("conflict_type", "?").replace("_", " ")
        delta = c.get("severity_delta", 0)
        lines.append(f"| {topic} | {a} | {b} | {ctype} | {delta} |")

    lines.append("")
    return "\n".join(lines)


def compute_scores(agents_data):
    """Calcola i punteggi complessivi basandosi sui findings."""
    scores = {
        "robustezza": 7,
        "manutenibilita": 7,
        "sicurezza": 7,
        "performance": 7,
        "valore_business": 7,
    }

    category_to_score = {
        "security": "sicurezza",
        "performance": "performance",
        "maintainability": "manutenibilita",
        "logic": "robustezza",
        "business": "valore_business",
        "assumption": "robustezza",
    }

    for data in agents_data.values():
        for f in data.get("findings", []):
            cat = f.get("category", "")
            sev = f.get("severity", 0)
            score_key = category_to_score.get(cat)
            if score_key and sev >= 5:
                # Riduci il punteggio in base alla severita'
                penalty = (sev - 4) * 0.3
                scores[score_key] = max(1, scores[score_key] - penalty)

    # Arrotonda
    return {k: round(min(10, max(1, v)), 1) for k, v in scores.items()}


def generate_report(session_dir, with_round2=False):
    """Genera il report finale completo."""
    # Carica subject
    subject_file = session_dir / "subject.md"
    subject = subject_file.read_text(encoding="utf-8").strip() if subject_file.exists() else "Soggetto non specificato"

    # Carica findings round 1
    findings_dir = session_dir / "findings"
    agents_data = {}
    if findings_dir.exists():
        for f in sorted(findings_dir.glob("*.json")):
            data = load_json(f)
            if data:
                agents_data[data.get("agent_name", f.stem)] = data

    # Carica cross-references e conflicts
    cross_refs = load_json(session_dir / "cross-references.json") or {}
    conflicts = load_json(session_dir / "conflicts.json") or {}

    # Carica round 2 se richiesto
    round2_data = {}
    round2_cross_refs = {}
    round2_conflicts = {}
    if with_round2 and (session_dir / "round2").exists():
        for f in sorted((session_dir / "round2").glob("*.json")):
            if f.name not in ("cross-references.json", "conflicts.json"):
                data = load_json(f)
                if data:
                    round2_data[data.get("agent_name", f.stem)] = data
        round2_cross_refs = load_json(session_dir / "round2" / "cross-references.json") or {}
        round2_conflicts = load_json(session_dir / "round2" / "conflicts.json") or {}

    # Calcola scores
    scores = compute_scores(agents_data)
    total_score = sum(scores.values())

    # Genera titolo
    title_words = subject[:50].replace(" ", "_").replace("/", "_")
    title_words = "".join(c for c in title_words if c.isalnum() or c == "_")

    # Assembla opzioni attivate
    activated = [DISPLAY_EMOJI_MAP.get(a, a) for a in agents_data.keys()]

    # --- REPORT ---
    lines = []
    lines.append(f"# PASHTURO: {subject[:80]}")
    lines.append("")
    lines.append(f"**Data**: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"**Soggetto**: {subject}")
    lines.append(f"**Opzioni attivate**: {', '.join(activated)}")
    if with_round2 and round2_data:
        lines.append(f"**Round 2**: Attivato ({len(round2_data)} agenti)")
    lines.append("")
    lines.append("---")
    lines.append("")

    # Executive Summary
    lines.append("## Executive Summary")
    lines.append("")
    summaries = [data.get("summary", "") for data in agents_data.values() if data.get("summary")]
    if summaries:
        # Prendi le prime 3 piu' rilevanti
        for s in summaries[:3]:
            lines.append(f"- {s}")
    else:
        lines.append("Nessun sommario disponibile.")
    lines.append("")

    # Analisi Dettagliata
    lines.append("## Analisi Dettagliata")
    lines.append("")
    for agent_name, data in agents_data.items():
        lines.append(generate_agent_section(agent_name, data))

    # Tavola Rotonda
    lines.append("## Tavola Rotonda: Cross-References")
    lines.append("")
    lines.append(generate_cross_ref_section(cross_refs))

    lines.append("## Tavola Rotonda: Conflitti")
    lines.append("")
    lines.append(generate_conflicts_section(conflicts))

    # Round 2 se presente
    if with_round2 and round2_data:
        lines.append("## Round 2: Analisi Reattiva")
        lines.append("")
        lines.append("Dopo aver visto i findings degli altri agenti, ecco le reazioni:")
        lines.append("")
        for agent_name, data in round2_data.items():
            lines.append(generate_agent_section(agent_name, data))

        lines.append("### Round 2: Cross-References")
        lines.append("")
        lines.append(generate_cross_ref_section(round2_cross_refs))

        lines.append("### Round 2: Conflitti")
        lines.append("")
        lines.append(generate_conflicts_section(round2_conflicts))

    # Problematiche aggregate
    lines.append("## Problematiche Identificate")
    lines.append("")
    lines.append("| # | Problematica | Severity | Sub-Agent | Category | Impact |")
    lines.append("|---|---|---|---|---|---|")
    all_findings = []
    for agent_name, data in agents_data.items():
        display = data.get("agent_display_name", agent_name)
        for f in data.get("findings", []):
            all_findings.append((f, display))
    all_findings.sort(key=lambda x: x[0].get("severity", 0), reverse=True)
    for idx, (f, display) in enumerate(all_findings[:25], 1):  # Top 25
        title = f.get("title", "?")[:45].replace("|", "/")
        sev = f.get("severity", 0)
        cat = f.get("category", "?")
        rec = f.get("recommendation", "")[:40].replace("|", "/")
        lines.append(f"| {idx} | {title} | {sev}/10 | {display} | {cat} | {rec} |")
    lines.append("")

    # Soluzioni
    lines.append("## Soluzioni Proposte")
    lines.append("")
    lines.append("| # | Problematica | Soluzione | Effort | Priority |")
    lines.append("|---|---|---|---|---|")
    for idx, (f, display) in enumerate(all_findings[:15], 1):  # Top 15
        if f.get("recommendation"):
            title = f.get("title", "?")[:35].replace("|", "/")
            rec = f.get("recommendation", "")[:50].replace("|", "/")
            sev = f.get("severity", 0)
            effort = "High" if sev >= 8 else "Medium" if sev >= 5 else "Low"
            priority = "P0" if sev >= 8 else "P1" if sev >= 6 else "P2"
            lines.append(f"| {idx} | {title} | {rec} | {effort} | {priority} |")
    lines.append("")

    # Raccomandazioni
    lines.append("## Raccomandazioni Finali")
    lines.append("")
    top_critical = [f for f, _ in all_findings if f.get("severity", 0) >= 7][:5]
    for idx, f in enumerate(top_critical, 1):
        lines.append(f"{idx}. **[{f.get('category', '?').upper()}]** {f.get('recommendation', f.get('title', '?'))}")
    if not top_critical:
        lines.append("Nessuna raccomandazione critica.")
    lines.append("")

    # Score
    lines.append("## Punteggio Complessivo")
    lines.append("")
    lines.append(f"- **Robustezza**: {scores['robustezza']}/10")
    lines.append(f"- **Manutenibilita**: {scores['manutenibilita']}/10")
    lines.append(f"- **Sicurezza**: {scores['sicurezza']}/10")
    lines.append(f"- **Performance**: {scores['performance']}/10")
    lines.append(f"- **Valore Business**: {scores['valore_business']}/10")
    lines.append(f"- **SCORE TOTALE**: {total_score:.1f}/50")
    lines.append("")
    lines.append("---")
    lines.append("*Report generato da Il Pashturalo - La Tavola Rotonda*")

    report_text = "\n".join(lines)

    # Scrivi il report
    output_path = session_dir / "final_report.md"
    output_path.write_text(report_text, encoding="utf-8")
    print(str(output_path).replace("\\", "/"))

    return report_text


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    session_dir = Path(sys.argv[1])
    with_round2 = "--with-round2" in sys.argv

    if not session_dir.exists():
        print(f"Session directory non trovata: {session_dir}", file=sys.stderr)
        sys.exit(1)

    generate_report(session_dir, with_round2)


if __name__ == "__main__":
    main()
