"""Entite light pour l'eclairage de la pergola.

Couleur/luminosite pilotees via colour_data (12 caracteres hex, HHHH SSSS
VVVV). Scenes (dreamlight_scene_mode) exposees via le mecanisme "effect"
standard de Home Assistant.

Point important: quand une scene est active (work_mode == "scene"), changer
la luminosite ou la couleur n'a pas de sens pour le device (c'est l'animation
qui pilote la LED, pas colour_data). Des qu'on demande un changement de
luminosite/couleur manuel, on bascule donc automatiquement work_mode sur
"colour" pour annuler la scene en cours - HA n'a pas de moyen propre de
"griser" un slider de luminosite conditionnellement, donc ce comportement
(annulation implicite de la scene) est la solution la plus naturelle.
"""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    COLOUR_HUE_MAX,
    COLOUR_SATURATION_MAX,
    COLOUR_VALUE_MAX,
    CONF_DEVICE_ID,
    DOMAIN,
    DP_COLOUR_DATA,
    DP_SWITCH_LED,
    DP_WORK_MODE,
    DP_SCENE_MODE,
    SCENES,
)
from .coordinator import PergolaCoordinator

_LOGGER = logging.getLogger(__name__)

# Valeur inversee {raw_scene_value: name} pour retrouver le nom de la scene
# active a partir de la valeur brute lue sur le device.
_SCENES_BY_VALUE = {v: k for k, v in SCENES.items()}


def _parse_colour_data(colour_data: str | None) -> tuple[int, int, int]:
    """Retourne (H, S, V), chacun 0-1000. Valeurs par defaut si absent."""
    if not colour_data or len(colour_data) < 12:
        return 0, COLOUR_SATURATION_MAX, COLOUR_VALUE_MAX
    try:
        h = int(colour_data[0:4], 16)
        s = int(colour_data[4:8], 16)
        v = int(colour_data[8:12], 16)
        return h, s, v
    except ValueError:
        return 0, COLOUR_SATURATION_MAX, COLOUR_VALUE_MAX


def _build_colour_data(h: int, s: int, v: int) -> str:
    h = max(0, min(COLOUR_HUE_MAX, h))
    s = max(0, min(COLOUR_SATURATION_MAX, s))
    v = max(0, min(COLOUR_VALUE_MAX, v))
    return f"{h:04x}{s:04x}{v:04x}"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: PergolaCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([PergolaLight(coordinator, entry)])


class PergolaLight(CoordinatorEntity[PergolaCoordinator], LightEntity):
    _attr_has_entity_name = True
    _attr_name = "Eclairage"
    _attr_supported_color_modes = {ColorMode.HS}
    _attr_color_mode = ColorMode.HS

    def __init__(self, coordinator: PergolaCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        device_id = entry.data[CONF_DEVICE_ID]
        self._attr_unique_id = f"{device_id}_light"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, device_id)},
        }
        self._attr_effect_list = list(SCENES.keys())

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.get(DP_SWITCH_LED)

    @property
    def hs_color(self) -> tuple[float, float] | None:
        h, s, _ = _parse_colour_data(self.coordinator.data.get(DP_COLOUR_DATA))
        # HA attend H en 0-360 et S en 0-100 pour hs_color, quel que soit
        # l'echelle native du device (confirmee 0-1000 pour les deux ici).
        return (h / COLOUR_HUE_MAX * 360, s / COLOUR_SATURATION_MAX * 100)

    @property
    def brightness(self) -> int | None:
        _, _, v = _parse_colour_data(self.coordinator.data.get(DP_COLOUR_DATA))
        return round(v / COLOUR_VALUE_MAX * 255)

    @property
    def effect(self) -> str | None:
        if self.coordinator.data.get(DP_WORK_MODE) != "scene":
            return None
        return _SCENES_BY_VALUE.get(self.coordinator.data.get(DP_SCENE_MODE))

    async def async_turn_on(self, **kwargs: Any) -> None:
        properties: dict[str, Any] = {DP_SWITCH_LED: True}

        if "effect" in kwargs:
            effect_name = kwargs["effect"]
            raw = SCENES.get(effect_name)
            if raw is not None:
                properties[DP_WORK_MODE] = "scene"
                properties[DP_SCENE_MODE] = raw
        elif "hs_color" in kwargs or "brightness" in kwargs:
            # Demande de couleur/luminosite manuelle: on annule une scene
            # eventuellement active en repassant en mode colour, et on
            # reconstruit colour_data en ne changeant que ce qui est demande.
            current_h, current_s, current_v = _parse_colour_data(
                self.coordinator.data.get(DP_COLOUR_DATA)
            )
            if "hs_color" in kwargs:
                hue, sat = kwargs["hs_color"]
                current_h = round(hue / 360 * COLOUR_HUE_MAX)
                current_s = round(sat / 100 * COLOUR_SATURATION_MAX)
            if "brightness" in kwargs:
                current_v = round(kwargs["brightness"] / 255 * COLOUR_VALUE_MAX)

            properties[DP_WORK_MODE] = "colour"
            properties[DP_COLOUR_DATA] = _build_colour_data(
                current_h, current_s, current_v
            )

        await self.hass.async_add_executor_job(
            self.coordinator.api.send_properties, properties
        )

        # Retour instantane dans HA, sans attendre le prochain polling cloud.
        self.coordinator.apply_optimistic_update(properties)
        self.coordinator.schedule_delayed_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.hass.async_add_executor_job(
            self.coordinator.api.send_property, DP_SWITCH_LED, False
        )
        self.coordinator.apply_optimistic_update({DP_SWITCH_LED: False})
        self.coordinator.schedule_delayed_refresh()
