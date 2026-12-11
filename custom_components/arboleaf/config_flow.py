"""Config flow for Arboleaf Smart Scale."""

from __future__ import annotations

import logging

import voluptuous as vol

from bleak import BLEDevice
from bleak.exc import BleakError

from homeassistant import config_entries
from homeassistant.components import bluetooth
from homeassistant.const import CONF_ADDRESS
from homeassistant.helpers import selector

from . import DOMAIN, PENDING_SCALES
from .scale import Scale

CONF_NAME = "name"
CONF_MANUAL_ADDRESS = "manual_address"

_LOGGER = logging.getLogger(__name__)


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Set up an Arboleaf scale from a discovered device or by address."""

    VERSION = 1

    def _discovered_scales(self):
        """Return currently connectable Arboleaf scales keyed by address."""
        return {
            service_info.address.casefold(): service_info
            for service_info in bluetooth.async_discovered_service_info(
                self.hass, connectable=True
            )
            if (service_info.name or "").casefold().startswith("qn-ks")
        }

    async def async_step_user(self, user_input=None):
        """Select a discovered scale or enter its Bluetooth address."""
        discovered = self._discovered_scales()
        errors = {}

        if user_input is not None:
            selected_address = user_input.get(CONF_ADDRESS)
            manual_value = user_input.get(CONF_MANUAL_ADDRESS)
            manual_address = manual_value.strip().casefold() if manual_value else ""

            if selected_address and manual_address:
                errors["base"] = "select_one"
            elif selected_address:
                service_info = discovered.get(selected_address.casefold())
                if service_info is None:
                    errors["base"] = "device_not_available"
                else:
                    address = service_info.address.casefold()
                    name = service_info.name or "QN-KS"
                    await self.async_set_unique_id(address)
                    self._abort_if_unique_id_configured()
                    scale = await self._async_connect_scale(
                        address, name, service_info.device
                    )
                    if scale is not None:
                        self._cache_scale(address, scale)
                        return self.async_create_entry(
                            title=name,
                            data={CONF_ADDRESS: address, CONF_NAME: name},
                        )
                    errors["base"] = "cannot_connect"
            elif manual_address:
                await self.async_set_unique_id(manual_address)
                self._abort_if_unique_id_configured()
                scale = await self._async_connect_scale(
                    manual_address, "QN-KS"
                )
                if scale is not None:
                    self._cache_scale(manual_address, scale)
                    return self.async_create_entry(
                        title="Arboleaf Smart Scale",
                        data={
                            CONF_ADDRESS: manual_address,
                            CONF_NAME: "QN-KS",
                        },
                    )
                errors["base"] = "cannot_connect"
            else:
                errors["base"] = (
                    "invalid_address" if manual_value is not None else "select_device"
                )

        schema_fields = {
            vol.Optional(CONF_MANUAL_ADDRESS): str,
        }
        if discovered:
            schema_fields[vol.Optional(CONF_ADDRESS)] = selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        selector.SelectOptionDict(
                            value=address,
                            label=(
                                f"{service_info.name or 'QN-KS'} "
                                f"({service_info.address})"
                            ),
                        )
                        for address, service_info in discovered.items()
                    ],
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(schema_fields),
            errors=errors,
        )

    async def _async_connect_scale(
        self, address: str, name: str, device: BLEDevice | None = None
    ) -> Scale | None:
        """Connect to a scale before creating an entry."""
        if device is None:
            device = bluetooth.async_ble_device_from_address(
                self.hass, address, connectable=True
            )
        if device is None:
            _LOGGER.debug(
                "No connectable Bluetooth device found for Arboleaf scale at %s",
                address,
            )
            return None

        scale = Scale(device_name=name)
        try:
            connected = await scale.connect(device)
        except BleakError:
            _LOGGER.debug(
                "Could not connect to Arboleaf scale at %s",
                address,
                exc_info=True,
            )
            try:
                await scale.disconnect()
            except BleakError:
                _LOGGER.exception(
                    "Failed to disconnect from Arboleaf scale at %s", address
                )
            return None

        if not connected:
            _LOGGER.debug(
                "Arboleaf scale at %s did not expose the expected BLE service",
                address,
            )
            return None

        return scale

    def _cache_scale(self, address: str, scale: Scale) -> None:
        """Pass the validated connection to config-entry setup."""
        self.hass.data.setdefault(DOMAIN, {}).setdefault(PENDING_SCALES, {})[
            address
        ] = scale
