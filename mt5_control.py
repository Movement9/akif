#!/usr/bin/env python3
"""
MT5 Control — call mt5_agent.py on your Windows desktop via SSH.

Usage:
  python3 mt5_control.py status
  python3 mt5_control.py positions
  python3 mt5_control.py start
  python3 mt5_control.py stop

Configuration: edit the CONFIG block below or pass --host / --user / --key flags.
"""

import argparse
import json
import sys

from run_remote import run_remote

# ── Edit these defaults to match your desktop ──────────────────────────────
CONFIG = {
    "host": "YOUR_DESKTOP_IP_OR_HOSTNAME",
    "user": "YOUR_WINDOWS_USERNAME",
    "port": 22,
    "key_file": None,  # e.g. "/home/youruser/.ssh/id_ed25519"
    "agent_path": r"C:\Users\YOUR_USERNAME\akif\mt5_agent.py",
    "mt5_path": r"C:\Program Files\MetaTrader 5\terminal64.exe",
}
# ───────────────────────────────────────────────────────────────────────────


def run_agent(command, cfg):
    remote_cmd = f'python "{cfg["agent_path"]}" {command}'
    if command == "start":
        remote_cmd += f' --mt5-path "{cfg["mt5_path"]}"'

    result = run_remote(
        host=cfg["host"],
        command=remote_cmd,
        user=cfg["user"],
        port=cfg["port"],
        key_file=cfg["key_file"],
        timeout=15,
    )

    if result.returncode != 0:
        print(f"Error (exit {result.returncode}):", file=sys.stderr)
        if result.stderr:
            print(result.stderr.strip(), file=sys.stderr)
        sys.exit(result.returncode)

    try:
        data = json.loads(result.stdout)
        return data
    except json.JSONDecodeError:
        print(result.stdout)
        return None


def print_status(data):
    if "error" in data:
        print(f"[ERROR] {data['error']}")
        return
    print(f"  Account : {data['login']} @ {data['server']}")
    print(f"  Balance : {data['balance']:.2f} {data['currency']}")
    print(f"  Equity  : {data['equity']:.2f} {data['currency']}")
    print(f"  Free Mg : {data['margin_free']:.2f} {data['currency']}")
    print(f"  Leverage: {data['leverage']}")
    print(f"  Trading : {'YES' if data['trade_allowed'] else 'NO'}")
    print(f"  EA      : {'ENABLED' if data['expert_enabled'] else 'DISABLED'}")


def print_positions(data):
    if "error" in data:
        print(f"[ERROR] {data['error']}")
        return
    positions = data.get("positions", [])
    if not positions:
        print("  No open positions.")
        return
    print(f"  {'Ticket':<12} {'Symbol':<10} {'Type':<5} {'Vol':>6} {'Open':>10} {'Current':>10} {'Profit':>9}  Comment")
    print("  " + "-" * 72)
    for p in positions:
        print(
            f"  {p['ticket']:<12} {p['symbol']:<10} {p['type']:<5} "
            f"{p['volume']:>6.2f} {p['open_price']:>10.5f} {p['current_price']:>10.5f} "
            f"{p['profit']:>+9.2f}  {p['comment']}"
        )


def main():
    parser = argparse.ArgumentParser(description="Control MT5 on your Windows desktop via SSH")
    parser.add_argument("command", choices=["status", "positions", "start", "stop"])
    parser.add_argument("--host", help="Desktop hostname or IP")
    parser.add_argument("--user", help="Windows SSH username")
    parser.add_argument("--port", type=int, default=22)
    parser.add_argument("--key", help="Path to SSH private key")
    parser.add_argument("--agent-path", help="Path to mt5_agent.py on the Windows machine")
    parser.add_argument("--mt5-path", help="Path to terminal64.exe")
    args = parser.parse_args()

    cfg = dict(CONFIG)
    if args.host:
        cfg["host"] = args.host
    if args.user:
        cfg["user"] = args.user
    if args.port:
        cfg["port"] = args.port
    if args.key:
        cfg["key_file"] = args.key
    if args.agent_path:
        cfg["agent_path"] = args.agent_path
    if args.mt5_path:
        cfg["mt5_path"] = args.mt5_path

    print(f"[MT5] {args.command.upper()} → {cfg['user']}@{cfg['host']}")

    data = run_agent(args.command, cfg)
    if data is None:
        return

    if args.command == "status":
        print_status(data)
    elif args.command == "positions":
        print_positions(data)
    elif args.command in ("start", "stop"):
        if "error" in data:
            print(f"[ERROR] {data['error']}")
        else:
            print(f"  {data.get('status', 'ok').upper()}")


if __name__ == "__main__":
    main()
