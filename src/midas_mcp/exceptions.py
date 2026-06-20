"""Custom exception classes for MIDAS MCP server."""


class MidasMCPError(Exception):
    """Base exception for all MIDAS MCP errors."""


class MidasConnectionError(MidasMCPError):
    """Cannot connect to MIDAS Civil NX API."""


class MidasAPIError(MidasMCPError):
    """MIDAS API returned an error response."""

    def __init__(self, message: str, status_code: int | None = None, response: dict | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.response = response


class MidasValidationError(MidasMCPError):
    """Input validation failed before sending to MIDAS."""


class MidasToolError(MidasMCPError):
    """An MCP tool encountered an error during execution."""
