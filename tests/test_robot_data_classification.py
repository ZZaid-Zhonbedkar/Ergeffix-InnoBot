from ai.tools.robot_data import RobotDataClient


class FixtureRobotDataClient(RobotDataClient):
    def __init__(self, status, environment, telemetry):
        super().__init__(base_url='http://example.invalid')
        self.payloads = {
            '/api/status': status,
            '/api/environment': environment,
            '/api/telemetry': telemetry,
        }

    def _get_json(self, endpoint):
        return self.payloads[endpoint]


def test_firmware_source_labels_are_recognized_as_live():
    client = FixtureRobotDataClient(
        {'data_source': 'hardware_firmware'},
        {'source': 'esp32_sensor_module'},
        {'available': True},
    )
    assert client.get_snapshot()['source'] == 'LIVE'


def test_simulated_source_takes_precedence():
    client = FixtureRobotDataClient(
        {'data_source': 'simulated'},
        {'source': 'simulated_environment'},
        {},
    )
    assert client.get_snapshot()['source'] == 'SIMULATED'


def test_unknown_source_is_not_misreported_as_live():
    client = FixtureRobotDataClient(
        {'data_source': 'unknown'},
        {'source': 'esp32_sensor_module'},
        {},
    )
    assert client.get_snapshot()['source'] == 'UNKNOWN'
