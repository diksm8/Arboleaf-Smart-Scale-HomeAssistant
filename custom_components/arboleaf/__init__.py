"""Arboleaf Smart Scale Home Assistant integration."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

DOMAIN = "arboleaf"
PLATFORMS = ("sensor", "binary_sensor", "button", "select", "switch")
PENDING_SCALES = "pending_scales"
CONF_HIGH_PRECISION = "high_precision"
CONF_KEEP_AWAKE_MINUTES = "keep_awake_minutes"
DEFAULT_HIGH_PRECISION = True
DEFAULT_KEEP_AWAKE_MINUTES = 2


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    address = entry.data["address"]
    from homeassistant.components import bluetooth
    from homeassistant.const import Platform
    from homeassistant.exceptions import ConfigEntryNotReady

    from bleak.exc import BleakError

    from .coordinator import ArboleafScaleCoordinator
    from .scale import Scale

    platforms = [Platform(platform) for platform in PLATFORMS]
    domain_data = hass.data.setdefault(DOMAIN, {})
    pending_scales = domain_data.get(PENDING_SCALES, {})
    scale = pending_scales.pop(address, None)
    if not pending_scales:
        domain_data.pop(PENDING_SCALES, None)

    if scale is None or not scale.client or not scale.client.is_connected:
        if scale is not None:
            await scale.disconnect()

        service_info = bluetooth.async_last_service_info(
            hass, address, connectable=True
        )
        if service_info is None:
            raise ConfigEntryNotReady(
                f"Arboleaf scale at {address} is not available over Bluetooth"
            )

        scale = Scale(device_name=entry.data["name"])
        try:
            connected = await scale.connect(service_info.device)
        except BleakError as err:
            await scale.disconnect()
            raise ConfigEntryNotReady(
                f"Could not connect to Arboleaf scale at {address}"
            ) from err
        if not connected:
            raise ConfigEntryNotReady(
                f"Could not connect to Arboleaf scale at {address}"
            )

    try:
        await scale.set_micromeasure(
            entry.options.get(CONF_HIGH_PRECISION, DEFAULT_HIGH_PRECISION)
        )
        await scale.set_keep_awake(
            entry.options.get(
                CONF_KEEP_AWAKE_MINUTES, DEFAULT_KEEP_AWAKE_MINUTES
            )
        )
        coordinator = ArboleafScaleCoordinator(hass, scale)
    except BleakError as err:
        await scale.disconnect()
        raise ConfigEntryNotReady(
            f"Could not initialize Arboleaf scale at {address}"
        ) from err
    except Exception:
        await scale.disconnect()
        raise

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    try:
        await hass.config_entries.async_forward_entry_setups(entry, platforms)
    except Exception:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        scale.set_weight_callback(None)
        scale.set_unit_callback(None)
        scale.set_status_callback(None)
        await scale.disconnect()
        raise

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    from homeassistant.const import Platform

    from .coordinator import ArboleafScaleCoordinator

    platforms = [Platform(platform) for platform in PLATFORMS]
    if not await hass.config_entries.async_unload_platforms(entry, platforms):
        return False

    coordinator = hass.data[DOMAIN].pop(entry.entry_id)
    coordinator.scale.set_weight_callback(None)
    coordinator.scale.set_unit_callback(None)
    coordinator.scale.set_status_callback(None)
    coordinator.scale.set_connection_callback(None)
    await coordinator.scale.disconnect()
    return True
