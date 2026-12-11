import unittest
from unittest.mock import AsyncMock

from custom_components.arboleaf.scale import Scale, build_cmd, format_display_reading


class ScaleWeightTests(unittest.TestCase):
    def make_notification(self, status, unit, raw_weight):
        data = bytearray(11)
        data[7] = unit
        data[8] = status
        data[9:11] = raw_weight.to_bytes(2, byteorder="big")
        return data

    def test_negative_decimal_weight(self):
        scale = Scale()
        readings = []
        scale.set_weight_callback(readings.append)

        scale._notification_handler(None, self.make_notification(0xB2, 0x01, 125))

        self.assertEqual(readings, [-12.5])

    def test_negative_integer_weight(self):
        scale = Scale()
        readings = []
        scale.set_weight_callback(readings.append)

        scale._notification_handler(None, self.make_notification(0xA3, 0x01, 125))

        self.assertEqual(readings, [-125])

    def test_unit_callback_reports_unit_from_packet(self):
        scale = Scale()
        units = []
        scale.set_unit_callback(units.append)

        scale._notification_handler(None, self.make_notification(0xB8, 0x10, 125))

        self.assertEqual(units, ["lb:oz"])

    def test_status_callback_reports_stable_tare_and_overweight(self):
        scale = Scale()
        statuses = []
        scale.set_status_callback(statuses.append)

        scale._notification_handler(None, self.make_notification(0xB8, 0x01, 125))
        scale._notification_handler(None, self.make_notification(0xB0, 0x01, 125))
        scale._notification_handler(None, self.make_notification(0xA5, 0x01, 0))

        self.assertEqual(statuses[0].stable, True)
        self.assertEqual(statuses[0].tare, False)
        self.assertEqual(statuses[1].stable, False)
        self.assertEqual(statuses[2].stable, None)
        self.assertEqual(statuses[2].tare, True)
        self.assertEqual(statuses[2].overweight, True)

    def test_display_reading_uses_selected_unit(self):
        self.assertEqual(format_display_reading(125, "g"), "125.0 g")
        self.assertEqual(format_display_reading(125, "ml"), "125.0 ml")
        self.assertEqual(format_display_reading(100, "fl.oz"), "3.5 fl.oz")
        self.assertEqual(format_display_reading(1000, "lb:oz"), "2 lb 3.3 oz")
        self.assertEqual(format_display_reading(-12.5, "ml milk"), "-12.1 ml milk")

    def test_unknown_status_does_not_report_weight(self):
        scale = Scale()
        readings = []
        scale.set_weight_callback(readings.append)

        scale._notification_handler(None, self.make_notification(0xB8, 0x01, 125))
        scale._notification_handler(None, self.make_notification(0xFF, 0x01, 125))

        self.assertEqual(readings, [12.5, None])


class ScaleUnitCommandTests(unittest.IsolatedAsyncioTestCase):
    async def test_display_unit_options_send_expected_commands(self):
        for option, unit_value in (
            ("g", 1),
            ("ml", 2),
            ("ml milk", 4),
            ("fl.oz", 8),
            ("lb:oz", 16),
        ):
            with self.subTest(option=option):
                scale = Scale()
                scale.write_command = AsyncMock()

                await scale.set_unit(option)

                scale.write_command.assert_awaited_once_with(
                    build_cmd(19, unit_value, 0)
                )

    async def test_micromeasure_toggle_sends_requested_state(self):
        scale = Scale()
        scale.write_command = AsyncMock()

        await scale.set_micromeasure(False)
        scale.write_command.assert_awaited_once_with(build_cmd(33, 0, 0))

        scale.write_command.reset_mock()
        await scale.set_micromeasure(True)
        scale.write_command.assert_awaited_once_with(build_cmd(33, 1, 0))

    async def test_keep_awake_supports_only_app_timeout_values(self):
        for minutes, units in (
            (2, 4),
            (3.5, 7),
            (5, 10),
            (10, 20),
            (20, 40),
            (30, 60),
        ):
            with self.subTest(minutes=minutes):
                scale = Scale()
                scale.write_command = AsyncMock()

                await scale.set_keep_awake(minutes)

                scale.write_command.assert_awaited_once_with(
                    build_cmd(25, 0, units)
                )

    async def test_keep_awake_rejects_other_timeout_values(self):
        scale = Scale()
        scale.write_command = AsyncMock()

        with self.assertRaises(ValueError):
            await scale.set_keep_awake(4)

        scale.write_command.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
