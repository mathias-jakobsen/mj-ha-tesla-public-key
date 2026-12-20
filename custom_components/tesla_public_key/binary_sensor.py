"""Binary sensor platform for the Tesla public key server integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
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
    """Set up Tesla public key binary sensor entity from a config entry."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities([TeslaPublicKeyServerStatusBinarySensor(entry, coordinator)])


class TeslaPublicKeyServerStatusBinarySensor(
    TeslaPublicKeyEntity, BinarySensorEntity
):
    """Binary sensor representing whether the Tesla public key endpoint is ready."""

    _attr_translation_key = "server_status"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        entry: TeslaPublicKeyConfigEntry,
        coordinator: TeslaPublicKeyCoordinator,
    ) -> None:
        """Initialize the server status binary sensor."""
        super().__init__(entry, coordinator, "server_status")

    @property
    def is_on(self) -> bool:
        """Return true when the public key file exists and passes PEM validation."""
        return self.coordinator.data.is_valid

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return non-blocking diagnostic attributes from the coordinator snapshot."""
        snapshot = self.coordinator.data
        attributes: dict[str, Any] = {
            "public_key_path": snapshot.relative_path,
            "endpoint_url": PUBLIC_KEY_ENDPOINT_URL,
            "file_exists": snapshot.file_exists,
            "file_size_bytes": snapshot.file_size_bytes,
            "is_valid_pem": snapshot.is_valid,
            "last_modified": (
                snapshot.last_modified_utc.isoformat()
                if snapshot.last_modified_utc is not None
                else None
            ),
        }
        if snapshot.error_code is not None:
            attributes["validation_error"] = snapshot.error_code
        return attributes
