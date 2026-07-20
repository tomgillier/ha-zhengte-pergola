"""Integration Zhengte/Mirador Pergola (Tuya Cloud) pour Home Assistant."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .api import PergolaApi, PergolaApiError
from .const import (
    CONF_ACCESS_ID,
    CONF_ACCESS_SECRET,
    CONF_DEVICE_ID,
    CONF_REGION,
    DOMAIN,
    REGION_ENDPOINTS,
)
from .coordinator import PergolaCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[str] = ["cover", "light", "select"]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Initialise l'integration a partir d'une config entry."""
    api = PergolaApi(
        REGION_ENDPOINTS[entry.data[CONF_REGION]],
        entry.data[CONF_ACCESS_ID],
        entry.data[CONF_ACCESS_SECRET],
        entry.data[CONF_DEVICE_ID],
    )

    try:
        await hass.async_add_executor_job(api.connect)
    except PergolaApiError as err:
        raise ConfigEntryNotReady(
            f"Impossible de se connecter au cloud Tuya: {err}"
        ) from err

    coordinator = PergolaCoordinator(hass, api)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Recharge l'integration quand les options (liste des scenes) changent,
    pour que l'entite select reflete la nouvelle liste."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Decharge une config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok
