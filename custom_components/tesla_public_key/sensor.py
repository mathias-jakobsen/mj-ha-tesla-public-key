"""Sensor platform for the Tesla public key server integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import TeslaPublicKeyConfigEntry
from .const import PUBLIC_KEY_ENDPOINT_URL
from .coordinator import TeslaPublicKeyCoordinator
from .entity import TeslaPublicKeyEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TeslaPublicKeyConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Tesla public key sensor entities from a config entry."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        [
            TeslaPublicKeyFilePathSensor(entry, coordinator),
            TeslaPublicKeyFingerprintSensor(entry, coordinator),
            TeslaPublicKeyRequestsServedSensor(entry, coordinator),
        ]
    )


class TeslaPublicKeyFilePathSensor(TeslaPublicKeyEntity, SensorEntity):
    """Sensor exposing the configured relative public key file path."""

    _attr_translation_key = "key_file_path"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        entry: TeslaPublicKeyConfigEntry,
        coordinator: TeslaPublicKeyCoordinator,
    ) -> None:
        """Initialize the key file path sensor."""
        super().__init__(entry, coordinator, "key_file_path")

    @property
    def native_value(self) -> str:
        """Return configured relative public key file path."""
        return self.coordinator.data.relative_path

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return non-blocking diagnostic attributes."""
        snapshot = self.coordinator.data
        return {
            "endpoint_url": PUBLIC_KEY_ENDPOINT_URL,
            "file_exists": snapshot.file_exists,
            "file_size_bytes": snapshot.file_size_bytes,
            "is_valid_pem": snapshot.is_valid,
        }


class TeslaPublicKeyFingerprintSensor(TeslaPublicKeyEntity, SensorEntity):
    """Sensor exposing the SHA-256 fingerprint of the active public key."""

    _attr_translation_key = "key_fingerprint"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        entry: TeslaPublicKeyConfigEntry,
        coordinator: TeslaPublicKeyCoordinator,
    ) -> None:
        """Initialize the key fingerprint sensor."""
        super().__init__(entry, coordinator, "key_fingerprint")

    @property
    def native_value(self) -> str | None:
        """Return the SHA-256 DER fingerprint when the key is valid."""
        return self.coordinator.data.sha256_fingerprint

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return fingerprint metadata attributes."""
        snapshot = self.coordinator.data
        return {
            "algorithm": "SHA-256",
            "last_modified": (
                snapshot.last_modified_utc.isoformat()
                if snapshot.last_modified_utc is not None
                else None
            ),
        }


class TeslaPublicKeyRequestsServedSensor(TeslaPublicKeyEntity, SensorEntity):
    """Diagnostic sensor counting valid public key HTTP responses served."""

    _attr_translation_key = "requests_served"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_entity_registry_enabled_default = False

    def __init__(
        self,
        entry: TeslaPublicKeyConfigEntry,
        coordinator: TeslaPublicKeyCoordinator,
    ) -> None:
        """Initialize the requests served sensor."""
        super().__init__(entry, coordinator, "requests_served")

    @property
    def native_value(self) -> int:
        """Return total number of valid key responses served since startup."""
        return self.coordinator.requests_served

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return timestamp of the last served HTTP request."""
        return {
            "endpoint_url": PUBLIC_KEY_ENDPOINT_URL,
            "last_served_at": (
                self.coordinator.last_served_utc.isoformat()
                if self.coordinator.last_served_utc is not None
                else None
            ),
        }
