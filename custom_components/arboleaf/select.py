"""Unit selection control for the Arboleaf Smart Scale."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo, EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import (
    CONF_KEEP_AWAKE_MINUTES,
    DEFAULT_KEEP_AWAKE_MINUTES,
    DOMAIN,
)
from .coordinator import ArboleafScaleCoordinator
from .scale import UNIT_LABELS, VALID_TIMEOUT_MINUTES

UNIT_OPTIONS = tuple(UNIT_LABELS.values())
TIMEOUT_OPTION_VALUES = {
    f"{minutes:g} min": minutes for minutes in VALID_TIMEOUT_MINUTES
}
TIMEOUT_OPTIONS = tuple(TIMEOUT_OPTION_VALUES)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up the scale control selectors."""
    coordinator: ArboleafScaleCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            ArboleafUnitSelect(coordinator, entry),
            ArboleafTimeoutSelect(coordinator, entry),
        ]
    )


class ArboleafUnitSelect(SelectEntity):
    """Select the unit displayed by the scale."""

    _attr_has_entity_name = True
    _attr_name = "Unit"
    _attr_options = list(UNIT_OPTIONS)

    def __init__(
        self, coordinator: ArboleafScaleCoordinator, entry: ConfigEntry
    ) -> None:
        self.coordinator = coordinator
        self._attr_unique_id = f"{entry.data['address']}_unit"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.data["address"])},
            name=entry.data["name"],
            manufacturer="Arboleaf",
            model="Smart Scale",
        )

    @property
    def current_option(self) -> str | None:
        """Return the unit most recently reported by the scale."""
        if self.coordinator.unit not in UNIT_OPTIONS:
            return None
        return self.coordinator.unit

    async def async_select_option(self, option: str) -> None:
        """Send a unit selection command to the scale."""
        if option not in UNIT_OPTIONS:
            raise ValueError(f"Unsupported scale unit: {option}")
        await self.coordinator.async_set_unit(option)

    @property
    def available(self) -> bool:
        """Only allow unit changes while BLE is connected."""
        return self.coordinator.connected


class ArboleafTimeoutSelect(SelectEntity):
    """Select a supported timeout for the scale."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_has_entity_name = True
    _attr_name = "Timeout (Experimental)"
    _attr_options = list(TIMEOUT_OPTIONS)

    def __init__(
        self, coordinator: ArboleafScaleCoordinator, entry: ConfigEntry
    ) -> None:
        self.coordinator = coordinator
        self.entry = entry
        self._attr_unique_id = f"{entry.data['address']}_timeout"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.data["address"])},
            name=entry.data["name"],
            manufacturer="Arboleaf",
            model="Smart Scale",
        )

    @property
    def current_option(self) -> str | None:
        """Return the last requested timeout."""
        minutes = float(
            self.entry.options.get(
                CONF_KEEP_AWAKE_MINUTES, DEFAULT_KEEP_AWAKE_MINUTES
            )
        )
        return next(
            (
                option
                for option, value in TIMEOUT_OPTION_VALUES.items()
                if value == minutes
            ),
            None,
        )

    async def async_select_option(self, option: str) -> None:
        """Send a timeout command and remember the requested value."""
        if option not in TIMEOUT_OPTION_VALUES:
            raise ValueError(f"Unsupported scale timeout: {option}")
        minutes = TIMEOUT_OPTION_VALUES[option]
        await self.coordinator.async_set_keep_awake(minutes)
        self.hass.config_entries.async_update_entry(
            self.entry,
            options={**self.entry.options, CONF_KEEP_AWAKE_MINUTES: minutes},
        )
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        """Only allow timeout changes while BLE is connected."""
        return self.coordinator.connected
