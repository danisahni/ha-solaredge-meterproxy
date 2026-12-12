"""Repair issues: app too old, app unreachable, meter not polled, energy counter dropped."""

from __future__ import annotations

import time

from awesomeversion import AwesomeVersion, AwesomeVersionException
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.storage import Store

from .const import DOMAIN, ENERGY_DROP_TOLERANCE_KWH, ISSUE_APP_UNREACHABLE_S, ISSUE_NO_POLL_S, MIN_APP_VERSION


def check_app_version(hass: HomeAssistant, version: str | None) -> None:
    """Repair issue while the app is older than this integration needs."""
    try:
        too_old = version is not None and AwesomeVersion(version) < AwesomeVersion(MIN_APP_VERSION)
    except AwesomeVersionException:
        too_old = False
    if too_old:
        ir.async_create_issue(hass, DOMAIN, "app_outdated", is_fixable=False, is_persistent=False,
                              severity=ir.IssueSeverity.ERROR, translation_key="app_outdated",
                              translation_placeholders={"version": str(version), "min_version": MIN_APP_VERSION})
    else:
        ir.async_delete_issue(hass, DOMAIN, "app_outdated")


class IssueTracker:
    """Turns longer outages into repair issues (and removes them when they are over)."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self.hass = hass
        self.entry_id = entry_id
        self._unreachable_since: float | None = None
        self._no_poll_since: dict[str, float] = {}
        self._open: set[str] = set()

    def _set(self, issue_id: str, active: bool, translation_key: str, placeholders: dict[str, str]) -> None:
        if active and issue_id not in self._open:
            ir.async_create_issue(self.hass, DOMAIN, issue_id, is_fixable=False, is_persistent=False,
                                  severity=ir.IssueSeverity.ERROR, translation_key=translation_key,
                                  translation_placeholders=placeholders)
            self._open.add(issue_id)
        elif not active and issue_id in self._open:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            self._open.discard(issue_id)

    def app_unreachable(self, error: str, now: float | None = None) -> None:
        now = now or time.time()
        self._unreachable_since = self._unreachable_since or now
        self._set(f"app_unreachable_{self.entry_id}", now - self._unreachable_since >= ISSUE_APP_UNREACHABLE_S,
                  "app_unreachable", {"error": error, "minutes": str(ISSUE_APP_UNREACHABLE_S // 60)})

    def app_status(self, status: dict, names: dict[str, str], now: float | None = None) -> None:
        now = now or time.time()
        self._unreachable_since = None
        self._set(f"app_unreachable_{self.entry_id}", False, "app_unreachable", {})
        meters = status.get("meters") or {}
        for meter_id, name in names.items():
            m = meters.get(meter_id) or {}
            if m.get("status") == "no_poll":
                self._no_poll_since.setdefault(meter_id, now)
            else:
                self._no_poll_since.pop(meter_id, None)
            since = self._no_poll_since.get(meter_id)
            self._set(f"no_poll_{meter_id}", since is not None and now - since >= ISSUE_NO_POLL_S, "meter_not_polled",
                      {"meter": name, "minutes": str(ISSUE_NO_POLL_S // 60),
                       "port": str(m.get("port", "")), "address": str(m.get("address", ""))})

    def clear(self) -> None:
        for issue_id in list(self._open):
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
        self._open.clear()


class EnergyGuard:
    """Repair issue when a meter's energy counter goes backwards.

    The inverter treats the counter as the meter's lifetime value; a drop
    (e.g. the app lost its data) shows up there as a jump. The app prevents
    drops while it runs; this catches what happens outside it. The last seen
    values are stored, so it also works across Home Assistant restarts.
    """

    SAVE_DELAY_S = 60

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self.hass = hass
        self._store: Store[dict[str, float]] = Store(hass, 1, f"{DOMAIN}.{entry_id}.energy")
        self.last: dict[str, float] = {}

    async def async_load(self) -> None:
        self.last = await self._store.async_load() or {}

    async def async_remove(self) -> None:
        await self._store.async_remove()

    def check(self, status: dict, names: dict[str, str]) -> None:
        meters = status.get("meters") or {}
        changed = False
        for meter_id in [m for m in self.last if m not in names]:
            del self.last[meter_id]
            changed = True
        for meter_id, name in names.items():
            energy = (meters.get(meter_id) or {}).get("energy_kwh")
            if not isinstance(energy, int | float):
                continue
            before = self.last.get(meter_id)
            dropped = before is not None and energy < before - ENERGY_DROP_TOLERANCE_KWH
            if dropped:
                ir.async_create_issue(self.hass, DOMAIN, f"energy_decreased_{meter_id}", is_fixable=False,
                                      is_persistent=True, severity=ir.IssueSeverity.ERROR,
                                      translation_key="energy_decreased",
                                      translation_placeholders={"meter": name, "before": f"{before:.3f}",
                                                                "now": f"{energy:.3f}"})
            # keep the highest value: small dips within the tolerance must not add up unseen
            if before is None or energy > before or dropped:
                self.last[meter_id] = float(energy)
                changed = True
        if changed:
            self._store.async_delay_save(lambda: self.last, self.SAVE_DELAY_S)
