"""Coordinator pour le polling du statut de la pergola, avec gestion de
file d'attente (debounce) et anti-rollback pour les commandes."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any, Callable

from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import PergolaApi, PergolaApiError
from .const import DEFAULT_SCAN_INTERVAL_SECONDS, DOMAIN

_LOGGER = logging.getLogger(__name__)

# Delai avant de reinterroger le cloud apres une commande - le moteur des
# lames ou la LED mettent un instant a reellement changer d'etat cote
# device, interroger tout de suite renverrait souvent encore l'ancienne
# valeur. Mesure empiriquement a environ 10s sur ce device (probablement
# du a la latence de la connexion cellulaire/SIM cote pergola, plus lente
# qu'un device WiFi local classique) - marge de securite incluse.
POST_COMMAND_REFRESH_DELAY_SECONDS = 12.0

# Delai de regroupement (debounce) avant d'envoyer reellement une commande
# au cloud - evite de spammer l'API si l'utilisateur drag un slider ou un
# color-picker (qui declenche potentiellement plusieurs appels rapides), et
# garantit qu'un seul envoi (le dernier demande) part reellement.
DEBOUNCE_SECONDS = 0.6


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
        self._pending_properties: dict[str, Any] = {}
        self._debounce_cancel: Callable[[], None] | None = None
        self._refresh_cancel: Callable[[], None] | None = None

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.hass.async_add_executor_job(self.api.get_status)
        except PergolaApiError as err:
            raise UpdateFailed(f"Erreur de lecture du statut pergola: {err}") from err

    def apply_optimistic_update(self, patch: dict[str, Any]) -> None:
        """Met a jour immediatement les entites avec la valeur qu'on vient
        de commander, sans attendre le prochain polling cloud."""
        current = self.data or {}
        self.async_set_updated_data({**current, **patch})

    def queue_command(
        self, properties: dict[str, Any], debounce: float = DEBOUNCE_SECONDS
    ) -> None:
        """Fusionne les proprietes demandees, applique un retour optimiste
        immediat dans l'UI, et n'envoie REELLEMENT la commande au cloud
        qu'apres un court delai sans nouvelle demande. Si une nouvelle
        commande arrive avant l'envoi, elle remplace/complete la precedente
        au lieu de partir en plus - un seul appel reseau part au final,
        avec les toutes dernieres valeurs demandees."""
        self._pending_properties.update(properties)
        self.apply_optimistic_update(self._pending_properties)

        if self._debounce_cancel is not None:
            self._debounce_cancel()

        async def _flush(_now: Any) -> None:
            self._debounce_cancel = None
            pending = self._pending_properties
            self._pending_properties = {}
            try:
                await self.hass.async_add_executor_job(
                    self.api.send_properties, pending
                )
            except PergolaApiError:
                _LOGGER.exception("Echec de l'envoi d'une commande pergola")
                await self.async_request_refresh()
                return
            self.schedule_delayed_refresh()

        self._debounce_cancel = async_call_later(self.hass, debounce, _flush)

    def schedule_delayed_refresh(
        self, delay: float = POST_COMMAND_REFRESH_DELAY_SECONDS
    ) -> None:
        """Planifie une reconciliation avec l'etat reel du cloud. Annule
        tout refresh differe deja en attente pour eviter qu'un ancien
        refresh (base sur une commande precedente) n'ecrase l'etat
        optimiste d'une commande plus recente - c'est ce qui causait
        l'effet de "rollback" observe."""
        if self._refresh_cancel is not None:
            self._refresh_cancel()

        async def _refresh(_now: Any) -> None:
            self._refresh_cancel = None
            await self.async_request_refresh()

        self._refresh_cancel = async_call_later(self.hass, delay, _refresh)
