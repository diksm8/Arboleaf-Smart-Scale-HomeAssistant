"""Experimental high-precision control for the Arboleaf Smart Scale."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo, EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import (
    CONF_HIGH_PRECISION,
    DEFAULT_HIGH_PRECISION,
    DOMAIN,
)
from .coordinator import ArboleafScaleCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up experimental scale switches."""
    coordinator: ArboleafScaleCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ArboleafHighPrecisionSwitch(coordinator, entry)])


class ArboleafHighPrecisionSwitch(SwitchEntity):
    """Control the scale's micromeasure mode."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_has_entity_name = True
    _attr_name = "High Precision (Experimental)"

    def __init__(
        self, coordinator: ArboleafScaleCoordinator, entry: ConfigEntry
    ) -> None:
        self.coordinator = coordinator
        self.entry = entry
        self._attr_unique_id = f"{entry.data['address']}_high_precision"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.data["address"])},
            name=entry.data["name"],
            manufacturer="Arboleaf",
            model="Smart Scale",
        )

    @property
    def is_on(self) -> bool:
        """Return the last requested setting (the scale does not report it)."""
        return self.entry.options.get(CONF_HIGH_PRECISION, DEFAULT_HIGH_PRECISION)

    async def async_turn_on(self, **kwargs) -> None:
        """Enable high-precision mode and remember the requested setting."""
        await self.coordinator.async_set_micromeasure(True)
        self.hass.config_entries.async_update_entry(
            self.entry,
            options={**self.entry.options, CONF_HIGH_PRECISION: True},
        )
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        """Disable high-precision mode and remember the requested setting."""
        await self.coordinator.async_set_micromeasure(False)
        self.hass.config_entries.async_update_entry(
            self.entry,
            options={**self.entry.options, CONF_HIGH_PRECISION: False},
        )
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        """Only allow changes while BLE is connected."""
        return self.coordinator.connected
