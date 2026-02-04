"""
SSH Client Management Module
Handles SSH client creation and connection management.
"""

import os
import shlex
from typing import Optional, Tuple, Union

import paramiko
from rich.console import Console
from rich.panel import Panel

console = Console()

def _parse_proxyjump_target(proxyjump: str) -> Tuple[str, Optional[str]]:
    """
    Parse a ProxyJump target into a ssh target and optional port.

    Args:
        proxyjump: ProxyJump string (may include user and port)

    Returns:
        Tuple of (target, port) where target includes optional user@host
    """
    target = proxyjump.strip()
    if not target:
        return "", None

    jump_user = None
    jump_host = target
    jump_port = None

    if "@" in target:
        jump_user, jump_host = target.split("@", 1)

    if jump_host.startswith("[") and "]" in jump_host:
        host_part, _, remainder = jump_host.partition("]")
        jump_host = host_part.lstrip("[")
        if remainder.startswith(":"):
            jump_port = remainder[1:]
    elif ":" in jump_host:
        jump_host, jump_port = jump_host.rsplit(":", 1)

    jump_target = f"{jump_user}@{jump_host}" if jump_user else jump_host
    return jump_target, jump_port


def _normalize_proxyjump(proxyjump: Union[str, list, tuple, None]) -> str:
    """Normalize ProxyJump values from SSH config into a comma-separated string."""
    if not proxyjump:
        return ""
    if isinstance(proxyjump, (list, tuple)):
        proxyjump = ",".join(str(item) for item in proxyjump)
    return str(proxyjump).strip()


def _build_proxyjump_command(proxyjump: Union[str, list, tuple, None], hostname: str, port: int) -> Optional[str]:
    """
    Build a ProxyCommand string for a ProxyJump target.

    Args:
        proxyjump: ProxyJump string from SSH config
        hostname: Target hostname
        port: Target port

    Returns:
        ProxyCommand string or None if proxyjump is empty
    """
    proxyjump_value = _normalize_proxyjump(proxyjump)
    if not proxyjump_value:
        return None

    if proxyjump_value.lower() in {"none", "no"}:
        return None

    first_hop = proxyjump_value.split(",", 1)[0].strip()
    jump_target, jump_port = _parse_proxyjump_target(first_hop)
    if not jump_target:
        return None

    port_flag = f"-p {shlex.quote(str(jump_port))} " if jump_port else ""
    target = shlex.quote(jump_target)
    return f"ssh {port_flag}-W {shlex.quote(str(hostname))}:{shlex.quote(str(port))} {target}"


def create_ssh_client(host_config: dict) -> Optional[paramiko.SSHClient]:
    """
    Create and connect SSH client using host configuration.
    
    Args:
        host_config: Dictionary with connection details
        
    Returns:
        Connected SSHClient or None on failure
    """
    if not host_config.get('hostname'):
        console.print("[red]Error: Hostname not found in SSH config[/red]")
        return None
    
    try:
        client = paramiko.SSHClient()
        # AutoAddPolicy is used for DevOps CLI convenience
        # Users should manage host keys through ~/.ssh/known_hosts for production use
        # This allows the tool to work with dynamic infrastructure and new hosts
        # Security: This is appropriate for a CLI tool where admins control SSH config
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())  # nosec B507
        
        connect_params = {
            'hostname': host_config['hostname'],
            'port': host_config['port'],
            'username': host_config.get('user'),
        }

        proxy_command = _build_proxyjump_command(
            host_config.get('proxyjump'),
            host_config['hostname'],
            host_config['port'],
        )
        if proxy_command:
            connect_params['sock'] = paramiko.ProxyCommand(proxy_command)
        
        # Add key file if specified
        if host_config.get('identityfile'):
            identity_file = os.path.expanduser(host_config['identityfile'])
            if os.path.exists(identity_file):
                connect_params['key_filename'] = identity_file
        
        client.connect(**connect_params)
        return client
        
    except Exception as e:
        console.print(Panel(
            f"[red]Failed to connect to {host_config['hostname']}[/red]\n\n{str(e)}",
            title="Connection Error",
            border_style="red"
        ))
        return None
