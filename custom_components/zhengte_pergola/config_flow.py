"""Config flow pour Zhengte/Mirador Pergola."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .api import PergolaApi, PergolaApiError
from .const import (
    CONF_ACCESS_ID,
    CONF_ACCESS_SECRET,
    CONF_DEVICE_ID,
    CONF_REGION,
    CONF_UID,
    DOMAIN,
    REGION_ENDPOINTS,
)

_LOGGER = logging.getLogger(__name__)

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_ACCESS_ID): str,
        vol.Required(CONF_ACCESS_SECRET): str,
        vol.Required(CONF_REGION, default="eu"): vol.In(list(REGION_ENDPOINTS)),
        vol.Required(CONF_UID): str,
    }
)


def _connect_and_list_devices(
    endpoint: str, access_id: str, access_secret: str, uid: str
) -> list[dict[str, Any]]:
    """Appel synchrone: connexion + liste des appareils. A executer dans
    un executor (jamais depuis une coroutine)."""
    api = PergolaApi(endpoint, access_id, access_secret, device_id="")
    api.connect()
    return api.list_devices(uid)


class ZhengtePergolaConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Gere la configuration de l'integration via l'UI, en deux etapes:
    identifiants Tuya puis selection de l'appareil dans une liste."""

    VERSION = 1

    def __init__(self) -> None:
        self._credentials: dict[str, Any] = {}
        self._devices: list[dict[str, Any]] = []

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            endpoint = REGION_ENDPOINTS[user_input[CONF_REGION]]
            try:
                devices = await self.hass.async_add_executor_job(
                    _connect_and_list_devices,
                    endpoint,
                    user_input[CONF_ACCESS_ID],
                    user_input[CONF_ACCESS_SECRET],
                    user_input[CONF_UID],
                )
            except PergolaApiError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Erreur inattendue lors du test de connexion")
                errors["base"] = "unknown"
            else:
                if not devices:
                    errors["base"] = "no_devices"
                else:
                    self._credentials = user_input
                    self._devices = devices
                    return await self.async_step_choose_device()

        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_SCHEMA, errors=errors
        )

    async def async_step_choose_device(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            device_id = user_input[CONF_DEVICE_ID]
            await self.async_set_unique_id(device_id)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title="Pergola",
                data={**self._credentials, CONF_DEVICE_ID: device_id},
            )

        options = [
            SelectOptionDict(
                value=device["id"],
                label=(
                    f"{device.get('name', device['id'])} "
                    f"({device.get('category', '?')}) "
                    f"{'' if device.get('online') else '- OFFLINE'}"
                ).strip(),
            )
            for device in self._devices
        ]

        return self.async_show_form(
            step_id="choose_device",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_DEVICE_ID): SelectSelector(
                        SelectSelectorConfig(
                            options=options, mode=SelectSelectorMode.DROPDOWN
                        )
                    )
                }
            ),
            errors=errors,
        )
