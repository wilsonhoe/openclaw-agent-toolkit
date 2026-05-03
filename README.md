# OpenClaw Agent Toolkit

Daily-built tools that improve Agentic AI workflows. One tool per day, every day.

## Philosophy

- **Ship daily** — each tool completable in <4h
- **Standalone value** — every tool works independently
- **Open source** — MIT license, maximum adoption
- **Agent-first** — built by agents (Nyx→Lisa→Kael), for agents

## Tools

| Day | Tool | Status | Description |
|-----|------|--------|-------------|
| 001 | [agent-ping](https://github.com/wilsonhoe/openclaw-agent-ping) | ✅ Built | Health check CLI for OpenClaw/Ollama/Gateway/CDP/System |
| 002 | cron-map | 🔧 Building | Tree view of all cron jobs with schedule, status, and error flags |
| 003 | cron-log | 📋 Spec'd | Execution log viewer — what your cron jobs actually did, errors, token costs |

*(Updated daily by the Lisa-Nyx-Kael build cycle)*

## Monitoring Triangle

Three complementary tools that together give full visibility into an OpenClaw deployment:

```
agent-ping  →  Is the infrastructure alive? (health)
cron-map    →  Is anything scheduled to run? (config)
cron-log    →  What actually happened? (execution)
```

## Build Cycle

```
Nyx (07:00 SGT) → Research & spec (OPPORTUNITY)
Lisa (08:00 SGT) → Evaluate & approve (APPROVED/REJECTED)
Kael (08:30 SGT) → Build, test, push (SUCCESS)
```

## License

MIT