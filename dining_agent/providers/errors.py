"""Shared provider errors for external map services."""

from __future__ import annotations


class ProviderAPIError(RuntimeError):
    """Raised when an external provider returns an explicit API error."""

    def __init__(self, provider: str, code: str | int, message: str) -> None:
        self.provider = provider
        self.code = str(code)
        self.message = message or "unknown error"
        super().__init__(f"{provider} error {self.code}: {self.message}")
