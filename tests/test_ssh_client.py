"""
Tests for SSH client utilities.
"""

import unittest

from remotex.ssh_client import _build_proxyjump_command, _parse_proxyjump_target


class TestSSHClientProxyJump(unittest.TestCase):
    """Test ProxyJump handling helpers."""

    def test_parse_proxyjump_with_user_and_port(self):
        target, port = _parse_proxyjump_target("user@jump.example.com:2222")
        self.assertEqual(target, "user@jump.example.com")
        self.assertEqual(port, "2222")

    def test_parse_proxyjump_ipv6(self):
        target, port = _parse_proxyjump_target("[2001:db8::1]:2200")
        self.assertEqual(target, "2001:db8::1")
        self.assertEqual(port, "2200")

    def test_build_proxyjump_command_first_hop(self):
        command = _build_proxyjump_command(
            "user@jump.example.com:2222,backup",
            hostname="target.example.com",
            port=22,
        )
        self.assertIn("ssh -p 2222 -W target.example.com:22", command)
        self.assertTrue(command.endswith(" user@jump.example.com"))

    def test_build_proxyjump_none(self):
        command = _build_proxyjump_command("none", hostname="host", port=22)
        self.assertIsNone(command)


if __name__ == "__main__":
    unittest.main()
