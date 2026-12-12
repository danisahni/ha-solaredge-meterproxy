"""Diagnostics download: configuration (token redacted) and the app's live status."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .const import CONF_TOKEN
from .coordinator import MeterProxyConfigEntry, build_app_config

TO_REDACT = {CONF_TOKEN}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: MeterProxyConfigEntry) -> dict[str, Any]:
    data = entry.runtime_data
    return {
        "entry": {"data": async_redact_data(dict(entry.data), TO_REDACT), "options": dict(entry.options)},
        "app_config": build_app_config(entry),
        "app_info": data.info,
        "app_status": data.coordinator.data,
        "last_update_success": data.coordinator.last_update_success,
    }
