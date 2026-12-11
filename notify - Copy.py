#!/usr/bin/env python3
from bleak import BleakClient, BleakScanner
import asyncio
import sys
import binascii
import time


u0 = "0000fff1-0000-1000-8000-00805f9b34fb"

def notify_callback(sender: int, data: bytearray):
    weight = int.from_bytes(data[9:11])

    if data[7] == 0x01:
        unit = "g"
    elif data[7] == 0x02:
        unit = "ml"
    elif data[7] == 0x04:
        unit = "ml milk"
        weight = weight/1.03
    elif data[7] == 0x08:
        unit = "fl.oz"
        weight = weight*0.0352644
    else:
        unit = f"undefined {hex(data[7])}"
    print(weight, float(weight))
    

    # Overwegith
    if data[8] == 0xa4:
        print(f"{hex(data[8])} Overweight")
    elif data[8] == 0xa5:
        print(f"{hex(data[8])} Overweight - T")

    # Print grams
    elif data[8] == 0xb8: # Stable postive under 1 000g
        print(f"{hex(data[8])} {weight/10:.1f} {unit} - S")
    elif data[8] == 0xb0: # Chaning positive under 1 000g
        print(f"{hex(data[8])} {weight/10:.1f} {unit} - C")
    elif data[8] == 0xa8: # Stable positive over 1 000g
        print(f"{hex(data[8])} {weight:.0f} {unit} - S")
    elif data[8] == 0xa0: # Changing positive over 1 000g
        print(f"{hex(data[8])} {weight:.0f} {unit} - C")
    elif data[8] == 0xb2: # Chaning negative under 1 000g
        print(f"{hex(data[8])} -{weight/10:.1f} {unit} - C")
    elif data[8] == 0xba: # Stable negative under 1 000g
        print(f"{hex(data[8])} -{weight/10:.1f} {unit} - S")
    elif data[8] == 0xab: # Stable tare negative over 1 000g
        print(f"{hex(data[8])} -{weight:.0f} {unit} - S T")
    elif data[8] == 0xa3: # Chaning tare negative over 1 000g
        print(f"{hex(data[8])} -{weight:.0f} {unit} - C T")
    elif data[8] == 0xb9: # Stable tare positive under 1 000g
        print(f"{hex(data[8])} {weight/10} {unit} - S T")
    elif data[8] == 0xb1: # Chaning tare positive under 1 000g
        print(f"{hex(data[8])} {weight/10:.1f} {unit} - C T")
    elif data[8] == 0xa1: # Chaning tare positive over 1 000g
        print(f"{hex(data[8])} {weight:.0f} {unit} - C T")
    elif data[8] == 0xb3: # Chaning tare negative under 1 000g
        print(f"{hex(data[8])} -{weight/10:.1f} {unit} - C T")
    elif data[8] == 0xbb: # Stable tare negative under 1 000g
        print(f"{hex(data[8])} -{weight/10:.1f} {unit} - S T")
    elif data[8] == 0xa9: # Stable tare positive over 1 000g
        print(f"{hex(data[8])} {weight} {unit} - S T")

    # Not yet seen
    else:
        print(f"Something new :/ {hex(data[8])}")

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
