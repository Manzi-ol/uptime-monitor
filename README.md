# Uptime Monitor

> Project #38 - [Manzi's 100 GitHub Projects Roadmap](https://github.com/Manzi-ol)

A small watchdog for your own sites. It checks a list of URLs on an interval,
remembers the last state, and posts an alert to a webhook when something goes
down or comes back up.

## Features

- JSON config with any number of targets
- Custom expected status code per target
- Timeout per request
- State file so restarts do not lose history
- Alerts only on transitions (down -> up, up -> down), not on every check
- Slack/Discord-compatible webhook payload
- `--once` mode for cron jobs and CI
- Console table with latency

## Use it

```bash
python monitor.py --config config.json
python monitor.py --config config.json --once
python monitor.py --config config.json --interval 120 --state state.json
```

`config.json`:

```json
{
  "timeout": 10,
  "interval": 60,
  "webhook": "https://hooks.slack.com/services/...",
  "targets": [
    { "name": "GitHub profile", "url": "https://github.com/Manzi-ol", "expected_status": 200 },
    { "name": "Example", "url": "https://example.com", "expected_status": 200 }
  ]
}
```

The webhook is optional. When present, transitions send:

```json
{ "text": "[DOWN] GitHub profile - https://github.com/Manzi-ol (status 503)" }
```

## Test

```bash
python -m unittest -v
```

The tests spin up a local HTTP server that returns 200 on `/ok` and 404 on
`/missing`, then check success detection, failure detection and transition
reporting.

## Layout

| File | Purpose |
|------|---------|
| `monitor.py` | Checks, state, transitions and CLI |
| `config.example.json` | Starting point |
| `test_monitor.py` | Tests |

---

Built by [Manzi](https://github.com/Manzi-ol) - Phase 2: Real Projects.

## Install

```bash
pip install manzi-uptime-monitor
uptime-monitor --help
```

Prebuilt wheels and sdists are attached to every GitHub Release. `publish.yml` ships the package to PyPI via Trusted Publishing (no API token).
