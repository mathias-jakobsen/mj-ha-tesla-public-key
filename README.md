<img src="custom_components/tesla_public_key/brand/icon.png" alt="Tesla Public Key Server icon" width="64" height="64">

# Tesla Public Key Server

[![Latest release](https://img.shields.io/github/v/release/mathias-jakobsen/mj-ha-tesla-public-key)](https://github.com/mathias-jakobsen/mj-ha-tesla-public-key/releases)
[![Validate](https://github.com/mathias-jakobsen/mj-ha-tesla-public-key/actions/workflows/validate.yaml/badge.svg)](https://github.com/mathias-jakobsen/mj-ha-tesla-public-key/actions/workflows/validate.yaml)
[![License](https://img.shields.io/github/license/mathias-jakobsen/mj-ha-tesla-public-key)](LICENSE)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=mathias-jakobsen&repository=mj-ha-tesla-public-key&category=integration)

Host your Tesla Fleet API public key directly from Home Assistant at the required `/.well-known/appspecific/com.tesla.3p.public-key.pem` URL — no separate web server or nginx config needed. Built-in validation ensures only valid public keys are ever served.

## Features

- **Zero external web server**: Serves `/.well-known/appspecific/com.tesla.3p.public-key.pem` directly from Home Assistant with `text/plain`, `Access-Control-Allow-Origin: *`, and `Cache-Control: no-cache`.
- **Built-in safety guards**: Restricts file access strictly to your Home Assistant `config/` directory, validates PEM and Base64 DER structure, and refuses to serve any file containing a `PRIVATE KEY` block.
- **Instant key rotation**: Incoming HTTP requests immediately pick up replaced key files and refresh status sensors without waiting for polling.
- **Health and fingerprint visibility**: Exposes server readiness, configured file path, SHA-256 fingerprint, optional request counter, and downloadable diagnostics.
- **Full English and Danish UI**: Translated setup, reconfiguration, options, and entities in both English and Danish.

## Installation

### Install with HACS (recommended)

1. Click the **Open in HACS** button above (or open **HACS -> Custom repositories** and add `https://github.com/mathias-jakobsen/mj-ha-tesla-public-key` with category **Integration**).
2. Search for **Tesla Public Key Server** in HACS and click **Download**.
3. Place your PEM-encoded Tesla Fleet **public** key inside your Home Assistant configuration directory (default: `config/tesla_public_key.pem`).
4. Restart Home Assistant.
5. Go to **Settings -> Devices & services -> Add integration** and search for **Tesla Public Key Server**.

<details>
<summary>Manual installation</summary>

1. Copy `custom_components/tesla_public_key/` into your Home Assistant `/config/custom_components/` directory.
2. Place your PEM-encoded Tesla Fleet public key inside your Home Assistant configuration directory (default: `config/tesla_public_key.pem`).
3. Restart Home Assistant.
4. Go to **Settings -> Devices & services -> Add integration** and search for **Tesla Public Key Server**.

</details>

## Configuration

| Parameter | Default | Description |
| :--- | :--- | :--- |
| `public_key_path` | `tesla_public_key.pem` | Path to the PEM-encoded public key file, relative to your Home Assistant `config/` directory. |

You can change the key file path at any time via **Reconfigure** or **Configure** on the integration card in **Settings -> Devices & services**.

## Entities

All entities are grouped under a single diagnostic service device (`Tesla public key server`):

| Platform | Entity | Purpose |
| :--- | :--- | :--- |
| `binary_sensor` | `server_status` | `on` (`Connected`) when the key file exists and passes PEM public key validation; includes `public_key_path`, `endpoint_url`, `file_exists`, `file_size_bytes`, `is_valid_pem`, `last_modified`, and `validation_error`. |
| `sensor` | `key_file_path` | Configured relative path to the public key file. |
| `sensor` | `key_fingerprint` | Lowercase SHA-256 hex digest of the DER-encoded public key. |
| `sensor` | `requests_served` *(disabled by default)* | Total valid HTTP key responses served since startup, with `last_served_at`. |

## Actions and examples

Verify that your public endpoint responds cleanly through your reverse proxy or tunnel:

```bash
curl -i https://your-home-assistant-domain.example/.well-known/appspecific/com.tesla.3p.public-key.pem
```

Verify the local SHA-256 fingerprint against `sensor.tesla_public_key_server_key_fingerprint`:

```bash
openssl pkey -pubin -in config/tesla_public_key.pem -outform der | sha256sum
```

## Data updates

- A background coordinator verifies the key file every `5 minutes` (300 seconds) asynchronously off the event loop and logs outages once on failure and once on recovery.
- Every incoming `GET` request to `/.well-known/appspecific/com.tesla.3p.public-key.pem` also refreshes the snapshot immediately so rotated keys take effect without delay.

## Known limitations

- Tesla Fleet API registration requires your Home Assistant domain to be reachable over HTTPS on port 443 with a valid public TLS certificate (for example via a reverse proxy or Cloudflare tunnel forwarding `/.well-known/appspecific/com.tesla.3p.public-key.pem` to Home Assistant).
- Only one instance of the integration can be configured because Home Assistant exposes a single well-known URL path.
- Key files larger than `16 KB` are rejected to protect memory usage on the unauthenticated endpoint.

## Troubleshooting

- **HTTP 404 on endpoint**: Verify that the integration is enabled and loaded, and that `binary_sensor.tesla_public_key_server_server_status` reports `Connected`.
- **File not found or invalid path**: Confirm the configured path is relative to your Home Assistant `config/` directory and does not traverse outside it.
- **Private key rejected**: Export the public key from your private key (`openssl ec -in private-key.pem -pubout -out tesla_public_key.pem`) and point the integration to the public key file only.
- **Download diagnostics**: Open **Settings -> Devices & services -> Tesla Public Key Server** (three-dot menu -> **Download diagnostics**) to inspect current validation status, SHA-256 fingerprint, and served request statistics.

## Removal

1. Go to **Settings -> Devices & services -> Tesla Public Key Server** and delete the entry.
2. Uninstall the integration in HACS (or delete `/config/custom_components/tesla_public_key/`) and restart Home Assistant.

## License

Licensed under the [MIT License](LICENSE).
