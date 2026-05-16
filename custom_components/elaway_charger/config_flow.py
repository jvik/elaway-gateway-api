"""Config flow for Elaway EV Charger."""
from __future__ import annotations

import logging
from typing import Any
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult

from .const import CONF_CHARGER_API_URL, CONF_CHARGER_START_URL, CONF_CHARGER_STOP_URL, DOMENE

_LOGGER = logging.getLogger(__name__)

class ElawayChargerConfigFlow(config_entries.ConfigFlow, domain=DOMENE):
    """Håndterer config flow for Elaway EV Charger."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Håndterer oppsett fra brukergrensesnittet."""
        if user_input is not None:
            # Rens URL-er for unødvendige mellomrom
            user_input[CONF_CHARGER_API_URL] = user_input[CONF_CHARGER_API_URL].strip()
            user_input[CONF_CHARGER_START_URL] = user_input[CONF_CHARGER_START_URL].strip()
            user_input[CONF_CHARGER_STOP_URL] = user_input[CONF_CHARGER_STOP_URL].strip()

            await self.async_set_unique_id(user_input[CONF_CHARGER_API_URL])
            self._abort_if_unique_id_configured()

            return self.async_create_entry(
                title="Elaway EV Charger",
                data=user_input,
            )

        # Definerer standardverdier (port 4000) i skjemaet
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_CHARGER_API_URL, default="http://10.0.0.186:4000/charger"): str,
                    vol.Required(CONF_CHARGER_START_URL, default="http://10.0.0.186:4000/charger/start"): str,
                    vol.Required(CONF_CHARGER_STOP_URL, default="http://10.0.0.186:4000/charger/stop"): str,
                }
            )
        )
