import asyncio
from scale import Scale

async def main():
    async with Scale() as scale:
        if not scale.client or not scale.client.is_connected:
            return
        
        await scale.tare()
        await scale.set_unit("g")
        await scale.set_micromeasure()
        
        def print_weight(weight):
            print("Weight: %.1f g" % weight)
        print("Put your item on the scale (reading for 10 seconds)")
        scale.set_weight_callback(print_weight)
        await asyncio.sleep(10)

if __name__ == "__main__":
    asyncio.run(main())
