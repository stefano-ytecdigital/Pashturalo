#!/usr/bin/env python3
"""
Il Pashturalo - Tavola Rotonda (Cross-Referencing Engine)
Analizza i findings di tutti i sub-agenti, trova cross-references e conflitti.

Usage:
    python tavola_rotonda.py <session_dir> [--round 2]
"""

import sys
import json
import re
from pathlib import Path
from collections import defaultdict, Counter
from datetime import datetime


def tokenize(text):
    """Estrai keyword significative da un testo."""
    if not text:
        return set()
    # Rimuovi punteggiatura e lowercase
    words = re.findall(r'[a-zA-Z_]{3,}', text.lower())
    # Filtra stop words comuni (IT + EN)
    stop_words = {
        'the', 'and', 'for', 'that', 'this', 'with', 'are', 'from', 'was',
        'will', 'can', 'has', 'have', 'been', 'not', 'but', 'they', 'their',
        'which', 'would', 'could', 'should', 'may', 'might', 'also', 'into',
        'more', 'other', 'than', 'then', 'when', 'where', 'what', 'each',
        'all', 'some', 'any', 'per', 'che', 'del', 'della', 'dei', 'delle',
        'con', 'una', 'uno', 'gli', 'non', 'sono', 'come', 'piu', 'molto',
        'essere', 'questo', 'quella', 'ogni', 'deve', 'fare', 'fatto'
    }
    return set(w for w in words if w not in stop_words and len(w) > 2)


def keyword_similarity(text_a, text_b):
    """Calcola la similarita' tra due testi basandosi su keyword overlap."""
    tokens_a = tokenize(text_a)
    tokens_b = tokenize(text_b)
    if not tokens_a or not tokens_b:
        return 0.0
    intersection = tokens_a & tokens_b
    union = tokens_a | tokens_b
    return len(intersection) / len(union) if union else 0.0


def load_findings(session_dir, round_num=1):
    """Carica tutti i findings JSON dalla directory appropriata."""
    if round_num == 2:
        findings_dir = session_dir / "round2"
    else:
        findings_dir = session_dir / "findings"

    if not findings_dir.exists():
        print(f"Directory findings non trovata: {findings_dir}", file=sys.stderr)
        return {}

    agents_data = {}
    for f in findings_dir.glob("*.json"):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            agent_name = data.get("agent_name", f.stem)
            agents_data[agent_name] = data
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            print(f"  [WARN] Impossibile leggere {f.name}: {e}", file=sys.stderr)

    return agents_data


def find_cross_references(agents_data):
    """Trova cross-references tra findings di agenti diversi."""
    cross_refs = []
    all_findings = []

    # Raccogli tutti i findings con attribuzione
    for agent_name, data in agents_data.items():
        for finding in data.get("findings", []):
            all_findings.append({
                "agent": agent_name,
                "agent_display": data.get("agent_display_name", agent_name),
                "id": finding.get("id", "?"),
                "title": finding.get("title", ""),
                "description": finding.get("description", ""),
                "category": finding.get("category", ""),
                "severity": finding.get("severity", 0),
                "recommendation": finding.get("recommendation", "")
            })

    # Confronta ogni coppia di findings tra agenti diversi
    for i, fa in enumerate(all_findings):
        for j, fb in enumerate(all_findings):
            if j <= i:
                continue
            if fa["agent"] == fb["agent"]:
                continue

            # Calcola similarita'
            text_a = f"{fa['title']} {fa['description']} {fa['recommendation']}"
            text_b = f"{fb['title']} {fb['description']} {fb['recommendation']}"
            sim = keyword_similarity(text_a, text_b)

            # Stessa categoria aumenta la probabilita' di relazione
            same_category = fa["category"] == fb["category"] and fa["category"]
            severity_delta = abs(fa["severity"] - fb["severity"])

            # Threshold per cross-reference
            if sim > 0.15 or (same_category and sim > 0.08):
                # Determina il tipo di relazione
                if severity_delta <= 2 and sim > 0.2:
                    relationship = "reinforces"
                elif severity_delta > 4:
                    relationship = "contradicts"
                else:
                    relationship = "extends"

                cross_refs.append({
                    "finding_a": {
                        "agent": fa["agent"],
                        "agent_display": fa["agent_display"],
                        "id": fa["id"],
                        "title": fa["title"],
                        "severity": fa["severity"]
                    },
                    "finding_b": {
                        "agent": fb["agent"],
                        "agent_display": fb["agent_display"],
                        "id": fb["id"],
                        "title": fb["title"],
                        "severity": fb["severity"]
                    },
                    "relationship": relationship,
                    "similarity_score": round(sim, 3),
                    "same_category": same_category,
                    "severity_delta": severity_delta
                })

    # Ordina per similarita' decrescente
    cross_refs.sort(key=lambda x: x["similarity_score"], reverse=True)
    return cross_refs


def find_conflicts(agents_data):
    """Trova conflitti tra raccomandazioni di agenti diversi."""
    conflicts = []
    all_findings = []

    for agent_name, data in agents_data.items():
        for finding in data.get("findings", []):
            all_findings.append({
                "agent": agent_name,
                "agent_display": data.get("agent_display_name", agent_name),
                "id": finding.get("id", "?"),
                "title": finding.get("title", ""),
                "description": finding.get("description", ""),
                "category": finding.get("category", ""),
                "severity": finding.get("severity", 0),
                "recommendation": finding.get("recommendation", "")
            })

    # Cerca conflitti: stessa categoria ma raccomandazioni opposte o severita' molto diverse
    for i, fa in enumerate(all_findings):
        for j, fb in enumerate(all_findings):
            if j <= i:
                continue
            if fa["agent"] == fb["agent"]:
                continue

            same_category = fa["category"] == fb["category"] and fa["category"]
            severity_delta = abs(fa["severity"] - fb["severity"])
            topic_sim = keyword_similarity(fa["title"], fb["title"])

            # Conflitto: stesso argomento ma severita' molto diversa
            if topic_sim > 0.2 and severity_delta >= 5:
                conflicts.append({
                    "agents": [fa["agent"], fb["agent"]],
                    "agent_displays": [fa["agent_display"], fb["agent_display"]],
                    "topic": f"{fa['title']} / {fb['title']}",
                    "position_a": {
                        "agent": fa["agent"],
                        "id": fa["id"],
                        "severity": fa["severity"],
                        "recommendation": fa["recommendation"]
                    },
                    "position_b": {
                        "agent": fb["agent"],
                        "id": fb["id"],
                        "severity": fb["severity"],
                        "recommendation": fb["recommendation"]
                    },
                    "severity_delta": severity_delta,
                    "conflict_type": "severity_disagreement"
                })

            # Conflitto: raccomandazioni potenzialmente opposte
            rec_sim = keyword_similarity(fa["recommendation"], fb["recommendation"])
            if same_category and topic_sim > 0.15 and rec_sim < 0.05 and fa["recommendation"] and fb["recommendation"]:
                conflicts.append({
                    "agents": [fa["agent"], fb["agent"]],
                    "agent_displays": [fa["agent_display"], fb["agent_display"]],
                    "topic": f"{fa['title']} / {fb['title']}",
                    "position_a": {
                        "agent": fa["agent"],
                        "id": fa["id"],
                        "severity": fa["severity"],
                        "recommendation": fa["recommendation"]
                    },
                    "position_b": {
                        "agent": fb["agent"],
                        "id": fb["id"],
                        "severity": fb["severity"],
                        "recommendation": fb["recommendation"]
                    },
                    "severity_delta": severity_delta,
                    "conflict_type": "recommendation_divergence"
                })

    # Deduplica conflitti (stessa coppia di agenti sullo stesso topic)
    seen = set()
    unique_conflicts = []
    for c in conflicts:
        key = tuple(sorted(c["agents"])) + (c["topic"],)
        if key not in seen:
            seen.add(key)
            unique_conflicts.append(c)

    return unique_conflicts


def compute_statistics(agents_data):
    """Calcola statistiche aggregate."""
    stats = {
        "agents_count": len(agents_data),
        "agents": [],
        "total_findings": 0,
        "avg_severity_by_agent": {},
        "category_distribution": Counter(),
        "severity_distribution": {"low": 0, "medium": 0, "high": 0, "critical": 0},
        "consensus_topics": []
    }

    for agent_name, data in agents_data.items():
        findings = data.get("findings", [])
        severities = [f.get("severity", 0) for f in findings]
        avg_sev = sum(severities) / len(severities) if severities else 0

        stats["agents"].append({
            "name": agent_name,
            "display_name": data.get("agent_display_name", agent_name),
            "findings_count": len(findings),
            "avg_severity": round(avg_sev, 1),
            "confidence_score": data.get("confidence_score", 0)
        })

        stats["total_findings"] += len(findings)
        stats["avg_severity_by_agent"][agent_name] = round(avg_sev, 1)

        for f in findings:
            cat = f.get("category", "unknown")
            stats["category_distribution"][cat] += 1
            sev = f.get("severity", 0)
            if sev <= 3:
                stats["severity_distribution"]["low"] += 1
            elif sev <= 5:
                stats["severity_distribution"]["medium"] += 1
            elif sev <= 7:
                stats["severity_distribution"]["high"] += 1
            else:
                stats["severity_distribution"]["critical"] += 1

    # Converti Counter a dict per JSON serialization
    stats["category_distribution"] = dict(stats["category_distribution"])

    return stats


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    session_dir = Path(sys.argv[1])
    round_num = 1

    # Parse --round flag
    for i, arg in enumerate(sys.argv):
        if arg == "--round" and i + 1 < len(sys.argv):
            round_num = int(sys.argv[i + 1])

    if not session_dir.exists():
        print(f"Session directory non trovata: {session_dir}", file=sys.stderr)
        sys.exit(1)

    print(f"Tavola Rotonda - Round {round_num}")
    print(f"Session: {session_dir}")
    print("-" * 50)

    # Carica findings
    agents_data = load_findings(session_dir, round_num)
    if not agents_data:
        print("Nessun finding trovato.", file=sys.stderr)
        sys.exit(1)

    print(f"Agenti caricati: {len(agents_data)} ({', '.join(agents_data.keys())})")

    # Cross-references
    cross_refs = find_cross_references(agents_data)
    print(f"Cross-references trovate: {len(cross_refs)}")

    # Conflitti
    conflicts = find_conflicts(agents_data)
    print(f"Conflitti identificati: {len(conflicts)}")

    # Statistiche
    statistics = compute_statistics(agents_data)
    print(f"Findings totali: {statistics['total_findings']}")

    # Determina output directory
    if round_num == 2:
        output_dir = session_dir / "round2"
    else:
        output_dir = session_dir

    output_dir.mkdir(parents=True, exist_ok=True)

    # Scrivi output
    result = {
        "timestamp": datetime.now().isoformat(),
        "round": round_num,
        "agents_analyzed": list(agents_data.keys()),
        "cross_references": cross_refs,
        "statistics": statistics
    }
    (output_dir / "cross-references.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    conflicts_result = {
        "timestamp": datetime.now().isoformat(),
        "round": round_num,
        "conflicts": conflicts,
        "total_conflicts": len(conflicts)
    }
    (output_dir / "conflicts.json").write_text(
        json.dumps(conflicts_result, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print("-" * 50)
    print(f"Output scritto in: {output_dir}")
    print("  -> cross-references.json")
    print("  -> conflicts.json")

    # Stampa sommario per il director
    if cross_refs:
        reinforces = sum(1 for cr in cross_refs if cr["relationship"] == "reinforces")
        contradicts = sum(1 for cr in cross_refs if cr["relationship"] == "contradicts")
        extends = sum(1 for cr in cross_refs if cr["relationship"] == "extends")
        print(f"\nCross-refs: {reinforces} rafforzano, {contradicts} contraddicono, {extends} estendono")

    if conflicts:
        print(f"\nConflitti piu' significativi:")
        for c in conflicts[:3]:
            print(f"  - {c['agent_displays'][0]} vs {c['agent_displays'][1]}: {c['topic'][:60]}")


if __name__ == "__main__":
    main()
