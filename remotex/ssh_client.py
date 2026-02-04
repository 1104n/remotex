"""
SSH Client Management Module
Handles SSH client creation and connection management.
"""

import os
import shlex
from typing import Optional

import paramiko
from rich.console import Console
from rich.panel import Panel

from remotex.ssh_config import parse_ssh_config

console = Console()


def _build_proxy_command(target_host: str, target_port: int, proxy_jump: str) -> Optional[paramiko.ProxyCommand]:
    if not proxy_jump:
        return None

    jump_alias = proxy_jump.split(",")[0].strip()
    if not jump_alias:
        return None

    jump_user = None
    jump_host = jump_alias
    if "@" in jump_alias:
        jump_user, jump_host = jump_alias.split("@", 1)

    jump_config = parse_ssh_config(jump_host) if jump_host else None
    jump_hostname = jump_config.get("hostname") if jump_config and jump_config.get("hostname") else jump_host
    jump_port = jump_config.get("port", 22) if jump_config else 22
    jump_user = jump_user or (jump_config.get("user") if jump_config else None)

    proxy_command = [
        "ssh",
        "-W",
        f"{target_host}:{target_port}",
        "-p",
        str(jump_port),
    ]

    jump_identity = jump_config.get("identityfile") if jump_config else None
    if jump_identity:
        identity_file = os.path.expanduser(jump_identity)
        if os.path.exists(identity_file):
            proxy_command.extend(["-i", identity_file])

    if jump_user:
        proxy_command.append(f"{jump_user}@{jump_hostname}")
    else:
        proxy_command.append(jump_hostname)

    command = " ".join(shlex.quote(part) for part in proxy_command)
    return paramiko.ProxyCommand(command)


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
        
        # Add key file if specified
        if host_config.get('identityfile'):
            identity_file = os.path.expanduser(host_config['identityfile'])
            if os.path.exists(identity_file):
                connect_params['key_filename'] = identity_file

        proxy_jump = host_config.get("proxyjump")
        if proxy_jump:
            proxy_command = _build_proxy_command(host_config["hostname"], host_config["port"], proxy_jump)
            if proxy_command:
                connect_params["sock"] = proxy_command
        
        client.connect(**connect_params)
        return client
        
    except Exception as e:
        console.print(Panel(
            f"[red]Failed to connect to {host_config['hostname']}[/red]\n\n{str(e)}",
            title="Connection Error",
            border_style="red"
        ))
        return None
