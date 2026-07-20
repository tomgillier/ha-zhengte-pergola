"""Entite cover pour les lames de la pergola."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.cover import (
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    ANGLE_MAX,
    ANGLE_STEP,
    CONF_DEVICE_ID,
    DOMAIN,
    DP_ANGLE_ADJUST_ALL,
    DP_ANGLE_STATE_1,
    DP_ANGLE_STATE_2,
    DP_WORK_STATE,
)
from .coordinator import PergolaCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: PergolaCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([PergolaCover(coordinator, entry)])


class PergolaCover(CoordinatorEntity[PergolaCoordinator], CoverEntity):
    """Lames de la pergola, pilotees en position via angle_adjust_all.

    Pas de support "stop" en cours de course: le device n'expose que
    reset/stop_reset qui concernent la calibration moteur, pas un arret
    a mi-parcours - confirme absent du Things Data Model du fabricant.
    """

    _attr_has_entity_name = True
    _attr_name = "Lames"
    _attr_device_class = CoverDeviceClass.SHUTTER
    _attr_supported_features = (
        CoverEntityFeature.OPEN
        | CoverEntityFeature.CLOSE
        | CoverEntityFeature.SET_POSITION
    )

    def __init__(self, coordinator: PergolaCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        device_id = entry.data[CONF_DEVICE_ID]
        self._attr_unique_id = f"{device_id}_cover"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, device_id)},
            "name": "Pergola",
            "manufacturer": "Zhengte (Hesperide / Mirador)",
            "model": "EVORA (ou compatible)",
        }

    @property
    def current_cover_position(self) -> int | None:
        angle = self.coordinator.data.get(DP_ANGLE_STATE_1)
        if angle is None:
            return None
        return round(angle / ANGLE_MAX * 100)

    @property
    def is_closed(self) -> bool | None:
        position = self.current_cover_position
        if position is None:
            return None
        return position <= 0

    @property
    def is_opening(self) -> bool | None:
        return self.coordinator.data.get(DP_WORK_STATE) == "opening"

    @property
    def is_closing(self) -> bool | None:
        return self.coordinator.data.get(DP_WORK_STATE) == "closing"

    async def async_set_cover_position(self, **kwargs: Any) -> None:
        position = kwargs["position"]
        angle = round(position / 100 * ANGLE_MAX / ANGLE_STEP) * ANGLE_STEP
        angle = max(0, min(ANGLE_MAX, angle))

        current_angle = self.coordinator.data.get(DP_ANGLE_STATE_1, 0) or 0
        direction = "opening" if angle > current_angle else "closing"

        await self.hass.async_add_executor_job(
            self.coordinator.api.send_property, DP_ANGLE_ADJUST_ALL, angle
        )

        # Retour instantane dans HA: on suppose que la commande va aboutir
        # a l'angle demande, sans attendre le prochain polling cloud.
        self.coordinator.apply_optimistic_update(
            {
                DP_ANGLE_STATE_1: angle,
                DP_ANGLE_STATE_2: angle,
                DP_WORK_STATE: direction,
            }
        )
        # Reconciliation avec l'etat reel une fois le moteur arrive en
        # position (l'angle optimiste ci-dessus peut differer legerement
        # de la position finale reelle si le pas de 5 a arrondi differemment
        # cote firmware).
        self.coordinator.schedule_delayed_refresh()

    async def async_open_cover(self, **kwargs: Any) -> None:
        await self.async_set_cover_position(position=100)

    async def async_close_cover(self, **kwargs: Any) -> None:
        await self.async_set_cover_position(position=0)
