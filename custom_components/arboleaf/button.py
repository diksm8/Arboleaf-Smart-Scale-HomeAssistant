"""Control buttons for Arboleaf Smart Scale."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import DOMAIN
from .coordinator import ArboleafScaleCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up scale control buttons."""
    coordinator: ArboleafScaleCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ArboleafTareButton(coordinator, entry)])


class ArboleafTareButton(ButtonEntity):
    """Tare the scale."""

    _attr_has_entity_name = True
    _attr_name = "Tare"

    def __init__(
        self, coordinator: ArboleafScaleCoordinator, entry: ConfigEntry
    ) -> None:
        self.coordinator = coordinator
        self._attr_unique_id = f"{entry.data['address']}_tare"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.data["address"])},
            name=entry.data["name"],
            manufacturer="Arboleaf",
            model="Smart Scale",
        )

    async def async_press(self) -> None:
        """Send the tare command."""
        await self.coordinator.async_tare()

    @property
    def available(self) -> bool:
        """Only allow commands while BLE is connected."""
        return self.coordinator.connected
