"""Config flow, reconfigure flow, and options flow for Tesla public key server."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import HomeAssistant, callback

from .const import (
    CONF_PUBLIC_KEY_PATH,
    DEFAULT_PUBLIC_KEY_PATH,
    DOMAIN,
    ERROR_INVALID_PUBLIC_KEY,
)
from .coordinator import validate_and_load_public_key


async def _async_validate_key_path(
    hass: HomeAssistant, raw_path: str
) -> tuple[str, str | None]:
    """Validate the configured key file asynchronously without blocking the event loop."""
    cleaned_path = raw_path.strip()
    snapshot = await hass.async_add_executor_job(
        validate_and_load_public_key,
        Path(hass.config.config_dir),
        cleaned_path,
    )
    if snapshot.is_valid:
        return cleaned_path, None
    return cleaned_path, snapshot.error_code or ERROR_INVALID_PUBLIC_KEY


def _build_path_schema(default_path: str) -> vol.Schema:
    """Build schema for selecting the public key file path."""
    return vol.Schema(
        {
            vol.Required(
                CONF_PUBLIC_KEY_PATH,
                default=default_path,
            ): str,
        }
    )


class TeslaPublicKeyConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Tesla public key server."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial configuration step."""
        errors: dict[str, str] = {}

        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")

        default_path = DEFAULT_PUBLIC_KEY_PATH

        if user_input is not None:
            raw_path = str(user_input.get(CONF_PUBLIC_KEY_PATH, DEFAULT_PUBLIC_KEY_PATH))
            cleaned_path, error_key = await _async_validate_key_path(
                self.hass, raw_path
            )
            default_path = cleaned_path
            if error_key is not None:
                errors["base"] = error_key
            else:
                return self.async_create_entry(
                    title="Tesla Public Key Server",
                    data={CONF_PUBLIC_KEY_PATH: cleaned_path},
                )

        return self.async_show_form(
            step_id="user",
            data_schema=_build_path_schema(default_path),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle reconfiguration of the public key file path."""
        errors: dict[str, str] = {}
        reconfigure_entry = self._get_reconfigure_entry()

        current_path = str(
            reconfigure_entry.options.get(
                CONF_PUBLIC_KEY_PATH,
                reconfigure_entry.data.get(
                    CONF_PUBLIC_KEY_PATH, DEFAULT_PUBLIC_KEY_PATH
                ),
            )
        )
        default_path = current_path

        if user_input is not None:
            raw_path = str(user_input.get(CONF_PUBLIC_KEY_PATH, current_path))
            cleaned_path, error_key = await _async_validate_key_path(
                self.hass, raw_path
            )
            default_path = cleaned_path
            if error_key is not None:
                errors["base"] = error_key
            else:
                if CONF_PUBLIC_KEY_PATH in reconfigure_entry.options:
                    updated_options = dict(reconfigure_entry.options)
                    updated_options.pop(CONF_PUBLIC_KEY_PATH, None)
                    self.hass.config_entries.async_update_entry(
                        reconfigure_entry,
                        options=updated_options,
                    )
                return self.async_update_reload_and_abort(
                    reconfigure_entry,
                    data_updates={CONF_PUBLIC_KEY_PATH: cleaned_path},
                )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_build_path_schema(default_path),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ) -> TeslaPublicKeyOptionsFlowHandler:
        """Get the options flow for this handler."""
        return TeslaPublicKeyOptionsFlowHandler()


class TeslaPublicKeyOptionsFlowHandler(OptionsFlow):
    """Handle options flow for Tesla public key server."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage integration options."""
        errors: dict[str, str] = {}

        current_path = str(
            self.config_entry.options.get(
                CONF_PUBLIC_KEY_PATH,
                self.config_entry.data.get(
                    CONF_PUBLIC_KEY_PATH, DEFAULT_PUBLIC_KEY_PATH
                ),
            )
        )
        default_path = current_path

        if user_input is not None:
            raw_path = str(user_input.get(CONF_PUBLIC_KEY_PATH, current_path))
            cleaned_path, error_key = await _async_validate_key_path(
                self.hass, raw_path
            )
            default_path = cleaned_path
            if error_key is not None:
                errors["base"] = error_key
            else:
                return self.async_create_entry(
                    title="",
                    data={CONF_PUBLIC_KEY_PATH: cleaned_path},
                )

        return self.async_show_form(
            step_id="init",
            data_schema=_build_path_schema(default_path),
            errors=errors,
        )
