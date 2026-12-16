
import math
import unittest


def classify_obstacle(distance_cm):
    """Mirror the current Arduino ObstacleDetector thresholds."""
    if (
        not isinstance(distance_cm, (int, float))
        or not math.isfinite(distance_cm)
        or distance_cm <= 0
        or distance_cm > 400
    ):
        return "INVALID"

    if distance_cm <= 15:
        return "TOO_CLOSE"

    if distance_cm <= 30:
        return "CAUTION"

    return "CLEAR"


def may_drive(
    distance_cm,
    heartbeat_alive,
    drive_command_fresh,
    left_speed,
    right_speed,
):
    """Conservative simulation of the intended motor safety policy."""
    if not heartbeat_alive or not drive_command_fresh:
        return False

    if not (-255 <= left_speed <= 255):
        return False

    if not (-255 <= right_speed <= 255):
        return False

    obstacle = classify_obstacle(distance_cm)

    # Do not permit movement when the distance is unknown
    # or an obstacle is too close.
    if obstacle in ("INVALID", "TOO_CLOSE"):
        return False

    # Caution is permitted in this first model, but this
    # policy must be reviewed before real hardware movement.
    return obstacle in ("CAUTION", "CLEAR")


class TestObstacleClassification(unittest.TestCase):
    def test_too_close(self):
        self.assertEqual(classify_obstacle(10), "TOO_CLOSE")
        self.assertEqual(classify_obstacle(15), "TOO_CLOSE")

    def test_caution(self):
        self.assertEqual(classify_obstacle(16), "CAUTION")
        self.assertEqual(classify_obstacle(30), "CAUTION")

    def test_clear(self):
        self.assertEqual(classify_obstacle(31), "CLEAR")
        self.assertEqual(classify_obstacle(100), "CLEAR")
        self.assertEqual(classify_obstacle(400), "CLEAR")

    def test_invalid(self):
        for distance in (0, -1, 401, float("nan"), float("inf"), None):
            with self.subTest(distance=distance):
                self.assertEqual(classify_obstacle(distance), "INVALID")


class TestDriveSafety(unittest.TestCase):
    def test_missing_heartbeat_blocks_drive(self):
        self.assertFalse(may_drive(100, False, True, 100, 100))

    def test_stale_drive_command_blocks_drive(self):
        self.assertFalse(may_drive(100, True, False, 100, 100))

    def test_invalid_distance_blocks_drive(self):
        self.assertFalse(may_drive(-1, True, True, 100, 100))

    def test_too_close_blocks_drive(self):
        self.assertFalse(may_drive(10, True, True, 100, 100))

    def test_clear_path_allows_simulated_drive(self):
        self.assertTrue(may_drive(100, True, True, 100, 100))

    def test_speed_out_of_range_blocks_drive(self):
        self.assertFalse(may_drive(100, True, True, 300, 100))
        self.assertFalse(may_drive(100, True, True, 100, -300))


if __name__ == "__main__":
    unittest.main(verbosity=2)
