# agent-ping

Health check CLI for Agentic AI infrastructure. Zero dependencies — runs on Python 3.8+.

## Quick Start

```bash
# Check everything (default)
python agent-ping.py

# JSON output for scripting
python agent-ping.py --json

# Check specific services
python agent-ping.py --openclaw
python agent-ping.py --ollama
python agent-ping.py --cdp
python agent-ping.py --system

# Quiet mode — only show issues
python agent-ping.py --quiet

# Custom ports
python agent-ping.py --gateway-port 8080 --ollama-port 11435 --cdp-port 9222
```

## Checks

| Check | What it tests | Default endpoint |
|-------|--------------|-----------------|
| `--openclaw` | Gateway health + version | `http://127.0.0.1:18789/health` |
| `--ollama` | Model server + loaded models | `http://127.0.0.1:11434/api/tags` |
| `--cdp` | Chrome DevTools Protocol | `http://127.0.0.1:18800/json/version` |
| `--system` | Load, memory, swap, uptime | `/proc` filesystem |

## Output

JSON status report with exit code:
- **Exit 0** — All checks healthy
- **Exit 1** — One or more checks failed or degraded

### Example Output

```
============================================================
  agent-ping — Agentic AI Infrastructure Health Check
============================================================

  ✅ OPENCLAW
     response_ms: 34
     http_code: 200
     gateway_status: live
     version: 2026.4.23

  ✅ OLLAMA
     models_loaded: 10
     model_names: glm-5.1:cloud, claude-3-5-sonnet:latest, ...

  ✅ CDP
     browser: Chrome/145.0.7632.6
     pages_open: 2

  ✅ SYSTEM
     memory_used_gb: 9.8 / 15.5 (63.5%)
     load_per_cpu_1min: 0.12
     uptime_hours: 69.4

------------------------------------------------------------
  Summary: 4 ok · 0 degraded · 0 fail
  Overall: HEALTHY ✅
============================================================
```

## Testing

```bash
python -m pytest test_agent_ping.py -v
```

## License

MIT