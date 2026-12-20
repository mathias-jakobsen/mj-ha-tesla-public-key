"""Coordinator and PEM validation for the Tesla public key server integration."""

from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import hashlib
import logging
from pathlib import Path

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import (
    DOMAIN,
    ERROR_CANNOT_READ,
    ERROR_FILE_NOT_FOUND,
    ERROR_INVALID_PATH,
    ERROR_INVALID_PUBLIC_KEY,
    ERROR_PRIVATE_KEY_NOT_ALLOWED,
    MAX_PUBLIC_KEY_FILE_BYTES,
    MIN_PUBLIC_KEY_DER_BYTES,
    PEM_PRIVATE_KEY_MARKER,
    PEM_PUBLIC_KEY_FOOTER,
    PEM_PUBLIC_KEY_HEADER,
    UPDATE_INTERVAL_SECONDS,
)

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class PublicKeySnapshot:
    """Immutable snapshot describing the current public key file state."""

    relative_path: str
    is_valid: bool
    file_exists: bool
    file_size_bytes: int
    pem_content: str | None = None
    sha256_fingerprint: str | None = None
    last_modified_utc: datetime | None = None
    error_code: str | None = None


def resolve_safe_key_path(config_dir: Path, relative_path: str) -> Path | None:
    """Resolve the configured key path and ensure it stays inside the config directory."""
    cleaned = relative_path.strip()
    if not cleaned:
        return None

    try:
        base_dir = config_dir.resolve(strict=False)
        candidate = (base_dir / cleaned).resolve(strict=False)
    except (OSError, RuntimeError, ValueError):
        return None

    if not candidate.is_relative_to(base_dir) or candidate == base_dir:
        return None

    return candidate


def validate_and_load_public_key(
    config_dir: Path, relative_path: str
) -> PublicKeySnapshot:
    """Validate and load a PEM public key file from disk (runs in executor thread)."""
    cleaned_path = relative_path.strip()
    resolved_path = resolve_safe_key_path(config_dir, cleaned_path)
    if resolved_path is None:
        return PublicKeySnapshot(
            relative_path=cleaned_path,
            is_valid=False,
            file_exists=False,
            file_size_bytes=0,
            error_code=ERROR_INVALID_PATH,
        )

    try:
        if not resolved_path.exists() or not resolved_path.is_file():
            return PublicKeySnapshot(
                relative_path=cleaned_path,
                is_valid=False,
                file_exists=False,
                file_size_bytes=0,
                error_code=ERROR_FILE_NOT_FOUND,
            )

        file_stat = resolved_path.stat()
        file_size = file_stat.st_size
        last_modified = datetime.fromtimestamp(file_stat.st_mtime, tz=UTC)
    except OSError:
        return PublicKeySnapshot(
            relative_path=cleaned_path,
            is_valid=False,
            file_exists=False,
            file_size_bytes=0,
            error_code=ERROR_CANNOT_READ,
        )

    if file_size <= 0 or file_size > MAX_PUBLIC_KEY_FILE_BYTES:
        return PublicKeySnapshot(
            relative_path=cleaned_path,
            is_valid=False,
            file_exists=True,
            file_size_bytes=file_size,
            last_modified_utc=last_modified,
            error_code=ERROR_INVALID_PUBLIC_KEY,
        )

    try:
        raw_content = resolved_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return PublicKeySnapshot(
            relative_path=cleaned_path,
            is_valid=False,
            file_exists=True,
            file_size_bytes=file_size,
            last_modified_utc=last_modified,
            error_code=ERROR_CANNOT_READ,
        )

    if PEM_PRIVATE_KEY_MARKER in raw_content.upper():
        return PublicKeySnapshot(
            relative_path=cleaned_path,
            is_valid=False,
            file_exists=True,
            file_size_bytes=file_size,
            last_modified_utc=last_modified,
            error_code=ERROR_PRIVATE_KEY_NOT_ALLOWED,
        )

    header_index = raw_content.find(PEM_PUBLIC_KEY_HEADER)
    footer_index = raw_content.find(PEM_PUBLIC_KEY_FOOTER)
    if header_index == -1 or footer_index == -1 or footer_index <= header_index:
        return PublicKeySnapshot(
            relative_path=cleaned_path,
            is_valid=False,
            file_exists=True,
            file_size_bytes=file_size,
            last_modified_utc=last_modified,
            error_code=ERROR_INVALID_PUBLIC_KEY,
        )

    body_start = header_index + len(PEM_PUBLIC_KEY_HEADER)
    base64_body = "".join(raw_content[body_start:footer_index].split())
    if not base64_body:
        return PublicKeySnapshot(
            relative_path=cleaned_path,
            is_valid=False,
            file_exists=True,
            file_size_bytes=file_size,
            last_modified_utc=last_modified,
            error_code=ERROR_INVALID_PUBLIC_KEY,
        )

    try:
        der_bytes = base64.b64decode(base64_body, validate=True)
    except binascii.Error:
        return PublicKeySnapshot(
            relative_path=cleaned_path,
            is_valid=False,
            file_exists=True,
            file_size_bytes=file_size,
            last_modified_utc=last_modified,
            error_code=ERROR_INVALID_PUBLIC_KEY,
        )

    if len(der_bytes) < MIN_PUBLIC_KEY_DER_BYTES:
        return PublicKeySnapshot(
            relative_path=cleaned_path,
            is_valid=False,
            file_exists=True,
            file_size_bytes=file_size,
            last_modified_utc=last_modified,
            error_code=ERROR_INVALID_PUBLIC_KEY,
        )

    normalized_pem = (
        f"{raw_content[header_index : footer_index + len(PEM_PUBLIC_KEY_FOOTER)].strip()}\n"
    )
    fingerprint = hashlib.sha256(der_bytes).hexdigest()

    return PublicKeySnapshot(
        relative_path=cleaned_path,
        is_valid=True,
        file_exists=True,
        file_size_bytes=file_size,
        pem_content=normalized_pem,
        sha256_fingerprint=fingerprint,
        last_modified_utc=last_modified,
        error_code=None,
    )


class TeslaPublicKeyCoordinator(DataUpdateCoordinator[PublicKeySnapshot]):
    """Coordinator managing asynchronous validation and state of the public key file."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        public_key_path: str,
    ) -> None:
        """Initialize the Tesla public key coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=f"{DOMAIN}_{config_entry.entry_id}",
            update_interval=timedelta(seconds=UPDATE_INTERVAL_SECONDS),
        )
        self.public_key_path = public_key_path
        self._config_dir = Path(hass.config.config_dir)
        self._last_error_code: str | None = None
        self._requests_served: int = 0
        self._last_served_utc: datetime | None = None

    @property
    def requests_served(self) -> int:
        """Return total number of valid public key HTTP responses served."""
        return self._requests_served

    @property
    def last_served_utc(self) -> datetime | None:
        """Return UTC timestamp of the most recent successful HTTP response."""
        return self._last_served_utc

    def _log_status_transition(self, snapshot: PublicKeySnapshot) -> None:
        """Log key availability problems once on transition and once on recovery."""
        if snapshot.is_valid:
            if self._last_error_code is not None:
                _LOGGER.info(
                    "Tesla public key file '%s' is available and valid again",
                    snapshot.relative_path,
                )
                self._last_error_code = None
            return

        if snapshot.error_code != self._last_error_code:
            _LOGGER.warning(
                "Tesla public key file '%s' is unavailable or invalid (reason: %s)",
                snapshot.relative_path,
                snapshot.error_code,
            )
            self._last_error_code = snapshot.error_code

    async def _async_update_data(self) -> PublicKeySnapshot:
        """Validate and read the configured public key file without blocking."""
        snapshot = await self.hass.async_add_executor_job(
            validate_and_load_public_key,
            self._config_dir,
            self.public_key_path,
        )
        self._log_status_transition(snapshot)
        return snapshot

    async def async_get_snapshot_for_http(self) -> PublicKeySnapshot:
        """Refresh the key snapshot on HTTP request and update listeners if changed."""
        previous_snapshot = self.data
        snapshot = await self.hass.async_add_executor_job(
            validate_and_load_public_key,
            self._config_dir,
            self.public_key_path,
        )
        self._log_status_transition(snapshot)

        if snapshot.is_valid:
            self._requests_served += 1
            self._last_served_utc = dt_util.utcnow()

        if snapshot != previous_snapshot:
            self.async_set_updated_data(snapshot)
        elif snapshot.is_valid:
            self.async_update_listeners()

        return snapshot
