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
        ArboleafMovementBinarySensor(coordinator, entry),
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


class ArboleafMovementBinarySensor(ArboleafStatusBinarySensor):
    """Report whether the scale is moving."""

    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(
        self, coordinator: ArboleafScaleCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, "Moving / Not Moving", "stable")

    @property
    def is_on(self) -> bool | None:
        """Return true while the scale is moving."""
        if self.coordinator.status is None or self.coordinator.status.stable is None:
            return None
        return not self.coordinator.status.stable

    @property
    def available(self) -> bool:
        """Only report movement when the scale provides a stability state."""
        return (
            super().available
            and self.coordinator.status is not None
            and self.coordinator.status.stable is not None
        )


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
