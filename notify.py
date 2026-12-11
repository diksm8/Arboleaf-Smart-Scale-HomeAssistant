#!/usr/bin/env python3
from bleak import BleakClient, BleakScanner
import asyncio
import sys
import binascii
import time
import locale
from decimal import Decimal

locale.setlocale(locale.LC_ALL, 'sv_SE')


u0 = "0000fff1-0000-1000-8000-00805f9b34fb"

def oz2lboz(in_oz):
    neg = True if in_oz < 0 else False
    abs_oz = abs(in_oz)
    lb=int(abs_oz/16)
    oz=float(abs_oz%16)
    return lb,oz,neg

def notify_callback(sender: int, data: bytearray):
    weight = float(int.from_bytes(data[9:11]))

    # Overwegith
    if data[8] in [0xa4, 0xa5]:
        print(f"Overweight")
        pass

    under_1kg = [0xb8, 0xb0, 0xb2, 0xba, 0xb9, 0xb1, 0xb3, 0xbb]
    negative = [0xb2, 0xba, 0xab, 0xa3, 0xb3, 0xbb]

    UNIT: dict[bytearray, str, float] = {
        0x01: ["g", 1],
        0x02: ["ml", 1],
        0x04: ["ml milk", 0.9708045977011494],
        0x08: ["fl.oz", 0.035264367816092],
        0x10: ["lb: oz", .03527396195]
    }

    # Check if decimal
    if data[8] in under_1kg:
        weight = float(weight/10)

    # Convert unit
    weight = round(weight*UNIT[data[7]][1], 1)
    if int(weight) >= 1000:
        weight = round(weight)
    
    # Convert negative
    if data[8] in negative:
        weight = -weight

    if data[7] == 0x10:
        lb, oz,neg = oz2lboz(weight)
        print(f"{'-' if neg else ''}{lb} lb {oz:.1f} oz")
    else:
        print(f"{weight:n} {UNIT[data[7]][0]}" if abs(weight) >= 1000 else f"{weight:.1f} {UNIT[data[7]][0]}")


def printstring(data):
    s = ""
    for b in data:
        if b >= 32 and b <= 127:
            s += chr(b)
        else:
            s += "."
    print("HEX: " + ''.join(format(x, '02x') for x in data))
    print("STRING: " + s)

async def write(address):
    # client = BleakClient(address)
    ret = True
    try:
        async with BleakClient(address) as client:
            print("connected!")
            await client.start_notify(u0,notify_callback)
            #await client.start_notify(u2,notify_callback)
            await asyncio.sleep(10000.0)
            # while True:
            #     data = await client.read_gatt_char(u1)
            #     await asyncio.sleep(1.0)
            await client.stop_notify(u0)
            #await client.stop_notify(u2)
    except Exception as e:
        print("PRINTING ERROR:")
        print(e)
        ret = False
    return ret

if len(sys.argv) < 2:
    print("usage: "+sys.argv[0]+" <device MAC> <characteristic UUID> <DATA>")
    print("device MAC: MAC address of the BLE server")
    sys.exit(1)

address = sys.argv[1]

ret = asyncio.run(write(address))

if not ret:
    print("error")
