"""Tests for run_remote.py"""

import subprocess
import unittest
from unittest.mock import MagicMock, patch

from run_remote import RemoteResult, run_remote, run_remote_multi


def _make_proc(stdout="", stderr="", returncode=0):
    m = MagicMock()
    m.stdout = stdout
    m.stderr = stderr
    m.returncode = returncode
    return m


class TestRunRemote(unittest.TestCase):

    @patch("run_remote.subprocess.run")
    def test_basic_command(self, mock_run):
        mock_run.return_value = _make_proc(stdout="hello\n")
        result = run_remote("example.com", "echo hello")

        self.assertEqual(result.host, "example.com")
        self.assertEqual(result.command, "echo hello")
        self.assertEqual(result.stdout, "hello\n")
        self.assertEqual(result.returncode, 0)

    @patch("run_remote.subprocess.run")
    def test_ssh_args_include_host(self, mock_run):
        mock_run.return_value = _make_proc()
        run_remote("myhost.example.com", "ls")

        called_cmd = mock_run.call_args[0][0]
        self.assertIn("myhost.example.com", called_cmd)

    @patch("run_remote.subprocess.run")
    def test_user_prefixed_to_host(self, mock_run):
        mock_run.return_value = _make_proc()
        run_remote("myhost.example.com", "ls", user="alice")

        called_cmd = mock_run.call_args[0][0]
        self.assertIn("alice@myhost.example.com", called_cmd)

    @patch("run_remote.subprocess.run")
    def test_no_user_omits_prefix(self, mock_run):
        mock_run.return_value = _make_proc()
        run_remote("myhost.example.com", "ls")

        called_cmd = mock_run.call_args[0][0]
        # host should appear without "@" prefix
        self.assertIn("myhost.example.com", called_cmd)
        self.assertNotIn("@myhost.example.com", " ".join(called_cmd))

    @patch("run_remote.subprocess.run")
    def test_custom_port(self, mock_run):
        mock_run.return_value = _make_proc()
        run_remote("myhost.example.com", "ls", port=2222)

        called_cmd = mock_run.call_args[0][0]
        port_idx = called_cmd.index("-p")
        self.assertEqual(called_cmd[port_idx + 1], "2222")

    @patch("run_remote.subprocess.run")
    def test_identity_file(self, mock_run):
        mock_run.return_value = _make_proc()
        run_remote("myhost.example.com", "ls", key_file="/home/user/.ssh/id_rsa")

        called_cmd = mock_run.call_args[0][0]
        self.assertIn("-i", called_cmd)
        key_idx = called_cmd.index("-i")
        self.assertEqual(called_cmd[key_idx + 1], "/home/user/.ssh/id_rsa")

    @patch("run_remote.subprocess.run")
    def test_non_zero_exit_captured(self, mock_run):
        mock_run.return_value = _make_proc(stderr="permission denied", returncode=255)
        result = run_remote("myhost.example.com", "cat /root/secret")

        self.assertEqual(result.returncode, 255)
        self.assertIn("permission denied", result.stderr)

    @patch("run_remote.subprocess.run")
    def test_run_remote_multi_calls_each_host(self, mock_run):
        mock_run.return_value = _make_proc(stdout="ok\n")
        hosts = ["host1.example.com", "host2.example.com", "host3.example.com"]
        results = run_remote_multi(hosts, "uptime")

        self.assertEqual(len(results), 3)
        self.assertEqual(mock_run.call_count, 3)
        result_hosts = [r.host for r in results]
        self.assertEqual(result_hosts, hosts)

    @patch("run_remote.subprocess.run")
    def test_run_remote_multi_propagates_kwargs(self, mock_run):
        mock_run.return_value = _make_proc()
        run_remote_multi(["h1.example.com", "h2.example.com"], "id", user="bob", port=2222)

        for call in mock_run.call_args_list:
            cmd = call[0][0]
            self.assertIn("bob@h1.example.com" if "h1" in " ".join(cmd) else "bob@h2.example.com", cmd)
            port_idx = cmd.index("-p")
            self.assertEqual(cmd[port_idx + 1], "2222")

    def test_remote_result_dataclass(self):
        r = RemoteResult(host="h", command="cmd", returncode=0, stdout="out", stderr="")
        self.assertEqual(r.host, "h")
        self.assertEqual(r.stdout, "out")


if __name__ == "__main__":
    unittest.main()
