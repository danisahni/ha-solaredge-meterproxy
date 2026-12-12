# Changelog

## 0.2.1

- **Repair issue when a meter's energy counter goes backwards** (e.g. the app
  lost its data). The SolarEdge inverter reads the counter as the meter's
  lifetime value, so a drop shows up there as a jump. The last values are
  stored, so a drop is also found after a Home Assistant restart.
- Status icons per state (e.g. a moon for `idle`), translated error messages
- Development: `sh scripts/test-docker.sh` runs the integration tests in Docker

## 0.2.0

- **Change connection:** *⋮ → Reconfigure* on the integration changes host,
  port or token (e.g. after the app was reinstalled) – meters are kept
- **Reinstalled app found:** when the app is discovered with a new token while
  the integration is already set up, it offers to move the existing setup and
  its meters to the new app instead of a second setup
- **Repairs:** issues when the app is not reachable for 5 minutes, a meter is
  not polled by the inverter for 10 minutes, or the app is too old
- **Diagnostics:** *Download diagnostics* with configuration and live status
  (token redacted)
- New status `idle` (app 0.2.0): source asleep after ~0 W, e.g. at night
- Manual setup: no misleading default host; host and port are in the app log

## 0.1.1

- The app moved to its own repository:
  [danisahni/ha-solaredge-meterproxy-app](https://github.com/danisahni/ha-solaredge-meterproxy-app).
  This repository now only contains the integration, so it can be listed in
  the Home Assistant Marketplace. If you added this repository as an app
  repository, remove it and add the new one (see the README).
- Integration icon (`brand/icon.png`)
- Marketplace categories in `manifest.json`

## 0.1.0

First public release (app + integration in one repository).
