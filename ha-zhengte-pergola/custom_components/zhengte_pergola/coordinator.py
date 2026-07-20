"""Coordinator pour le polling du statut de la pergola."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import PergolaApi, PergolaApiError
from .const import DEFAULT_SCAN_INTERVAL_SECONDS, DOMAIN

_LOGGER = logging.getLogger(__name__)


class PergolaCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Interroge periodiquement le cloud Tuya pour l'etat de la pergola."""

    def __init__(self, hass: HomeAssistant, api: PergolaApi) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL_SECONDS),
        )
        self.api = api

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.hass.async_add_executor_job(self.api.get_status)
        except PergolaApiError as err:
            raise UpdateFailed(f"Erreur de lecture du statut pergola: {err}") from err
