"""Config flow pour Zhengte/Mirador Pergola."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult

from .api import PergolaApi, PergolaApiError
from .const import (
    CONF_ACCESS_ID,
    CONF_ACCESS_SECRET,
    CONF_DEVICE_ID,
    CONF_REGION,
    DOMAIN,
    REGION_ENDPOINTS,
)

_LOGGER = logging.getLogger(__name__)

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_ACCESS_ID): str,
        vol.Required(CONF_ACCESS_SECRET): str,
        vol.Required(CONF_REGION, default="eu"): vol.In(list(REGION_ENDPOINTS)),
        vol.Required(CONF_DEVICE_ID): str,
    }
)


def _test_connection(
    endpoint: str, access_id: str, access_secret: str, device_id: str
) -> None:
    """Appel synchrone de validation, a executer dans un executor."""
    api = PergolaApi(endpoint, access_id, access_secret, device_id)
    api.connect()
    api.get_status()


class ZhengtePergolaConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Gere la configuration de l'integration via l'UI."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            endpoint = REGION_ENDPOINTS[user_input[CONF_REGION]]
            try:
                await self.hass.async_add_executor_job(
                    _test_connection,
                    endpoint,
                    user_input[CONF_ACCESS_ID],
                    user_input[CONF_ACCESS_SECRET],
                    user_input[CONF_DEVICE_ID],
                )
            except PergolaApiError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Erreur inattendue lors du test de connexion")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(user_input[CONF_DEVICE_ID])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="Pergola", data=user_input
                )

        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_SCHEMA, errors=errors
        )
