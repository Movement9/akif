#!/usr/bin/env python3
"""
MT5 Agent — runs on the Windows desktop where MetaTrader 5 is installed.
Call via SSH:  python mt5_agent.py <command>

Commands:
  status      - Show connection info and account summary
  positions   - List open positions
  start       - Launch MT5 terminal
  stop        - Shut down MT5 terminal
"""

import argparse
import json
import subprocess
import sys


def _mt5():
    try:
        import MetaTrader5 as mt5
        return mt5
    except ImportError:
        print(json.dumps({"error": "MetaTrader5 package not installed. Run: pip install MetaTrader5"}))
        sys.exit(1)


def _connect(mt5):
    if not mt5.initialize():
        print(json.dumps({"error": f"MT5 initialize failed: {mt5.last_error()}"}))
        sys.exit(1)


def cmd_status(mt5_path=None):
    mt5 = _mt5()
    _connect(mt5)
    try:
        info = mt5.account_info()
        terminal = mt5.terminal_info()
        if info is None:
            print(json.dumps({"error": "Could not retrieve account info", "detail": str(mt5.last_error())}))
            return
        print(json.dumps({
            "connected": True,
            "login": info.login,
            "server": info.server,
            "balance": info.balance,
            "equity": info.equity,
            "margin_free": info.margin_free,
            "currency": info.currency,
            "leverage": f"1:{info.leverage}",
            "trade_allowed": info.trade_allowed,
            "expert_enabled": terminal.trade_expert if terminal else None,
        }, indent=2))
    finally:
        mt5.shutdown()


def cmd_positions():
    mt5 = _mt5()
    _connect(mt5)
    try:
        positions = mt5.positions_get()
        if positions is None:
            positions = []
        result = []
        for p in positions:
            result.append({
                "ticket": p.ticket,
                "symbol": p.symbol,
                "type": "BUY" if p.type == 0 else "SELL",
                "volume": p.volume,
                "open_price": p.price_open,
                "current_price": p.price_current,
                "sl": p.sl,
                "tp": p.tp,
                "profit": round(p.profit, 2),
                "comment": p.comment,
                "magic": p.magic,
            })
        print(json.dumps({"count": len(result), "positions": result}, indent=2))
    finally:
        mt5.shutdown()


def cmd_start(mt5_path):
    if not mt5_path:
        print(json.dumps({"error": "Provide MT5 terminal path with --mt5-path"}))
        sys.exit(1)
    try:
        subprocess.Popen([mt5_path], shell=False)
        print(json.dumps({"status": "launched", "path": mt5_path}))
    except FileNotFoundError:
        print(json.dumps({"error": f"MT5 executable not found: {mt5_path}"}))
        sys.exit(1)


def cmd_stop():
    mt5 = _mt5()
    _connect(mt5)
    try:
        mt5.shutdown()
        # Also kill the process so the terminal actually closes
        subprocess.run(
            ["taskkill", "/IM", "terminal64.exe", "/F"],
            capture_output=True,
        )
        print(json.dumps({"status": "stopped"}))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="MT5 Agent — manage MT5 from the command line")
    parser.add_argument(
        "command",
        choices=["status", "positions", "start", "stop"],
        help="Action to perform",
    )
    parser.add_argument(
        "--mt5-path",
        default=r"C:\Program Files\MetaTrader 5\terminal64.exe",
        help="Path to terminal64.exe (used by 'start')",
    )
    args = parser.parse_args()

    if args.command == "status":
        cmd_status()
    elif args.command == "positions":
        cmd_positions()
    elif args.command == "start":
        cmd_start(args.mt5_path)
    elif args.command == "stop":
        cmd_stop()


if __name__ == "__main__":
    main()
