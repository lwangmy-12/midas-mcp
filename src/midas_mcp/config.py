"""Configuration management for MIDAS MCP server."""

import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass
class MidasMCPConfig:
    """Central config loaded from environment variables."""

    # MIDAS connection
    midas_base_url: str = field(default_factory=lambda: os.getenv("MIDAS_BASE_URL", "http://localhost:1301"))
    midas_api_key: str = field(default_factory=lambda: os.getenv("MIDAS_API_KEY", ""))
    mock_mode: bool = field(default_factory=lambda: os.getenv("MIDAS_MOCK_MODE", "false").lower() == "true")

    # MCP server
    server_name: str = field(default_factory=lambda: os.getenv("MCP_SERVER_NAME", "midas-civil"))
    server_version: str = field(default_factory=lambda: os.getenv("MCP_SERVER_VERSION", "0.1.0"))

    # Logging
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))

    # Engineering defaults
    default_unit_system: str = field(default_factory=lambda: os.getenv("DEFAULT_UNIT_SYSTEM", "US"))

    @classmethod
    def from_env(cls) -> "MidasMCPConfig":
        return cls()
