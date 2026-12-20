"""Base entity definitions for the Tesla public key server integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import TeslaPublicKeyCoordinator


def build_device_info(entry: ConfigEntry) -> DeviceInfo:
    """Build consistent DeviceInfo grouping all entities for a config entry."""
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name="Tesla public key server",
        manufacturer="Home Assistant",
        model="Public key endpoint",
        entry_type=DeviceEntryType.SERVICE,
    )


class TeslaPublicKeyEntity(CoordinatorEntity[TeslaPublicKeyCoordinator]):
    """Shared base class for all Tesla public key server entities."""

    _attr_has_entity_name = True

    def __init__(
        self,
        entry: ConfigEntry,
        coordinator: TeslaPublicKeyCoordinator,
        unique_id_suffix: str,
    ) -> None:
        """Initialize shared entity metadata and device link."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{unique_id_suffix}"
        self._attr_device_info = build_device_info(entry)
