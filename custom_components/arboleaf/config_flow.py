"""Config flow for Arboleaf Smart Scale."""

from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak
from homeassistant.const import CONF_ADDRESS

from . import DOMAIN

CONF_NAME = "name"


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Set up an Arboleaf scale from Bluetooth discovery or by address."""

    VERSION = 1

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ):
        """Create an entry when a supported scale is discovered."""
        address = discovery_info.address.casefold()
        await self.async_set_unique_id(address)
        self._abort_if_unique_id_configured()
        name = discovery_info.name or "QN-KS"
        return self.async_create_entry(
            title=name,
            data={CONF_ADDRESS: address, CONF_NAME: name},
        )

    async def async_step_user(self, user_input=None):
        """Allow setup with a Bluetooth address."""
        if user_input is not None:
            address = user_input[CONF_ADDRESS].strip().casefold()
            if address:
                await self.async_set_unique_id(address)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="Arboleaf Smart Scale",
                    data={CONF_ADDRESS: address, CONF_NAME: "QN-KS"},
                )
            errors = {"base": "invalid_address"}
        else:
            errors = {}

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_ADDRESS): str}),
            errors=errors,
        )
