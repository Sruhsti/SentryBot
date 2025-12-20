# SentryBot: Automated Infrastructure Monitor

A Python-based infrastructure monitoring tool designed to check website health (HTTP status) and SSL certificate validity. This project demonstrates core Python skills, containerization with RHEL UBI, and CI/CD automation.

## Project Structure

```text
SentryBot/
├── .github/workflows/ci-pipeline.yml   # CI/CD: Lint, Test, Build
├── src/
│   ├── monitor.py                      # Core OOP Logic (SiteMonitor class)
│   ├── config.py                       # Configuration loading (File + CLI)
│   └── utils.py                        # Regex & helper functions
├── tests/
│   └── test_monitor.py                 # Unit tests (pytest + mocking)
├── reports/                            # Generated run reports (JSON)
├── config.yaml                         # Sample Configuration
├── Dockerfile                          # Containerization (Red Hat UBI)
├── requirements.txt                    # Dependencies
└── README.md                           # Documentation
```

## Features

- **Site Monitoring**: Checks HTTP connectivity and status codes against expected values.
- **SSL Validation**: Parses SSL certificates using Regex and calculates days until expiration.
- **Alerting**: Logs critical errors (Unexpected status, connection failures) and SSL warnings.
- **Reporting**: Generates JSON reports after each run in `reports/`.
    - `last_run.json`: The result of the most recent check.
    - `YYYY-MM-DDTHH-MM-SSZ.json`: Historical record of each run.
- **Flexible Configuration**: Supports `config.yaml`, `config.json`, CLI arguments, and Environment Variables.
- **Continuous Monitoring**: Can run in a loop with a specified interval.

## How to Run

### 1. Local Python

**Installation:**
```bash
pip install -r requirements.txt
```

**Running with Config File:**
```bash
python src/monitor.py --config config.yaml
```

**Running with CLI Flags:**
```bash
# Override config interval
python src/monitor.py --config config.yaml --interval 30

# Run without config file (uses TARGET_URLS env var or defaults)
export TARGET_URLS="google.com,github.com"
python src/monitor.py --interval 60
```

### 2. Docker (RHEL UBI)

```bash
# Build the image
docker build -t sentrybot .

# Run with Volume Mounts for Config and Reports
docker run \
  -v $(pwd)/config.yaml:/app/config.yaml \
  -v $(pwd)/reports:/app/reports \
  sentrybot python src/monitor.py --config /app/config.yaml
```

### 3. Testing

```bash
# Run unit tests
export PYTHONPATH=$PYTHONPATH:$(pwd)
pytest
```

## Configuration Format (config.yaml)

```yaml
targets:
  - url: "google.com"
    expected_status: 200
    ssl_min_days: 30
  - url: "https://github.com"
    expected_status: 200

interval_seconds: 60
request_timeout: 10
```

## Report Example (JSON)

```json
{
  "run_at": "2025-01-22T14:00:00Z",
  "targets_checked": 3,
  "failures": [
    {
      "url": "https://example.com",
      "reason": "HTTP 500"
    }
  ]
}
```

## Skills Demonstrated

- **Python**: OOP (`SiteMonitor`), Regex (SSL parsing), Argparse (CLI), File I/O (JSON/YAML).
- **Infrastructure**: Docker, Red Hat Enterprise Linux (UBI Base Image).
- **Automation**: GitHub Actions (CI), `pytest`.
