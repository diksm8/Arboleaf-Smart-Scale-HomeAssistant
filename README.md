# Arboleaf Smart Scale

Home Assistant custom integration for Arboleaf smart scales over Bluetooth
Low Energy (BLE). Confirmed working with model CK10A.

## Features

- Live weight sensor reported in grams.
- Display Reading sensor formatted in the scale's selected unit.
- Display Unit sensor reflecting the unit currently selected on the scale.
- Unit selector under device controls.
- Moving / Not Moving, Tare Active, and Overweight status sensors.
- Experimental diagnostic controls for high-precision mode and timeout.
- Tare button.
- Setup lists currently available, connectable scales advertising the `QN-KS`
  name for selection, with manual Bluetooth-address entry as a fallback.

Home Assistant must have Bluetooth configured and be within range of the
scale.

The diagnostic high-precision and timeout controls are experimental because the
scale does not report those settings. Their states show the last requested
values, which are reapplied on setup. The timeout defaults to 2 minutes and
can be set to 2, 3.5, 5, 10, 20, or 30 minutes.

## Install with HACS

1. In HACS, open **Integrations** and select **Custom repositories** from the
   top-right menu.
2. Add `https://github.com/diksm8/Arboleaf-Smart-Scale-HomeAssistant` and choose **Integration** as the
   category.
3. Find **Arboleaf Smart Scale** in HACS and download it.
4. Restart Home Assistant.
5. Go to **Settings → Devices & services → Add integration** and select
   **Arboleaf Smart Scale**.

## Manual installation

Copy `custom_components/arboleaf` into the `custom_components` directory in
your Home Assistant configuration. Restart Home Assistant, then add
**Arboleaf Smart Scale** from **Settings → Devices & services**.

## Attribution and license

This integration builds on the BLE library implementation in the original
[Arboleaf Smart Scale repository by Jonas Blanck](https://github.com/blanck/arboleaf).
The project is distributed under the MIT License. The original license and
its required copyright and permission notice are retained in [LICENSE](./LICENSE).
