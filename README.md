# Tesla Public Key Server

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=mathias-jakobsen&repository=mj-ha-tesla-public-key&category=integration)

Custom Home Assistant integration that serves a PEM-encoded Tesla Fleet API public key at the required well-known endpoint (`/.well-known/appspecific/com.tesla.3p.public-key.pem`) directly from Home Assistant, without requiring an external web server.

## Features

- **Unauthenticated well-known endpoint**: Serves `/.well-known/appspecific/com.tesla.3p.public-key.pem` with `text/plain` content type, `Access-Control-Allow-Origin: *`, and `Cache-Control: no-cache`.
- **Built-in safety validation**: Enforces that the configured path stays inside your Home Assistant configuration directory, validates the PEM public key block and Base64 DER payload, and refuses to serve files containing a `PRIVATE KEY` block.
- **Non-blocking async I/O**: All filesystem checks and reads run asynchronously off the Home Assistant event loop.
- **Instant refresh on request**: Incoming HTTP requests immediately pick up replaced key files and update Home Assistant entities without waiting for the next polling interval.
- **Diagnostic visibility**: Exposes endpoint readiness, configured file path, SHA-256 DER fingerprint, and an optional counter for served HTTP requests, plus downloadable diagnostics.
- **Multi-language UI**: Full English (`en`) and Danish (`da`) translations for config flow, reconfigure flow, options flow, and entities.

## Entities created

All entities are grouped under a single service device (`Tesla public key server`) with diagnostic category:

- `binary_sensor.tesla_public_key_server_server_status`: Connectivity sensor reporting `on` when the key file exists and passes PEM public key validation. Includes `public_key_path`, `endpoint_url`, `file_exists`, `file_size_bytes`, `is_valid_pem`, `last_modified`, and `validation_error` (when invalid).
- `sensor.tesla_public_key_server_key_file_path`: Configured relative path to the public key file.
- `sensor.tesla_public_key_server_key_fingerprint`: Lowercase SHA-256 hex digest of the DER-encoded public key (matches `openssl pkey -pubin -in tesla_public_key.pem -outform der | sha256sum`).
- `sensor.tesla_public_key_server_requests_served` (disabled by default): Total valid HTTP key responses served since startup, with `last_served_at` attribute.

## Installation

### HACS (recommended)

1. Click the **Open in HACS** badge above, or open **HACS -> Custom repositories** in Home Assistant.
2. Add `https://github.com/mathias-jakobsen/mj-ha-tesla-public-key` with category **Integration**.
3. Search for **Tesla Public Key Server** in HACS and click **Download**.
4. Place your PEM-encoded Tesla Fleet public key file inside your Home Assistant configuration directory (default: `config/tesla_public_key.pem`).
5. Restart Home Assistant.
6. Go to **Settings -> Devices & services -> Add integration -> Tesla Public Key Server**.

### Manual installation

1. Copy `custom_components/tesla_public_key/` into your Home Assistant `/config/custom_components/` directory.
2. Place your PEM-encoded Tesla Fleet public key file inside your Home Assistant configuration directory (default: `config/tesla_public_key.pem`).
3. Restart Home Assistant.
4. Go to **Settings -> Devices & services -> Add integration -> Tesla Public Key Server**.

## Configuration parameters

| Parameter | Default | Description |
| :--- | :--- | :--- |
| `public_key_path` | `tesla_public_key.pem` | Path to the PEM-encoded public key file, relative to your Home Assistant configuration directory. |

You can change the key file path at any time via **Reconfigure** or **Configure** on the integration card in **Settings -> Devices & services**.

## Data updates

- A background coordinator verifies the key file every 5 minutes (300 seconds) and logs state changes once on failure and once on recovery.
- Every incoming GET request to `/.well-known/appspecific/com.tesla.3p.public-key.pem` also refreshes the snapshot off the event loop so rotated keys take effect immediately.

## Examples

Verify the endpoint from your network or externally through your reverse proxy:

```bash
curl -i https://your-home-assistant-domain.example/.well-known/appspecific/com.tesla.3p.public-key.pem
```

Verify the SHA-256 fingerprint locally against `sensor.tesla_public_key_server_key_fingerprint`:

```bash
openssl pkey -pubin -in config/tesla_public_key.pem -outform der | sha256sum
```

## Known limitations

- Tesla Fleet API registration requires your Home Assistant domain to be reachable over HTTPS on port 443 with a valid public TLS certificate (for example via a reverse proxy or Cloudflare tunnel forwarding `/.well-known/appspecific/com.tesla.3p.public-key.pem` to Home Assistant).
- Only one instance of the integration can be configured because Home Assistant exposes a single well-known URL path.
- Key files larger than 16 KB are rejected to protect memory usage on the unauthenticated endpoint.

## Troubleshooting

- **HTTP 404 on endpoint**: Verify that the integration is enabled and loaded, and that `binary_sensor.tesla_public_key_server_server_status` is `Connected`.
- **File not found or invalid path**: Ensure the path is relative to your Home Assistant `config/` directory and does not traverse outside it.
- **Private key rejected**: Export the public key from your private key (`openssl ec -in private-key.pem -pubout -out tesla_public_key.pem`) and configure the path to the public key file only.
- **Diagnostics**: Download diagnostics from the integration's three-dot menu in **Settings -> Devices & services** to inspect current validation status, SHA-256 fingerprint, and served request statistics.

## Removal

1. Go to **Settings -> Devices & services -> Tesla Public Key Server** and delete the entry.
2. Uninstall the integration in HACS (or remove `/config/custom_components/tesla_public_key/`) and restart Home Assistant.
