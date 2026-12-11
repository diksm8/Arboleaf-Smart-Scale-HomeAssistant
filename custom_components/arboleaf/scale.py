from bleak import BLEDevice, BleakScanner, BleakClient
import logging
from collections.abc import Callable
from dataclasses import dataclass

logger = logging.getLogger(__name__)

UNIT_LABELS = {
    0x01: "g",
    0x02: "ml",
    0x04: "ml milk",
    0x08: "fl.oz",
    0x10: "lb:oz",
}

DISPLAY_UNIT_FACTORS = {
    "g": 1.0,
    "ml": 1.0,
    "ml milk": 0.9708045977011494,
    "fl.oz": 0.035264367816092,
    "lb:oz": 0.03527396195,
}

WEIGHT_STATUSES = {
    0xB8: (False, True),
    0xB0: (False, True),
    0xB2: (True, True),
    0xBA: (True, True),
    0xB9: (False, True),
    0xB1: (False, True),
    0xB3: (True, True),
    0xBB: (True, True),
    0xA8: (False, False),
    0xA0: (False, False),
    0xAB: (True, False),
    0xA3: (True, False),
    0xA1: (False, False),
    0xA9: (False, False),
}

STABLE_STATUSES = {0xB8, 0xBA, 0xA8, 0xAB, 0xB9, 0xBB, 0xA9}
TARE_STATUSES = {0xAB, 0xA3, 0xB9, 0xB1, 0xA1, 0xB3, 0xBB, 0xA9}
OVERWEIGHT_STATUSES = {0xA4, 0xA5}
VALID_TIMEOUT_MINUTES = (2.0, 3.5, 5.0, 10.0, 20.0, 30.0)


@dataclass(frozen=True)
class ScaleStatus:
    """Status flags reported with a scale measurement."""

    stable: bool | None
    tare: bool
    overweight: bool


def format_display_reading(weight: float | None, unit: str | None) -> str | None:
    """Format a gram measurement in the unit currently shown by the scale."""
    if weight is None or unit is None:
        return None

    factor = DISPLAY_UNIT_FACTORS.get(unit)
    if factor is None:
        return None

    sign = "-" if weight < 0 else ""
    magnitude = abs(weight) * factor
    if unit == "lb:oz":
        total_ounces = round(magnitude, 1)
        pounds = int(total_ounces // 16)
        ounces = round(total_ounces - pounds * 16, 1)
        if ounces >= 16:
            pounds += 1
            ounces = 0.0
        return f"{sign}{pounds} lb {ounces:.1f} oz"

    displayed_weight = round(magnitude, 1)
    formatted_weight = (
        f"{displayed_weight:.0f}"
        if displayed_weight >= 1000
        else f"{displayed_weight:.1f}"
    )
    return f"{sign}{formatted_weight} {unit}"


def build_cmd(i2, i3, *iArr):
    length = len(iArr) + 4
    bArr = bytearray(length)
    bArr[0] = i2 & 0xFF
    bArr[1] = (len(iArr) + 4) & 0xFF
    bArr[2] = i3 & 0xFF

    for i in range(len(iArr)):
        bArr[i + 3] = iArr[i] & 0xFF

    i5 = length - 1
    for i in range(i5):
        bArr[i5] = (bArr[i5] + bArr[i]) & 0xFF

    return bytes(bArr)

class Scale:
    SERVICE_UUID = "0000fff0-0000-1000-8000-00805f9b34fb"
    NOTIFY_CHAR_UUID = "0000fff1-0000-1000-8000-00805f9b34fb"
    WRITE_CHAR_UUID = "0000fff2-0000-1000-8000-00805f9b34fb"
    
    def __init__(self, device_name="QN-KS"):
        self.device_name = device_name
        self.client = None
        self.weight_callback = None
        self.unit_callback = None
        self.status_callback = None
        self.connection_callback = None
        self.last_weight = None
        self.last_unit = None
        self.last_unit_code = None
        self.last_status: ScaleStatus | None = None
        self.last_status_code = None

    def _set_weight(self, weight: float | None) -> None:
        if weight != self.last_weight:
            self.last_weight = weight
            if self.weight_callback:
                self.weight_callback(weight)

    def _set_status(self, status: ScaleStatus | None) -> None:
        if status != self.last_status:
            self.last_status = status
            if self.status_callback:
                self.status_callback(status)

    def _notification_handler(self, characteristic, data: bytearray):
        if len(data) < 11:
            return

        unit = UNIT_LABELS.get(data[7])
        if data[7] != self.last_unit_code:
            self.last_unit_code = data[7]
            self.last_unit = unit
            if self.unit_callback:
                self.unit_callback(unit)
            if unit is None:
                logger.debug("Ignoring unsupported scale unit 0x%02x", data[7])

        status = WEIGHT_STATUSES.get(data[8])
        if data[8] in OVERWEIGHT_STATUSES:
            self.last_status_code = data[8]
            self._set_status(
                ScaleStatus(
                    stable=None,
                    tare=data[8] == 0xA5,
                    overweight=True,
                )
            )
            self._set_weight(None)
            return

        if status is None:
            if data[8] != self.last_status_code:
                logger.debug("Ignoring unsupported scale status 0x%02x", data[8])
            self.last_status_code = data[8]
            self._set_status(None)
            self._set_weight(None)
            return

        self.last_status_code = data[8]
        self._set_status(
            ScaleStatus(
                stable=data[8] in STABLE_STATUSES,
                tare=data[8] in TARE_STATUSES,
                overweight=False,
            )
        )
        negative, decimal = status
        weight = int.from_bytes(data[9:11], byteorder="big")
        if decimal:
            weight /= 10
        if negative:
            weight = -weight

        self._set_weight(weight)

    def _disconnected_handler(self, client):
        if self.connection_callback:
            self.connection_callback(False)
    
    async def connect(self, ble_device: BLEDevice | None = None):
        if ble_device is None:
            print("Scanning for device...")
            device = await BleakScanner.find_device_by_name(
                self.device_name, cb=dict(use_bdaddr=False)
            )
        else:
            device = ble_device
        if device is None:
            logger.error("Could not find device with name '%s'", self.device_name)
            return False
        else:
            print(device.address)
            self.client = BleakClient(
                device,
                disconnected_callback=self._disconnected_handler,
                winrt=dict(use_cached_services=True),
            )
            await self.client.__aenter__()
            print(f"Connected: {self.client.is_connected}")
            for service in self.client.services:
                if service.uuid == self.SERVICE_UUID:
                    for char in service.characteristics:
                        if char.uuid == self.NOTIFY_CHAR_UUID:
                            await self.client.start_notify(char, self._notification_handler)
                            if self.connection_callback:
                                self.connection_callback(True)
                            return True
            await self.client.__aexit__(None, None, None)
            self.client = None
            return False
    
    async def disconnect(self):
        if self.client:
            await self.client.__aexit__(None, None, None)
            self.client = None
    
    async def write_command(self, cmd):
        if self.client:
            await self.client.write_gatt_char(self.WRITE_CHAR_UUID, cmd, response=True)
    
    async def tare(self):
        await self.write_command(build_cmd(19, 32, 0))
    
    async def set_unit(self, unit):
        unit_map = {
            "g": 1,
            "ml": 2,
            "ml_liq": 4,
            "ml milk": 4,
            "floz": 8,
            "fl.oz": 8,
            "oz": 16,
            "lb:oz": 16,
        }
        if isinstance(unit, str):
            unit_value = unit_map.get(unit.lower())
            if unit_value is None:
                raise ValueError(f"Unknown unit: {unit}. Supported units: {list(unit_map.keys())}")
        elif isinstance(unit, int):
            if unit not in [1, 2, 4, 8, 16]:
                raise ValueError(f"Invalid unit value: {unit}. Supported values: 1, 2, 4, 8, 16")
            unit_value = unit
        else:
            raise TypeError(f"Unit must be str or int, got {type(unit)}")
        await self.write_command(build_cmd(19, unit_value, 0))
    
    async def set_micromeasure(self, enabled: bool = True) -> None:
        await self.write_command(build_cmd(33, int(enabled), 0))
    
    async def set_keep_awake(self, minutes: float) -> None:
        timeout_units = float(minutes) * 2
        if float(minutes) not in VALID_TIMEOUT_MINUTES:
            raise ValueError(
                f"Timeout must be one of {VALID_TIMEOUT_MINUTES} minutes"
            )
        if not timeout_units.is_integer():
            raise ValueError("Timeout must be representable in half-minute units")
        timeout_units = int(timeout_units)
        high_byte = timeout_units >> 8
        low_byte = timeout_units & 255
        await self.write_command(build_cmd(25, high_byte, low_byte))
        
    async def turn_off(self):
        await self.write_command(build_cmd(19, 64, 0))
    
    async def standby(self):
        # Ping to stay alive
        await self.write_command(build_cmd(23, 0, 0))
    
    def set_weight_callback(self, callback):
        self.weight_callback = callback

    def set_unit_callback(self, callback):
        self.unit_callback = callback

    def set_status_callback(self, callback):
        self.status_callback = callback

    def set_connection_callback(self, callback: Callable[[bool], None] | None):
        self.connection_callback = callback
    
    async def __aenter__(self):
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.disconnect()

"""
Command characteristics:
Turn off: write_gatt_char("0000fff2-0000-1000-8000-00805f9b34fb", build_cmd(19,64,0), response=True)
Tare: write_gatt_char("0000fff2-0000-1000-8000-00805f9b34fb", build_cmd(19,32,0), response=True)
Set standby: write_gatt_char("0000fff2-0000-1000-8000-00805f9b34fb", build_cmd(23,0,0), response=True)
Set micromeasure: write_gatt_char("0000fff2-0000-1000-8000-00805f9b34fb", build_cmd(33,1,0), response=True)
Set overtime (2 min): write_gatt_char("0000fff2-0000-1000-8000-00805f9b34fb", build_cmd(25,0,240), response=True)
    build_cmd(25,0,240)
    ex. 1800 min = 1800*2 >> 8 = 14, 1800*2 & 255 = build_cmd(25,14,16)
    ex. 3600 min = 3600*2 >> 8 = 28, 3600*2 & 255 = build_cmd(25,28,32)

Switch unit (1,2,4,8,16) gram, ml, ml liq, floz, oz: write_gatt_char("0000fff2-0000-1000-8000-00805f9b34fb", build_cmd(19,1,0), response=True)


standby values
[16, 18, 0, 66, 1, 2, 5, 1, 248, 0, 0, 126, 31, 0, 240, 2, 1, 245] # 2 min
[16, 18, 0, 66, 1, 2, 5, 1, 248, 0, 0, 126, 31, 4, 176, 2, 1, 185] # 10 min
[16, 18, 0, 66, 1, 2, 5, 1, 248, 0, 0, 126, 31, 9, 96, 2, 1, 110] # 20 min
[16, 18, 0, 66, 1, 2, 5, 1, 248, 0, 0, 126, 31, 14, 16, 2, 1, 35] # 30 min



"""

