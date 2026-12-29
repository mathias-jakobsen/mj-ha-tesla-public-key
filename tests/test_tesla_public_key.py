"""Unit tests for Tesla Public Key Server PEM validation, path safety, and config flow."""

from __future__ import annotations

import base64
from pathlib import Path
import sys
import tempfile
import types
from typing import Any
import unittest


def _install_stubs() -> None:
    if "homeassistant.const" in sys.modules:
        return

    def _mk(name: str) -> types.ModuleType:
        mod = types.ModuleType(name)
        sys.modules[name] = mod
        return mod

    _mk("homeassistant")
    const = _mk("homeassistant.const")
    core = _mk("homeassistant.core")
    config_entries = _mk("homeassistant.config_entries")
    _mk("homeassistant.components")
    http_mod = _mk("homeassistant.components.http")
    _mk("homeassistant.helpers")
    cv = _mk("homeassistant.helpers.config_validation")
    selector = _mk("homeassistant.helpers.selector")
    typing_mod = _mk("homeassistant.helpers.typing")
    uc = _mk("homeassistant.helpers.update_coordinator")
    _mk("homeassistant.util")
    dt_mod = _mk("homeassistant.util.dt")

    if "aiohttp" not in sys.modules:
        aio = _mk("aiohttp")
        aio.web = types.SimpleNamespace(Request=object, Response=object)

    if "voluptuous" not in sys.modules:
        vol = _mk("voluptuous")

        class _M:
            def __init__(self, key: Any, default: Any = None, description: Any = None) -> None:
                self.schema = key
                self.default = default

        vol.Schema = lambda s: (lambda d: d)
        vol.Optional = _M
        vol.Required = _M

    const.Platform = types.SimpleNamespace(BINARY_SENSOR="binary_sensor", SENSOR="sensor")
    http_mod.HomeAssistantView = object
    cv.empty_config_schema = lambda d: (lambda c: c)
    typing_mod.ConfigType = dict
    config_entries.ConfigEntryState = types.SimpleNamespace(LOADED="loaded")

    core.HomeAssistant = object
    core.callback = lambda fn: fn

    class _Flow:
        def __init__(self) -> None:
            self.hass: Any = None
            self.config_entry: Any = None
            self._reconfigure_entry: Any = None

        async def async_set_unique_id(self, uid: str) -> None:
            self._uid = uid

        def _abort_if_unique_id_configured(self) -> None:
            return None

        def _get_reconfigure_entry(self) -> Any:
            return self._reconfigure_entry

        def async_show_form(self, **kwargs: Any) -> dict[str, Any]:
            return {"type": "form", **kwargs}

        def async_create_entry(self, **kwargs: Any) -> dict[str, Any]:
            return {"type": "create_entry", **kwargs}

    class _ConfigFlow(_Flow):
        def __init_subclass__(cls, **kwargs: Any) -> None:
            super().__init_subclass__()

    config_entries.ConfigEntry = object
    config_entries.ConfigFlow = _ConfigFlow
    config_entries.ConfigFlowResult = dict
    config_entries.OptionsFlow = _Flow

    class _Sel:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

    selector.TextSelector = _Sel
    selector.TextSelectorConfig = _Sel
    selector.TextSelectorType = types.SimpleNamespace(TEXT="text")

    class _DUC:
        def __class_getitem__(cls, item: Any) -> type:
            return cls

        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

    uc.DataUpdateCoordinator = _DUC
    dt_mod.utcnow = lambda: None


_install_stubs()

from custom_components.tesla_public_key.const import (  # noqa: E402
    ERROR_FILE_NOT_FOUND,
    ERROR_INVALID_PATH,
    ERROR_PRIVATE_KEY_NOT_ALLOWED,
)
from custom_components.tesla_public_key.coordinator import (  # noqa: E402
    resolve_safe_key_path,
    validate_and_load_public_key,
)


class TestTeslaPublicKeyServer(unittest.TestCase):
    """Verify path traversal protection, private-key rejection, and valid PEM loading."""

    def test_path_traversal_blocked_and_valid_pem_loaded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)

            # Traversal outside config dir is rejected
            self.assertIsNone(resolve_safe_key_path(base, "../etc/passwd"))
            self.assertIsNone(resolve_safe_key_path(base, ""))
            snap_bad_path = validate_and_load_public_key(base, "../outside.pem")
            self.assertFalse(snap_bad_path.is_valid)
            self.assertEqual(snap_bad_path.error_code, ERROR_INVALID_PATH)

            # Missing file reports ERROR_FILE_NOT_FOUND
            snap_missing = validate_and_load_public_key(base, "tesla/public.pem")
            self.assertFalse(snap_missing.is_valid)
            self.assertEqual(snap_missing.error_code, ERROR_FILE_NOT_FOUND)

            # Private key is strictly refused
            priv_file = base / "private.pem"
            priv_file.write_text(
                "-----BEGIN PRIVATE KEY-----\nAAAA\n-----END PRIVATE KEY-----\n",
                encoding="utf-8",
            )
            snap_priv = validate_and_load_public_key(base, "private.pem")
            self.assertFalse(snap_priv.is_valid)
            self.assertEqual(snap_priv.error_code, ERROR_PRIVATE_KEY_NOT_ALLOWED)

            # Valid public key PEM succeeds with deterministic SHA-256 fingerprint
            der_bytes = b"\x30\x59" + (b"\x01" * 89)
            b64_body = base64.b64encode(der_bytes).decode("ascii")
            pub_file = base / "public.pem"
            pub_file.write_text(
                f"-----BEGIN PUBLIC KEY-----\n{b64_body}\n-----END PUBLIC KEY-----\n",
                encoding="utf-8",
            )
            snap_ok = validate_and_load_public_key(base, "public.pem")
            self.assertTrue(snap_ok.is_valid)
            self.assertIsNotNone(snap_ok.sha256_fingerprint)
            self.assertIn("BEGIN PUBLIC KEY", snap_ok.pem_content or "")


if __name__ == "__main__":
    unittest.main()
