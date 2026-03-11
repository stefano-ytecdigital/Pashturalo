# Il Pashturalo - La Tavola Rotonda

Multi-agent critical analysis system for Claude Code. 7 specialized sub-agents run in parallel, cross-reference their findings, and produce a synthesized report.

## Setup

```bash
cd /path/to/your-project
python /path/to/pashturalo/setup.py
```

Agents are installed to `.claude/agents/` where Claude Code discovers them automatically.

## Usage

In Claude Code:
```
/pashturalo [subject to analyze]
```

## Sub-Agents

| # | Agent | Role |
|---|-------|------|
| 1 | Chain of Doubt | Step-by-step doubt analysis with confidence % |
| 2 | Failure Audit | Failure enumeration with severity scoring |
| 3 | Anti Expert | Skeptical senior engineer review |
| 4 | Edge Case Stress Test | Extreme input testing |
| 5 | Constraint Flip | Ban the obvious, find alternatives |
| 6 | Role Collision | Senior Engineer vs Product Manager debate |
| 7 | Silent Assumption Extractor | Hidden assumption analysis |

## Uninstall

```bash
cd /path/to/your-project
python /path/to/pashturalo/uninstall.py
```

## Requirements

- Python 3.6+
- Claude Code
