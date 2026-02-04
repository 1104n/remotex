"""
Tests for configuration management
"""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remotex.config import (
    load_config,
    save_config,
    get_default_server,
    set_default_server
)


class TestConfig(unittest.TestCase):
    """Test configuration operations."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.test_config = {
            "default_server": "test1",
            "parallel_connections": 5,
            "timeout": 30,
            "groups": {},
            "command_aliases": {}
        }
    
    def test_load_config(self):
        """Test loading configuration."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.json"
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(self.test_config, f)

            with patch("remotex.config.CONFIG_DIR", Path(temp_dir)), patch(
                "remotex.config.CONFIG_FILE", config_path
            ):
                config = load_config()

        self.assertEqual(config["default_server"], "test1")
        self.assertEqual(config["parallel_connections"], 5)
    
    def test_get_default_server(self):
        """Test getting default server."""
        with patch("remotex.config.load_config") as mock_load:
            mock_load.return_value = {"default_server": "test1"}
            server = get_default_server()
            self.assertEqual(server, "test1")


if __name__ == '__main__':
    unittest.main()
