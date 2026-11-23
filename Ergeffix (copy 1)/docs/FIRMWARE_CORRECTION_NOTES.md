# Ergeffix firmware correction notes

## Operating modes

- Manual: the ESP32 dashboard sends bounded differential-drive commands to the Uno.
- Autonomous line mode: the Uno reads A0/A1/A2 and computes steering locally.
- The Uno remains authoritative for heartbeat, distance freshness, obstacle state, and speed validation.
- STOP exits autonomous mode and stops both motors.

## Important calibration requirement

The uploaded project does not specify the exact line sensor model, output polarity, or calibrated ADC threshold. The initial implementation uses a configurable threshold of 500 and assumes a dark line produces a lower ADC reading (`LINE_DARK_IS_LOW = true`). Verify this with the drive wheels raised and inspect `LINES` over USB before attempting a floor test. Change the threshold/polarity only after measuring the actual sensors. Ambiguous/lost-line patterns stop the motors. The current controller stops for a detected obstacle; with only one forward ultrasonic sensor it cannot safely choose a detour direction. True around-obstacle navigation needs additional directional sensing (or a scanning sensor arrangement) and a separately validated planner.

## Manual control behaviour

Dashboard direction buttons are press-and-hold controls. The browser refreshes the command while held; release sends STOP. The Uno has a 300 ms drive-command watchdog and independently stops if the command refresh stops.

## Wiring assumptions retained from the supplied source

- ESP32 GPIO17 TX -> Uno D2 RX.
- Uno D3 TX -> ESP32 GPIO16 RX through a 5 V-to-3.3 V level shifter.
- UART: 9600 baud.
- Uno line sensors: left A0, centre A1, right A2.
- Uno ultrasonic: trigger D11, echo D12.
- L298N left channel: ENA/PWM D5, IN1 D7, IN2 D8.
- L298N right channel: ENB/PWM D6, IN3 D9, IN4 D10.
- ESP32 UART: GPIO16 RX, GPIO17 TX.
- ESP32 DHT11 data: GPIO27; LDR ADC: GPIO34 (from `Esp32Sensors.h`).
- L298N pin constants are defined in `firmware/arduino_uno/include/RobotPins.h`. If the driver board's enable jumpers force ENA/ENB high, PWM control on D5/D6 will not behave as expected; confirm the exact module wiring against its board documentation.

Do not connect the Uno 5 V TX directly to the ESP32 RX. Confirm common ground and motor-driver power wiring independently.

## AI endpoint

The ESP32 SoftAP default address is `http://192.168.4.1`. Set `ERGEFFIX_ROBOT_API_URL` to override it. Ollama remains on the computer running the AI process; set `ERGEFFIX_OLLAMA_URL` if it is not at localhost.

Create the configured model with the helper script (it pulls the Modelfile base model first):

```bash
bash ai/setup_ollama.sh
```

The AI connector is read-only and does not issue motor commands.

## Build commands (Linux)

Install PlatformIO Core, then run:

```bash
cd firmware/arduino_uno && pio run
cd ../esp32 && pio run
```

Upload only after successful builds and bench validation:

```bash
cd firmware/arduino_uno && pio run -t upload
cd ../esp32 && pio run -t upload
```

Build/upload success does not prove the physical wiring or motor polarity is correct.
