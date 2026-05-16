"""Støtte for Elaway sensorer."""
from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMENE


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities):
    """Sett opp sensorer."""
    coordinator = hass.data[DOMENE][entry.entry_id]
    
    sensors = [
        ElawaySensor(coordinator, entry, "price_per_kwh", "Price Per kWh", "NOK/kWh", SensorDeviceClass.MONETARY, lambda d: d['data']['evses'][0]['tariff']['pricing']['pricePerKwh']),
        ElawaySensor(coordinator, entry, "fixed_fee", "Fixed Fee Per kWh", "NOK/kWh", SensorDeviceClass.MONETARY, lambda d: d['data']['evses'][0]['tariff']['pricing']['markupFixedFeePerKwh']),
        ElawaySensor(coordinator, entry, "session_energy", "Current Session Energy", "kWh", SensorDeviceClass.ENERGY, lambda d: d['data']['evses'][0]['session']['energy'] / 1000, SensorStateClass.TOTAL),
        ElawaySensor(coordinator, entry, "session_power", "Current Session Power", "W", SensorDeviceClass.POWER, lambda d: d['data']['evses'][0]['session']['power'], SensorStateClass.MEASUREMENT),
        ElawaySensor(coordinator, entry, "session_total", "Session Total Cost", "NOK", SensorDeviceClass.MONETARY, lambda d: d['data']['evses'][0]['session']['totalAmount']),
        ElawaySensor(coordinator, entry, "time_started", "Session Started At", None, None, lambda d: d['data']['evses'][0]['session']['startedAt']),
        ElawaySensor(coordinator, entry, "tariff_name", "Tariff Name", None, None, lambda d: d['data']['evses'][0]['tariff']['name']),
        ElawaySensor(coordinator, entry, "month_energy", "Monthly Energy", "kWh", SensorDeviceClass.ENERGY, lambda d: d['data']['last_month_energy_kwh'], SensorStateClass.TOTAL_INCREASING),
    ]
    
    async_add_entities(sensors)


class ElawaySensor(CoordinatorEntity, SensorEntity):
    """Representasjon av en Elaway Sensor."""

    def __init__(self, coordinator, entry, key, name, unit, device_class, value_fn, state_class=None):
        """Initialiser sensoren."""
        super().__init__(coordinator)
        self._key = key
        self._attr_name = name
        self._attr_unit_of_measurement = unit
        self._attr_device_class = device_class
        self._attr_state_class = state_class
        self._value_fn = value_fn
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMENE, "elaway_charger_device")},
            name="Elaway EV Charger",
            manufacturer="Utviklet av Eirik Skorstad",
            model="Zaptec Charger Station",
        )

    @property
    def state(self):
        """Returner nåværende verdi."""
        if not self.coordinator.data:
            return None
        try:
            return self._value_fn(self.coordinator.data)
        except (KeyError, IndexError, TypeError):
            return None
