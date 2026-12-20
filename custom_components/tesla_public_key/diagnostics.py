"""Diagnostics support for the Tesla public key server integration."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from . import TeslaPublicKeyConfigEntry
from .const import PUBLIC_KEY_ENDPOINT_URL


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: TeslaPublicKeyConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for the Tesla public key server config entry."""
    coordinator = entry.runtime_data.coordinator
    snapshot = coordinator.data

    return {
        "entry": {
            "entry_id": entry.entry_id,
            "title": entry.title,
            "data": dict(entry.data),
            "options": dict(entry.options),
        },
        "endpoint": {
            "url": PUBLIC_KEY_ENDPOINT_URL,
            "requests_served": coordinator.requests_served,
            "last_served_utc": (
                coordinator.last_served_utc.isoformat()
                if coordinator.last_served_utc is not None
                else None
            ),
        },
        "public_key": {
            "relative_path": snapshot.relative_path,
            "file_exists": snapshot.file_exists,
            "is_valid": snapshot.is_valid,
            "file_size_bytes": snapshot.file_size_bytes,
            "sha256_fingerprint": snapshot.sha256_fingerprint,
            "last_modified_utc": (
                snapshot.last_modified_utc.isoformat()
                if snapshot.last_modified_utc is not None
                else None
            ),
            "error_code": snapshot.error_code,
        },
    }
