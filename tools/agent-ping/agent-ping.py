#!/usr/bin/env python3
"""
agent-ping — Health check CLI for Agentic AI infrastructure.

Checks OpenClaw Gateway, Ollama, Browser CDP, and system resources.
Outputs JSON status report. Exit 0 = healthy, 1 = issues found.

Usage:
    python agent-ping.py [--openclaw] [--ollama] [--cdp] [--system] [--all]
"""

import argparse
import json
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError


def ts():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def http_get(url, timeout=5):
    """GET a URL, return (status_code, body_text, elapsed_ms) or raise."""
    t0 = time.monotonic()
    req = Request(url, headers={"User-Agent": "agent-ping/1.0"})
    try:
        resp = urlopen(req, timeout=timeout)
        body = resp.read().decode("utf-8", errors="replace")
        elapsed = int((time.monotonic() - t0) * 1000)
        return resp.status, body, elapsed
    except HTTPError as e:
        body = e.read().decode("utf-8", errors="replace") if hasattr(e, "read") else ""
        elapsed = int((time.monotonic() - t0) * 1000)
        return e.code, body, elapsed
    except (URLError, socket.timeout, OSError) as e:
        elapsed = int((time.monotonic() - t0) * 1000)
        raise RuntimeError(f"Connection failed: {e}") from e


# ── Checks ──────────────────────────────────────────────────────────────────

def check_openclaw(gateway_host="127.0.0.1", gateway_port=18789):
    """Check OpenClaw Gateway health."""
    result = {"name": "openclaw", "checked_at": ts()}
    url = f"http://{gateway_host}:{gateway_port}/health"
    try:
        code, body, ms = http_get(url)
        data = json.loads(body) if body else {}
        result["status"] = "ok" if code == 200 else "degraded"
        result["response_ms"] = ms
        result["http_code"] = code
        result["gateway_status"] = data.get("status", "unknown")
        # Try version endpoint
        try:
            _, vbody, _ = http_get(f"http://{gateway_host}:{gateway_port}/version", timeout=3)
            vdata = json.loads(vbody) if vbody else {}
            result["version"] = vdata.get("version", vdata.get("tag", "unknown"))
        except Exception:
            result["version"] = "unknown"
    except Exception as e:
        result["status"] = "fail"
        result["error"] = str(e)
    return result


def check_ollama(ollama_host="127.0.0.1", ollama_port=11434):
    """Check Ollama model server health."""
    result = {"name": "ollama", "checked_at": ts()}
    url = f"http://{ollama_host}:{ollama_port}/api/tags"
    try:
        code, body, ms = http_get(url, timeout=10)
        data = json.loads(body) if body else {}
        models = data.get("models", [])
        model_names = [m.get("name", "?") for m in models]
        result["status"] = "ok" if code == 200 and models else "degraded"
        result["response_ms"] = ms
        result["http_code"] = code
        result["models_loaded"] = len(models)
        result["model_names"] = model_names[:10]  # First 10 to avoid huge output
        if len(model_names) > 10:
            result["model_names_truncated"] = True
        # Quick inference test
        try:
            t0 = time.monotonic()
            _, _, infer_ms = http_get(
                f"http://{ollama_host}:{ollama_port}/api/generate",
                timeout=15,
            )
            result["inference_latency_ms"] = infer_ms
        except Exception:
            result["inference_latency_ms"] = None
    except Exception as e:
        result["status"] = "fail"
        result["error"] = str(e)
    return result


def check_cdp(cdp_host="127.0.0.1", cdp_port=18800):
    """Check Chrome DevTools Protocol (CDP) connectivity."""
    result = {"name": "cdp", "checked_at": ts()}
    url = f"http://{cdp_host}:{cdp_port}/json/version"
    try:
        code, body, ms = http_get(url, timeout=5)
        data = json.loads(body) if body else {}
        result["status"] = "ok" if code == 200 else "degraded"
        result["response_ms"] = ms
        result["http_code"] = code
        result["browser"] = data.get("Browser", "unknown")
        result["protocol_version"] = data.get("Protocol-Version", "unknown")
        result["web_socket_url"] = data.get("webSocketDebuggerUrl", "unknown")
        # Check if we can list pages
        try:
            _, pbody, _ = http_get(f"http://{cdp_host}:{cdp_port}/json/list", timeout=3)
            pdata = json.loads(pbody) if pbody else []
            result["pages_open"] = len(pdata) if isinstance(pdata, list) else "unknown"
        except Exception:
            result["pages_open"] = "unknown"
    except Exception as e:
        result["status"] = "fail"
        result["error"] = str(e)
    return result


def check_system():
    """Check system resources (load, memory, swap)."""
    result = {"name": "system", "checked_at": ts()}
    try:
        # Load average
        load1, load5, load15 = (float(x) for x in open("/proc/loadavg").read().split()[:3])
        result["load_1min"] = load1
        result["load_5min"] = load5
        result["load_15min"] = load15

        # Memory
        mem_info = {}
        for line in open("/proc/meminfo"):
            key, val = line.split(":", 1)
            mem_info[key.strip()] = int(val.strip().split()[0])  # in kB
        total_kb = mem_info.get("MemTotal", 0)
        avail_kb = mem_info.get("MemAvailable", 0)
        used_kb = total_kb - avail_kb
        result["memory_total_gb"] = round(total_kb / 1024 / 1024, 1)
        result["memory_used_gb"] = round(used_kb / 1024 / 1024, 1)
        result["memory_available_gb"] = round(avail_kb / 1024 / 1024, 1)
        result["memory_pct_used"] = round(used_kb / total_kb * 100, 1) if total_kb else 0

        # Swap
        swap_total = mem_info.get("SwapTotal", 0)
        swap_free = mem_info.get("SwapFree", 0)
        swap_used = swap_total - swap_free
        result["swap_total_gb"] = round(swap_total / 1024 / 1024, 1)
        result["swap_used_gb"] = round(swap_used / 1024 / 1024, 1)

        # Uptime
        uptime_s = float(open("/proc/uptime").read().split()[0])
        result["uptime_hours"] = round(uptime_s / 3600, 1)

        # CPU count for load context
        cpu_count = open("/proc/cpuinfo").read().count("processor\t:")
        result["cpu_count"] = cpu_count
        result["load_per_cpu_1min"] = round(load1 / cpu_count, 2) if cpu_count else None

        # Determine status
        issues = []
        if result["memory_pct_used"] > 90:
            issues.append(f"Memory {result['memory_pct_used']}% used")
        if load1 / max(cpu_count, 1) > 2.0:
            issues.append(f"Load {load1:.1f} across {cpu_count} CPUs")
        if swap_used / max(swap_total, 1) > 0.8 and swap_total > 0:
            issues.append(f"Swap {round(swap_used/1024/1024, 1)}GB used of {round(swap_total/1024/1024, 1)}GB")

        result["status"] = "fail" if issues else "ok"
        if issues:
            result["warnings"] = issues

    except Exception as e:
        result["status"] = "fail"
        result["error"] = str(e)
    return result


# ── Main ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="agent-ping: Health check CLI for Agentic AI infrastructure"
    )
    parser.add_argument("--openclaw", action="store_true", help="Check OpenClaw Gateway")
    parser.add_argument("--ollama", action="store_true", help="Check Ollama model server")
    parser.add_argument("--cdp", action="store_true", help="Check Browser CDP")
    parser.add_argument("--system", action="store_true", help="Check system resources")
    parser.add_argument("--all", "-a", action="store_true", help="Run all checks (default)")
    parser.add_argument("--json", action="store_true", help="Output raw JSON (no formatting)")
    parser.add_argument("--quiet", "-q", action="store_true", help="Only show failures")
    parser.add_argument("--gateway-host", default="127.0.0.1", help="OpenClaw Gateway host")
    parser.add_argument("--gateway-port", type=int, default=18789, help="OpenClaw Gateway port")
    parser.add_argument("--ollama-host", default="127.0.0.1", help="Ollama host")
    parser.add_argument("--ollama-port", type=int, default=11434, help="Ollama port")
    parser.add_argument("--cdp-host", default="127.0.0.1", help="CDP host")
    parser.add_argument("--cdp-port", type=int, default=18800, help="CDP port")
    args = parser.parse_args()

    # If no specific check selected, run all
    run_all = args.all or not any([args.openclaw, args.ollama, args.cdp, args.system])

    checks = []
    if run_all or args.openclaw:
        checks.append(check_openclaw(args.gateway_host, args.gateway_port))
    if run_all or args.ollama:
        checks.append(check_ollama(args.ollama_host, args.ollama_port))
    if run_all or args.cdp:
        checks.append(check_cdp(args.cdp_host, args.cdp_port))
    if run_all or args.system:
        checks.append(check_system())

    report = {
        "agent-ping": "1.0.0",
        "timestamp": ts(),
        "checks": checks,
        "summary": {
            "total": len(checks),
            "ok": sum(1 for c in checks if c.get("status") == "ok"),
            "degraded": sum(1 for c in checks if c.get("status") == "degraded"),
            "fail": sum(1 for c in checks if c.get("status") == "fail"),
        },
    }

    # Overall health
    all_ok = all(c.get("status") == "ok" for c in checks)
    has_issues = any(c.get("status") in ("fail", "degraded") for c in checks)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        # Human-readable output
        print("=" * 60)
        print("  agent-ping — Agentic AI Infrastructure Health Check")
        print("=" * 60)
        print()
        for c in checks:
            name = c["name"].upper()
            status = c.get("status", "unknown")
            icon = {"ok": "✅", "degraded": "⚠️", "fail": "❌"}.get(status, "❓")
            if args.quiet and status == "ok":
                continue
            print(f"  {icon} {name}")
            for k, v in c.items():
                if k in ("name", "status"):
                    continue
                if isinstance(v, list):
                    v = ", ".join(str(i) for i in v[:5])
                    if len(c[k]) > 5:
                        v += f" (+{len(c[k])-5} more)"
                print(f"     {k}: {v}")
            print()

        print("-" * 60)
        s = report["summary"]
        print(f"  Summary: {s['ok']} ok · {s['degraded']} degraded · {s['fail']} fail")
        print(f"  Overall: {'HEALTHY ✅' if all_ok else 'ISSUES FOUND ⚠️' if not has_issues or s['fail'] == 0 else 'UNHEALTHY ❌'}")
        print("=" * 60)

    sys.exit(0 if not has_issues else 1)


if __name__ == "__main__":
    main()