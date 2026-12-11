"""Config flow for Arboleaf Smart Scale."""

from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.components import bluetooth
from homeassistant.const import CONF_ADDRESS
from homeassistant.helpers import selector

from . import DOMAIN

CONF_NAME = "name"
CONF_MANUAL_ADDRESS = "manual_address"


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
                    return self.async_create_entry(
                        title=name,
                        data={CONF_ADDRESS: address, CONF_NAME: name},
                    )
            elif manual_address:
                await self.async_set_unique_id(manual_address)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="Arboleaf Smart Scale",
                    data={
                        CONF_ADDRESS: manual_address,
                        CONF_NAME: "QN-KS",
                    },
                )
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
