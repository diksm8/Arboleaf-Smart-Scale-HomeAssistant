"""Weight sensor for Arboleaf Smart Scale."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfMass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import DOMAIN
from .coordinator import ArboleafScaleCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up the scale's weight sensor."""
    coordinator: ArboleafScaleCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ArboleafWeightSensor(coordinator, entry)])


class ArboleafWeightSensor(
    CoordinatorEntity[ArboleafScaleCoordinator], SensorEntity
):
    """Report live weight measurements in grams."""

    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_native_unit_of_measurement = UnitOfMass.GRAMS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_has_entity_name = True
    _attr_name = "Weight"

    def __init__(
        self, coordinator: ArboleafScaleCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.data['address']}_weight"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.data["address"])},
            name=entry.data["name"],
            manufacturer="Arboleaf",
            model="Smart Scale",
        )

    @property
    def native_value(self) -> float | None:
        """Return the most recent measurement."""
        return self.coordinator.data

    @property
    def available(self) -> bool:
        """Only report an available sensor while BLE is connected."""
        return super().available and self.coordinator.connected
