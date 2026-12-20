"""Constants for the Tesla public key server integration."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "tesla_public_key"

CONF_PUBLIC_KEY_PATH = "public_key_path"
DEFAULT_PUBLIC_KEY_PATH = "tesla_public_key.pem"

PUBLIC_KEY_ENDPOINT_URL = "/.well-known/appspecific/com.tesla.3p.public-key.pem"

UPDATE_INTERVAL_SECONDS = 300
MAX_PUBLIC_KEY_FILE_BYTES = 16384
MIN_PUBLIC_KEY_DER_BYTES = 32

PEM_PUBLIC_KEY_HEADER = "-----BEGIN PUBLIC KEY-----"
PEM_PUBLIC_KEY_FOOTER = "-----END PUBLIC KEY-----"
PEM_PRIVATE_KEY_MARKER = "PRIVATE KEY"

ERROR_INVALID_PATH = "invalid_path"
ERROR_FILE_NOT_FOUND = "file_not_found"
ERROR_CANNOT_READ = "cannot_read"
ERROR_PRIVATE_KEY_NOT_ALLOWED = "private_key_not_allowed"
ERROR_INVALID_PUBLIC_KEY = "invalid_public_key"

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.SENSOR,
]
