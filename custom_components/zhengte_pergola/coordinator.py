"""Coordinator pour le polling du statut de la pergola."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import PergolaApi, PergolaApiError
from .const import DEFAULT_SCAN_INTERVAL_SECONDS, DOMAIN

_LOGGER = logging.getLogger(__name__)

# Delai avant de reinterroger le cloud apres une commande - le moteur des
# lames ou la LED mettent un instant a reellement changer d'etat cote
# device, interroger tout de suite renverrait souvent encore l'ancienne
# valeur. Ce delai laisse le temps a l'action physique de se refleter.
POST_COMMAND_REFRESH_DELAY_SECONDS = 3.0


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

    def apply_optimistic_update(self, patch: dict[str, Any]) -> None:
        """Met a jour immediatement les entites avec la valeur qu'on vient
        de commander, sans attendre le prochain polling cloud - donne un
        retour instantane dans l'UI HA. A appeler juste apres avoir envoye
        une commande qui a reussi."""
        current = self.data or {}
        self.async_set_updated_data({**current, **patch})

    def schedule_delayed_refresh(
        self, delay: float = POST_COMMAND_REFRESH_DELAY_SECONDS
    ) -> None:
        """Planifie une reconciliation avec l'etat reel du cloud une fois
        que le moteur/la LED a eu le temps de reagir a la commande."""

        async def _refresh(_now: Any) -> None:
            await self.async_request_refresh()

        async_call_later(self.hass, delay, _refresh)
