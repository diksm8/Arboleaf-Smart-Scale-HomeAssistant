"""Status sensors for the Arboleaf Smart Scale."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import DOMAIN
from .coordinator import ArboleafScaleCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up scale status sensors."""
    coordinator: ArboleafScaleCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            ArboleafStableBinarySensor(coordinator, entry),
            ArboleafTareBinarySensor(coordinator, entry),
            ArboleafOverweightBinarySensor(coordinator, entry),
        ]
    )


class ArboleafStatusBinarySensor(
    CoordinatorEntity[ArboleafScaleCoordinator], BinarySensorEntity
):
    """Base class for scale status sensors."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ArboleafScaleCoordinator,
        entry: ConfigEntry,
        name: str,
        unique_id_suffix: str,
    ) -> None:
        super().__init__(coordinator)
        self._attr_name = name
        self._attr_unique_id = f"{entry.data['address']}_{unique_id_suffix}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.data["address"])},
            name=entry.data["name"],
            manufacturer="Arboleaf",
            model="Smart Scale",
        )

    @property
    def available(self) -> bool:
        """Only report a status while connected and receiving recognized packets."""
        return (
            super().available
            and self.coordinator.connected
            and self.coordinator.status is not None
        )


class ArboleafStableBinarySensor(ArboleafStatusBinarySensor):
    """Report whether the displayed weight is stable."""

    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(
        self, coordinator: ArboleafScaleCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, "Stable / Not Stable", "stable")

    @property
    def is_on(self) -> bool | None:
        """Return true for a stable measurement."""
        if self.coordinator.status is None:
            return None
        return self.coordinator.status.stable


class ArboleafTareBinarySensor(ArboleafStatusBinarySensor):
    """Report whether the scale indicates an active tare."""

    def __init__(
        self, coordinator: ArboleafScaleCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, "Tare Active", "tare")

    @property
    def is_on(self) -> bool | None:
        """Return true when the current packet indicates tare."""
        if self.coordinator.status is None:
            return None
        return self.coordinator.status.tare


class ArboleafOverweightBinarySensor(ArboleafStatusBinarySensor):
    """Report an overweight condition."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(
        self, coordinator: ArboleafScaleCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, "Overweight", "overweight")

    @property
    def is_on(self) -> bool | None:
        """Return true when the scale reports an overweight condition."""
        if self.coordinator.status is None:
            return None
        return self.coordinator.status.overweight
