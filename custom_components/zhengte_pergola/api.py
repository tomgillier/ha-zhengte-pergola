"""Client API pour le cloud Tuya, specifique aux pergolas Zhengte/Mirador.

Toutes les methodes de cette classe sont SYNCHRONES (le SDK tuya-connector-
python ne supporte pas asyncio) - elles doivent systematiquement etre
appelees via hass.async_add_executor_job() depuis le code async de
l'integration, jamais directement depuis une coroutine.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from tuya_connector import TuyaOpenAPI

_LOGGER = logging.getLogger(__name__)


class PergolaApiError(Exception):
    """Erreur generique lors d'un appel a l'API Tuya."""


class PergolaApi:
    """Encapsule les appels Tuya Cloud necessaires au pilotage de la pergola."""

    def __init__(
        self, endpoint: str, access_id: str, access_secret: str, device_id: str
    ) -> None:
        self._openapi = TuyaOpenAPI(endpoint, access_id, access_secret)
        self.device_id = device_id

    def connect(self) -> None:
        """Authentifie le client aupres du cloud Tuya."""
        self._openapi.connect()
        if not self._openapi.is_connect():
            raise PergolaApiError("Echec de connexion au cloud Tuya")

    def get_status(self) -> dict[str, Any]:
        """Recupere les valeurs actuelles de tous les DP (API v2.0 - la seule
        qui fonctionne pour ce device, voir const.py)."""
        resp = self._openapi.get(
            f"/v2.0/cloud/thing/{self.device_id}/shadow/properties"
        )
        if not resp.get("success"):
            raise PergolaApiError(f"Echec de lecture du statut: {resp}")
        return {
            prop["code"]: prop["value"]
            for prop in resp["result"]["properties"]
        }

    def list_devices(self, uid: str) -> list[dict[str, Any]]:
        """Liste les appareils lies au compte app (UID) via l'API v1.0
        standard - fonctionne independamment du fait que le device ait un
        schema Tuya standard ou custom, contrairement au controle."""
        resp = self._openapi.get(f"/v1.0/users/{uid}/devices")
        if not resp.get("success"):
            raise PergolaApiError(f"Echec de la liste des appareils: {resp}")
        return resp.get("result", [])

    def send_property(self, code: str, value: Any) -> None:
        """Envoie une commande via l'API v2.0 Send Property.

        NE PAS utiliser /v1.0/iot-03/devices/{id}/commands ici: cette API
        renvoie systematiquement l'erreur 2008 "command or value not
        support" pour ce device (categorie zigbeecm sans schema standard),
        confirme par test direct."""
        resp = self._openapi.post(
            f"/v2.0/cloud/thing/{self.device_id}/shadow/properties/issue",
            {"properties": json.dumps({code: value})},
        )
        if not resp.get("success"):
            raise PergolaApiError(
                f"Echec de la commande {code}={value}: {resp}"
            )
