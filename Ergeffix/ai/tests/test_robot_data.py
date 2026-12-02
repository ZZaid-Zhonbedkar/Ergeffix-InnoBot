
"""Test the read-only Ergeffix robot data connector."""

import json

from ai.tools.robot_data import RobotDataClient


def main():
    client = RobotDataClient()

    print("Connecting to:", client.base_url)

    snapshot = client.get_snapshot()

    print("\nSnapshot received successfully:")
    print(json.dumps(snapshot, indent=2))

    print("\nData source:", snapshot["source"])

    if snapshot["source"] == "SIMULATED":
        print("PASS: Simulator data received and labelled.")
    elif snapshot["source"] == "LIVE":
        print("PASS: API reports a live/hardware source.")
    else:
        print(
            "WARNING: Data source could not be confidently identified. "
            "Inspect the API response before using it for analysis."
        )


if __name__ == "__main__":
    main()
