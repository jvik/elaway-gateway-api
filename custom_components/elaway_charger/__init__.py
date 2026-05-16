"""MQTT integrasjon for Elaway EV Charger i Home Assistant."""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

import aiohttp

from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import CONF_CHARGER_API_URL, CONF_CHARGER_START_URL, CONF_CHARGER_STOP_URL, DOMENE

_LOGGER = logging.getLogger(__name__)

# MQTT Topics
MQTT_TOPIC_SENSOR = "homeassistant/sensor/charger/pricePerKwh"
MQTT_TOPIC_FIXEDFEE = "homeassistant/sensor/charger/markupFixedFeePerKwh"
MQTT_TOPIC_SESSIONENERGY = "homeassistant/sensor/charger/sessionenergy"
MQTT_TOPIC_SESSIONPOWER = "homeassistant/sensor/charger/sessionpower"
MQTT_TOPIC_SESSIONTOTAL = "homeassistant/sensor/charger/totalAmount"
MQTT_TOPIC_TIMESTARTED = "homeassistant/sensor/charger/startedAt"
MQTT_TOPIC_TARIFF = "homeassistant/sensor/charger/tariff"
MQTT_TOPIC_MONTHENERGY = "homeassistant/sensor/charger/monthenergy"
MQTT_TOPIC_BINARY_SENSOR_STATUS = "homeassistant/binary_sensor/charger/available"

MQTT_TOPIC_BUTTON_START = "homeassistant/button/charger/start"
MQTT_TOPIC_BUTTON_STOP = "homeassistant/button/charger/stop"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Setter opp Elaway fra en config entry."""
    charger_api_url = entry.data[CONF_CHARGER_API_URL]
    charger_start_url = entry.data[CONF_CHARGER_START_URL]
    charger_stop_url = entry.data[CONF_CHARGER_STOP_URL]

    charger_manager = ElawayChargerIntegration(
        hass, charger_api_url, charger_start_url, charger_stop_url
    )

    success = await charger_manager.async_setup()
    
    if success:
        hass.data.setdefault(DOMENE, {})
        hass.data[DOMENE][entry.entry_id] = charger_manager
        return True
        
    return False


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Fjerner en Elaway-konfigurasjon."""
    charger_manager: ElawayChargerIntegration = hass.data[DOMENE].get(entry.entry_id)
    if charger_manager:
        await charger_manager.async_unload()
        hass.data[DOMENE].pop(entry.entry_id)
    return True


class ElawayChargerIntegration:
    """Integrasjon for Elaway EV Charger."""
    
    def __init__(self, hass: HomeAssistant, charger_api_url: str, charger_start_url: str, charger_stop_url: str):
        """Initialize the Elaway charger integration."""
        self.hass = hass
        self.charger_api_url = charger_api_url
        self.charger_start_url = charger_start_url
        self.charger_stop_url = charger_stop_url
        self._fetch_task = None
        self._session: aiohttp.ClientSession = None

    async def async_setup(self) -> bool:
        """Set up the integration."""
        try:
            self._session = async_get_clientsession(self.hass)
            await self.publish_discovery()
            
            await mqtt.async_subscribe(self.hass, MQTT_TOPIC_BUTTON_START, self._handle_start_button, 1)
            await mqtt.async_subscribe(self.hass, MQTT_TOPIC_BUTTON_STOP, self._handle_stop_button, 1)
            
            self._fetch_task = asyncio.create_task(self._fetch_loop())
            _LOGGER.info("Elaway charger integration med UI-støtte startet.")
            return True
        except Exception as e:
            _LOGGER.error(f"Failed to set up Elaway charger integration: {e}")
            return False

    async def async_unload(self) -> None:
        """Unload the integration."""
        if self._fetch_task:
            self._fetch_task.cancel()
            try:
                await self._fetch_task
            except asyncio.CancelledError:
                pass

    @callback
    async def _handle_start_button(self, msg) -> None:
        """Handle start button press."""
        _LOGGER.debug("Start button pressed")
        try:
            async with self._session.post(self.charger_start_url) as resp:
                if resp.status == 200:
                    _LOGGER.info("Charger started successfully")
                else:
                    _LOGGER.error(f"Failed to start charger: {resp.status}")
        except Exception as e:
            _LOGGER.error(f"Error starting charger: {e}")

    @callback
    async def _handle_stop_button(self, msg) -> None:
        """Handle stop button press."""
        _LOGGER.debug("Stop button pressed")
        try:
            async with self._session.post(self.charger_stop_url) as resp:
                if resp.status == 200:
                    _LOGGER.info("Charger stopped successfully")
                else:
                    _LOGGER.error(f"Failed to stop charger: {resp.status}")
        except Exception as e:
            _LOGGER.error(f"Error stopping charger: {e}")

    async def publish_discovery(self) -> None:
        """Publish Home Assistant MQTT Discovery configs koblet til felles enhet (UI)."""
        
        # Felles Device-info slik at alt grupperes på ett sted i UI
        device_info = {
            "identifiers": ["elaway_ev_charger_device"],
            "name": "Elaway EV Charger",
            "manufacturer": "Elaway Custom Integration",
            "model": "Smart Charger Station"
        }

        base_configs = {
            "sensor/pricePerKwh": {
                "name": "Price Per kWh",
                "state_topic": f"{MQTT_TOPIC_SENSOR}/state",
                "unit_of_measurement": "NOK/kWh",
                "device_class": "monetary",
                "unique_id": "elaway_price_per_kwh"
            },
            "sensor/fixedfee": {
                "name": "Fixed Fee Per kWh",
                "state_topic": f"{MQTT_TOPIC_FIXEDFEE}/state",
                "unit_of_measurement": "NOK/kWh",
                "device_class": "monetary",
                "unique_id": "elaway_fixed_fee"
            },
            "sensor/sessionenergy": {
                "name": "Current Session Energy",
                "state_topic": f"{MQTT_TOPIC_SESSIONENERGY}/state",
                "unit_of_measurement": "kWh",
                "device_class": "energy",
                "state_class": "total",
                "unique_id": "elaway_session_energy"
            },
            "sensor/sessionpower": {
                "name": "Current Session Power",
                "state_topic": f"{MQTT_TOPIC_SESSIONPOWER}/state",
                "unit_of_measurement": "W",
                "device_class": "power",
                "state_class": "measurement",
                "unique_id": "elaway_session_power"
            },
            "sensor/sessiontotal": {
                "name": "Session Total Cost",
                "state_topic": f"{MQTT_TOPIC_SESSIONTOTAL}/state",
                "unit_of_measurement": "NOK",
                "device_class": "monetary",
                "unique_id": "elaway_session_total"
            },
            "sensor/timestarted": {
                "name": "Session Started At",
                "state_topic": f"{MQTT_TOPIC_TIMESTARTED}/state",
                "unique_id": "elaway_time_started"
            },
            "sensor/tariff": {
                "name": "Tariff Name",
                "state_topic": f"{MQTT_TOPIC_TARIFF}/state",
                "unique_id": "elaway_tariff_name"
            },
            "sensor/monthenergy": {
                "name": "Monthly Energy",
                "state_topic": f"{MQTT_TOPIC_MONTHENERGY}/state",
                "unit_of_measurement": "kWh",
                "device_class": "energy",
                "state_class": "total_increasing",
                "unique_id": "elaway_month_energy"
            },
            "binary_sensor/available": {
                "name": "Status",
                "state_topic": f"{MQTT_TOPIC_BINARY_SENSOR_STATUS}/state",
                "device_class": "connectivity",
                "payload_on": "1",
                "payload_off": "0",
                "unique_id": "elaway_status_available"
            },
            "button/charger_start": {
                "name": "Start Charging",
                "command_topic": MQTT_TOPIC_BUTTON_START,
                "payload_press": "START",
                "unique_id": "elaway_button_start"
            },
            "button/charger_stop": {
                "name": "Stop Charging",
                "command_topic": MQTT_TOPIC_BUTTON_STOP,
                "payload_press": "STOP",
                "unique_id": "elaway_button_stop"
            }
        }

        # Send alle konfigurasjoner til MQTT Discovery i Home Assistant
        for entity_path, config in base_configs.items():
            config["device"] = device_info  # Legg til enhetskobling
            discovery_topic = f"homeassistant/{entity_path}/config"
            await mqtt.async_publish(self.hass, discovery_topic, json.dumps(config), retain=True)

    async def _fetch_loop(self) -> None:
        """Main fetch loop - runs every 60 seconds."""
        while True:
            try:
                await self.fetch_and_publish()
                await asyncio.sleep(60)
            except asyncio.CancelledError:
                break
            except Exception as e:
                _LOGGER.error(f"Error in fetch loop: {e}")
                await asyncio.sleep(60)

    async def fetch_and_publish(self) -> None:
        """Fetch charger data and publish to MQTT."""
        try:
            async with self._session.get(self.charger_api_url) as resp:
                if resp.status != 200:
                    _LOGGER.error(f"Failed to fetch charger data: {resp.status}")
                    return
                
                data = await resp.json()
                evse = data['data']['evses'][0]
                
                try:
                    price_per_kwh = evse['tariff']['pricing']['pricePerKwh']
                    await mqtt.async_publish(self.hass, f"{MQTT_TOPIC_SENSOR}/state", price_per_kwh)
                except KeyError:
                    _LOGGER.warning("Could not find pricePerKwh in response")
                
                try:
                    fixedfee = evse['tariff']['pricing']['markupFixedFeePerKwh']
                    await mqtt.async_publish(self.hass, f"{MQTT_TOPIC_FIXEDFEE}/state", fixedfee)
                except KeyError:
                    _LOGGER.warning("Could not find markupFixedFeePerKwh in response")
                
                try:
                    sessionenergy = evse['session']['energy']
                    await mqtt.async_publish(self.hass, f"{MQTT_TOPIC_SESSIONENERGY}/state", sessionenergy / 1000)
                except KeyError:
                    await mqtt.async_publish(self.hass, f"{MQTT_TOPIC_SESSIONENERGY}/state", "0")
                
                try:
                    sessionpower = evse['session']['power']
                    await mqtt.async_publish(self.hass, f"{MQTT_TOPIC_SESSIONPOWER}/state", sessionpower)
                except KeyError:
                    await mqtt.async_publish(self.hass, f"{MQTT_TOPIC_SESSIONPOWER}/state", "0")
                
                try:
                    session_total = evse['session']['totalAmount']
                    await mqtt.async_publish(self.hass, f"{MQTT_TOPIC_SESSIONTOTAL}/state", session_total)
                except KeyError:
                    await mqtt.async_publish(self.hass, f"{MQTT_TOPIC_SESSIONTOTAL}/state", "0")
                
                try:
                    time_started = evse['session']['startedAt']
                    await mqtt.async_publish(self.hass, f"{MQTT_TOPIC_TIMESTARTED}/state", time_started)
                except KeyError:
                    await mqtt.async_publish(self.hass, f"{MQTT_TOPIC_TIMESTARTED}/state", "not_started")
                
                try:
                    tariff = evse['tariff']['name']
                    await mqtt.async_publish(self.hass, f"{MQTT_TOPIC_TARIFF}/state", tariff)
                except KeyError:
                    _LOGGER.warning("Could not find tariff name in response")
                
                try:
                    monthenergy = data['data']['last_month_energy_kwh']
                    await mqtt.async_publish(self.hass, f"{MQTT_TOPIC_MONTHENERGY}/state", monthenergy)
                except KeyError:
                    _LOGGER.warning("Could not find last_month_energy_kwh in response")
                
                try:
                    status = data['data']['status']
                    payload = '1' if status == 'available' else '0'
                    await mqtt.async_publish(self.hass, f"{MQTT_TOPIC_BINARY_SENSOR_STATUS}/state", payload)
                except KeyError:
                    _LOGGER.warning("Could not find status in response")
                
                _LOGGER.debug("Charger data published successfully")
        
        except asyncio.TimeoutError:
            _LOGGER.error("Timeout fetching charger data")
        except Exception as e:
            _LOGGER.error(f"Error fetching charger data: {e}")
