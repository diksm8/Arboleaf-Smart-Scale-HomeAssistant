"""Coordinator for push updates from the Arboleaf scale."""

from __future__ import annotations

import logging

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .scale import Scale, ScaleStatus

_LOGGER = logging.getLogger(__name__)


class ArboleafScaleCoordinator(DataUpdateCoordinator[float | None]):
    """Forward BLE weight notifications to Home Assistant entities."""

    def __init__(self, hass: HomeAssistant, scale: Scale) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name="Arboleaf Smart Scale",
            update_interval=None,
        )
        self.scale = scale
        self.connected = bool(scale.client and scale.client.is_connected)
        self.unit = scale.last_unit
        self.status = scale.last_status
        self.scale.set_weight_callback(self._handle_weight)
        self.scale.set_unit_callback(self._handle_unit)
        self.scale.set_status_callback(self._handle_status)
        self.scale.set_connection_callback(self._handle_connection)

    def _handle_weight(self, weight: float | None) -> None:
        self.async_set_updated_data(weight)

    def _handle_unit(self, unit: str | None) -> None:
        self.unit = unit
        self.async_set_updated_data(self.data)

    def _handle_status(self, status: ScaleStatus | None) -> None:
        self.status = status
        self.async_set_updated_data(self.data)

    def _handle_connection(self, connected: bool) -> None:
        self.connected = connected
        self.async_set_updated_data(self.data)

    async def async_tare(self) -> None:
        """Tare the scale or report that its BLE connection is unavailable."""
        if not self.connected:
            raise HomeAssistantError("The Arboleaf scale is not connected")
        await self.scale.tare()

    async def async_set_unit(self, unit: str) -> None:
        """Set the scale's displayed unit."""
        if not self.connected:
            raise HomeAssistantError("The Arboleaf scale is not connected")
        await self.scale.set_unit(unit)

    async def async_set_micromeasure(self, enabled: bool) -> None:
        """Set whether high-precision mode is enabled."""
        if not self.connected:
            raise HomeAssistantError("The Arboleaf scale is not connected")
        await self.scale.set_micromeasure(enabled)

    async def async_set_keep_awake(self, minutes: float) -> None:
        """Set how long the scale remains awake."""
        if not self.connected:
            raise HomeAssistantError("The Arboleaf scale is not connected")
        await self.scale.set_keep_awake(minutes)
