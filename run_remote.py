#!/usr/bin/env python3
"""Run commands on remote servers via SSH."""

import argparse
import subprocess
import sys
from dataclasses import dataclass


@dataclass
class RemoteResult:
    host: str
    command: str
    returncode: int
    stdout: str
    stderr: str


def run_remote(host, command, user=None, port=22, key_file=None, timeout=30):
    """Execute a command on a remote host via SSH and return the result."""
    ssh_cmd = [
        "ssh",
        "-p", str(port),
        "-o", "BatchMode=yes",
        "-o", f"ConnectTimeout={timeout}",
        "-o", "StrictHostKeyChecking=accept-new",
    ]

    if key_file:
        ssh_cmd.extend(["-i", key_file])

    target = f"{user}@{host}" if user else host
    ssh_cmd.append(target)
    ssh_cmd.append(command)

    result = subprocess.run(ssh_cmd, capture_output=True, text=True)
    return RemoteResult(
        host=host,
        command=command,
        returncode=result.returncode,
        stdout=result.stdout,
        stderr=result.stderr,
    )


def run_remote_multi(hosts, command, user=None, port=22, key_file=None, timeout=30):
    """Execute a command on multiple remote hosts and return a list of results."""
    return [
        run_remote(host, command, user=user, port=port, key_file=key_file, timeout=timeout)
        for host in hosts
    ]


def main():
    parser = argparse.ArgumentParser(
        description="Run a command on one or more remote servers via SSH"
    )
    parser.add_argument("hosts", nargs="+", help="Remote host(s) to connect to")
    parser.add_argument("command", help="Command to execute on the remote host(s)")
    parser.add_argument("-u", "--user", help="SSH username")
    parser.add_argument("-p", "--port", type=int, default=22, help="SSH port (default: 22)")
    parser.add_argument("-i", "--identity", help="Path to SSH private key file")
    parser.add_argument(
        "-t", "--timeout", type=int, default=30, help="Connection timeout in seconds (default: 30)"
    )

    args = parser.parse_args()

    results = run_remote_multi(
        hosts=args.hosts,
        command=args.command,
        user=args.user,
        port=args.port,
        key_file=args.identity,
        timeout=args.timeout,
    )

    multi = len(results) > 1
    overall_rc = 0

    for result in results:
        if multi:
            prefix = f"[{result.host}] "
        else:
            prefix = ""

        if result.stdout:
            for line in result.stdout.splitlines():
                print(f"{prefix}{line}")

        if result.stderr:
            for line in result.stderr.splitlines():
                print(f"{prefix}{line}", file=sys.stderr)

        if result.returncode != 0:
            overall_rc = result.returncode

    sys.exit(overall_rc)


if __name__ == "__main__":
    main()
