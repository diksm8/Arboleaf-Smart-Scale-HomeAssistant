from bleak import BLEDevice, BleakScanner, BleakClient
import logging
from collections.abc import Callable

logger = logging.getLogger(__name__)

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
        self.connection_callback = None
        self.last_weight = None
    
    def _notification_handler(self, characteristic, data: bytearray):
        if len(data) < 11:
            return
        weight = (data[9] * 256 + data[10])
        if data[8] == 0xb0:
            weight = weight / 10
        elif data[8] == 0xa0:
            weight = weight / 1
        else:
            weight = weight / 10
        if weight != self.last_weight:
            self.last_weight = weight
            if self.weight_callback:
                self.weight_callback(weight)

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
            "floz": 8,
            "oz": 16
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
    
    async def set_micromeasure(self):
        await self.write_command(build_cmd(33, 1, 0))
    
    async def set_keep_awake(self, minutes):
        high_byte = (minutes * 2) >> 8
        low_byte = (minutes * 2) & 255
        await self.write_command(build_cmd(25, high_byte, low_byte))
        
    async def turn_off(self):
        await self.write_command(build_cmd(19, 64, 0))
    
    async def standby(self):
        # Ping to stay alive
        await self.write_command(build_cmd(23, 0, 0))
    
    def set_weight_callback(self, callback):
        self.weight_callback = callback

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

