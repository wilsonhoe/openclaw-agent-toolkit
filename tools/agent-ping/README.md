# agent-ping

Health check CLI for Agentic AI infrastructure.

## Usage

```bash
python agent-ping.py [--openclaw] [--ollama] [--gateway] [--all]
```

## Checks

- OpenClaw Gateway: HTTP status on configured port
- Ollama: Model availability and response time
- Browser CDP: Chrome debug protocol connectivity
- System resources: Load, memory, swap

## Output

JSON status report with exit code 0 (healthy) or 1 (issues found).
