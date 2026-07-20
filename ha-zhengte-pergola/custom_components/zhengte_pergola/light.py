"""Entite light pour l'eclairage de la pergola."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    COLOUR_FIXED_HUE,
    COLOUR_FIXED_SATURATION,
    COLOUR_VALUE_MAX,
    CONF_DEVICE_ID,
    DOMAIN,
    DP_COLOUR_DATA,
    DP_SWITCH_LED,
)
from .coordinator import PergolaCoordinator

_LOGGER = logging.getLogger(__name__)


def _build_colour_data(value_0_1000: int) -> str:
    """Construit la chaine colour_data (HHHH SSSS VVVV) en figeant H et S
    a des valeurs neutres - confirme sans effet visuel sur ce modele de
    LED, seul V (luminosite) est fonctionnel."""
    value = max(0, min(COLOUR_VALUE_MAX, round(value_0_1000 / 10) * 10))
    return f"{COLOUR_FIXED_HUE:04x}{COLOUR_FIXED_SATURATION:04x}{value:04x}"


def _extract_value(colour_data: str | None) -> int:
    """Extrait le bloc V (positions 9-12) de colour_data."""
    if not colour_data or len(colour_data) < 12:
        return 0
    try:
        return int(colour_data[8:12], 16)
    except ValueError:
        return 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: PergolaCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([PergolaLight(coordinator, entry)])


class PergolaLight(CoordinatorEntity[PergolaCoordinator], LightEntity):
    """Eclairage integre a la pergola.

    bright_value (DP standard Tuya) est CONFIRME INERTE sur ce device -
    la luminosite reelle passe exclusivement par le bloc V de colour_data.
    Le bloc H (teinte) est confirme sans effet visuel (LED mono-couleur
    reutilisant le template DP generique RGB de Tuya).
    """

    _attr_has_entity_name = True
    _attr_name = "Eclairage"
    _attr_color_mode = ColorMode.BRIGHTNESS
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}

    def __init__(self, coordinator: PergolaCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        device_id = entry.data[CONF_DEVICE_ID]
        self._attr_unique_id = f"{device_id}_light"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, device_id)},
        }

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.get(DP_SWITCH_LED)

    @property
    def brightness(self) -> int | None:
        colour_data = self.coordinator.data.get(DP_COLOUR_DATA)
        value = _extract_value(colour_data)
        return round(value / COLOUR_VALUE_MAX * 255)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.hass.async_add_executor_job(
            self.coordinator.api.send_property, DP_SWITCH_LED, True
        )
        if "brightness" in kwargs:
            value = round(kwargs["brightness"] / 255 * COLOUR_VALUE_MAX)
            await self.hass.async_add_executor_job(
                self.coordinator.api.send_property,
                DP_COLOUR_DATA,
                _build_colour_data(value),
            )
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.hass.async_add_executor_job(
            self.coordinator.api.send_property, DP_SWITCH_LED, False
        )
        await self.coordinator.async_request_refresh()
