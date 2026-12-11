import asyncio
import sys

import paho.mqtt.publish as publish

from scale import Scale

MQTT_TOPIC = "weight"


async def main(hostname="localhost"):
    last_weight = None

    def weight_handler(weight):
        nonlocal last_weight
        if weight == last_weight:
            return

        try:
            publish.single(MQTT_TOPIC, weight, hostname=hostname)
        except Exception as exc:
            print(f"Failed to publish weight: {exc}")
        else:
            print("Weight: %.1f g sent" % weight)
            last_weight = weight

    async with Scale() as scale:
        if not scale.client or not scale.client.is_connected:
            return

        scale.set_weight_callback(weight_handler)
        await scale.set_micromeasure()

        while True:
            await asyncio.sleep(30)
            await scale.set_keep_awake(1800)


if __name__ == "__main__":
    hostname = sys.argv[1] if len(sys.argv) > 1 else "localhost"
    asyncio.run(main(hostname))
