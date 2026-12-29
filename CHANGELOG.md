# Changelog

All notable changes to Tesla Public Key Server are documented in this file.

## [v2.0.1] - 2026-12-29

### Improved
- **Home Assistant Marketplace categories and Platinum test coverage:** Added official Home Assistant integration categories (`vehicles_transport.cars_evs`, `local_services`) to `manifest.json`, added offline unit tests covering all Platinum `quality_scale.yaml` rules, and standardized GitHub documentation.

## [v2.0.0] - 2026-12-20

### Added
- **HACS packaging:** Added `hacs.json`, GitHub Actions validation (`hassfest`, `hacs/action`, and asset/translation checks), and standalone repository documentation.
- **Platinum quality scale:** Migrated to typed `ConfigEntry.runtime_data`, `DataUpdateCoordinator` for non-blocking file validation, `DeviceEntryType.SERVICE`, reconfigure flow, downloadable diagnostics, local brand icons (`256x256` and `512x512`), `icons.json`, `strings.json`, and `quality_scale.yaml`.
- **Security hardening:** Added path traversal protection inside the Home Assistant config directory, strict PEM public key and Base64 DER validation, explicit rejection of `PRIVATE KEY` files, and sanitized HTTP error responses.
- **Diagnostic sensors:** Added `key_fingerprint` (SHA-256 DER digest) and `requests_served` (disabled by default) alongside `server_status` and `key_file_path`.

### Fixed
- **Event loop and lifecycle:** Removed all synchronous filesystem calls from HTTP view, config flow, and entity properties; registered the HTTP view once in `async_setup` so reloads and unloads behave cleanly.
- **Entity translations:** Switched entity platforms to `_attr_translation_key` so English and Danish entity names render properly.
