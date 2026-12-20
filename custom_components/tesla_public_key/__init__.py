"""Tesla public key server integration for Home Assistant."""

from __future__ import annotations

from dataclasses import dataclass

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant
import homeassistant.helpers.config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import (
    CONF_PUBLIC_KEY_PATH,
    DEFAULT_PUBLIC_KEY_PATH,
    DOMAIN,
    ERROR_FILE_NOT_FOUND,
    PLATFORMS,
    PUBLIC_KEY_ENDPOINT_URL,
)
from .coordinator import TeslaPublicKeyCoordinator

CONFIG_SCHEMA = cv.empty_config_schema(DOMAIN)


@dataclass(slots=True)
class TeslaPublicKeyRuntimeData:
    """Runtime data stored on the Tesla public key config entry."""

    coordinator: TeslaPublicKeyCoordinator


type TeslaPublicKeyConfigEntry = ConfigEntry[TeslaPublicKeyRuntimeData]


def _get_active_runtime_data(
    hass: HomeAssistant,
) -> TeslaPublicKeyRuntimeData | None:
    """Return runtime data from the active loaded config entry, if present."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        if (
            entry.state is ConfigEntryState.LOADED
            and hasattr(entry, "runtime_data")
            and entry.runtime_data is not None
        ):
            return entry.runtime_data
    return None


class TeslaPublicKeyView(HomeAssistantView):
    """HTTP view serving the Tesla Fleet API public key unauthenticated."""

    url = PUBLIC_KEY_ENDPOINT_URL
    name = f"api:{DOMAIN}"
    requires_auth = False

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize the HTTP view."""
        self.hass = hass

    async def get(self, request: web.Request) -> web.Response:
        """Handle GET requests for the Tesla Fleet public key."""
        runtime_data = _get_active_runtime_data(self.hass)
        if runtime_data is None:
            return web.Response(
                status=404,
                text="Tesla public key integration is not active",
                content_type="text/plain",
            )

        snapshot = await runtime_data.coordinator.async_get_snapshot_for_http()
        if not snapshot.is_valid or snapshot.pem_content is None:
            status_code = 404 if snapshot.error_code == ERROR_FILE_NOT_FOUND else 503
            return web.Response(
                status=status_code,
                text="Tesla public key is unavailable",
                content_type="text/plain",
            )

        return web.Response(
            text=snapshot.pem_content,
            content_type="text/plain",
            headers={
                "Access-Control-Allow-Origin": "*",
                "Cache-Control": "no-cache",
            },
        )


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the Tesla public key server component and register the HTTP view once."""
    hass.http.register_view(TeslaPublicKeyView(hass))
    return True


async def async_setup_entry(
    hass: HomeAssistant, entry: TeslaPublicKeyConfigEntry
) -> bool:
    """Set up Tesla public key server from a config entry."""
    public_key_path = str(
        entry.options.get(
            CONF_PUBLIC_KEY_PATH,
            entry.data.get(CONF_PUBLIC_KEY_PATH, DEFAULT_PUBLIC_KEY_PATH),
        )
    )

    coordinator = TeslaPublicKeyCoordinator(
        hass=hass,
        config_entry=entry,
        public_key_path=public_key_path,
    )
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = TeslaPublicKeyRuntimeData(coordinator=coordinator)
    entry.async_on_unload(entry.add_update_listener(_async_update_options))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_update_options(
    hass: HomeAssistant, entry: TeslaPublicKeyConfigEntry
) -> None:
    """Reload the config entry when options are updated."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(
    hass: HomeAssistant, entry: TeslaPublicKeyConfigEntry
) -> bool:
    """Unload a config entry cleanly."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
