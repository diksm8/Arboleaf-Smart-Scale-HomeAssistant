import unittest

from custom_components.arboleaf.scale import Scale, format_display_reading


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
        self.assertEqual(statuses[2].stable, False)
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


if __name__ == "__main__":
    unittest.main()
