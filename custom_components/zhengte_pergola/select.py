"""Entite select pour les scenes lumineuses de la pergola.

Le format binaire de dreamlight_scene_mode n'est pas documente
publiquement - les scenes disponibles ici sont celles que l'utilisateur a
capturees lui-meme (voir options de l'integration) en selectionnant chaque
scene dans l'app Mirador et en relevant la valeur brute renvoyee par le
device.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.components.select import SelectEntity

from .const import (
    CONF_DEVICE_ID,
    CONF_SCENES,
    DOMAIN,
    DP_SCENE_MODE,
    DP_WORK_MODE,
)
from .coordinator import PergolaCoordinator

_LOGGER = logging.getLogger(__name__)

NO_SCENE_OPTION = "Aucune (mode couleur)"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: PergolaCoordinator = hass.data[DOMAIN][entry.entry_id]
    scenes: dict[str, str] = entry.options.get(CONF_SCENES, {})
    async_add_entities([PergolaSceneSelect(coordinator, entry, scenes)])


class PergolaSceneSelect(CoordinatorEntity[PergolaCoordinator], SelectEntity):
    """Selection d'une scene lumineuse parmi celles capturees par l'utilisateur.

    Choisir "Aucune (mode couleur)" repasse simplement work_mode sur
    "colour", ce qui rend la main a l'entite light (hs_color/brightness).
    """

    _attr_has_entity_name = True
    _attr_name = "Scène éclairage"

    def __init__(
        self,
        coordinator: PergolaCoordinator,
        entry: ConfigEntry,
        scenes: dict[str, str],
    ) -> None:
        super().__init__(coordinator)
        self._scenes = scenes
        device_id = entry.data[CONF_DEVICE_ID]
        self._attr_unique_id = f"{device_id}_scene_select"
        self._attr_device_info = {"identifiers": {(DOMAIN, device_id)}}
        self._attr_options = [NO_SCENE_OPTION, *scenes.keys()]

    @property
    def current_option(self) -> str | None:
        work_mode = self.coordinator.data.get(DP_WORK_MODE)
        if work_mode != "scene":
            return NO_SCENE_OPTION
        # On ne peut pas retrouver le NOM de la scene active a partir de la
        # valeur brute renvoyee par le device (pas de mapping inverse
        # fiable) - on affiche juste qu'une scene est active sans preciser
        # laquelle si elle ne correspond a aucune entree connue.
        return None

    async def async_select_option(self, option: str) -> None:
        if option == NO_SCENE_OPTION:
            await self.hass.async_add_executor_job(
                self.coordinator.api.send_property, DP_WORK_MODE, "colour"
            )
        else:
            raw_value = self._scenes.get(option)
            if raw_value is None:
                _LOGGER.error("Scene inconnue: %s", option)
                return
            await self.hass.async_add_executor_job(
                self.coordinator.api.send_property, DP_WORK_MODE, "scene"
            )
            await self.hass.async_add_executor_job(
                self.coordinator.api.send_property, DP_SCENE_MODE, raw_value
            )
        await self.coordinator.async_request_refresh()
