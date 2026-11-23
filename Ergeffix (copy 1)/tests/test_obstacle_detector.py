
def evaluate_obstacle(distance_cm: float) -> str:
    """Software simulation of the Arduino obstacle thresholds."""
    if distance_cm != distance_cm or not (0 < distance_cm <= 400):
        return "INVALID"

    if distance_cm <= 15:
        return "TOO_CLOSE"

    if distance_cm <= 30:
        return "CAUTION"

    return "CLEAR"


def test_obstacle_detector():
    cases = [
        (10, "TOO_CLOSE"),
        (15, "TOO_CLOSE"),
        (20, "CAUTION"),
        (30, "CAUTION"),
        (31, "CLEAR"),
        (100, "CLEAR"),
        (0, "INVALID"),
        (-5, "INVALID"),
        (401, "INVALID"),
        (float("nan"), "INVALID"),
    ]

    for distance, expected in cases:
        actual = evaluate_obstacle(distance)
        assert actual == expected, (
            f"{distance} cm: expected {expected}, got {actual}"
        )
        print(f"{distance!s:>6} cm -> {actual}")

    print(f"\nAll {len(cases)} obstacle tests passed.")


if __name__ == "__main__":
    test_obstacle_detector()
