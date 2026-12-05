# Ergeffix hardware pin map

This document records the pins currently defined by firmware. Confirm board revisions before wiring.

## Arduino Uno R3 — motor and robot sensors

| Device | Uno pin | Name in firmware | Notes |
|---|---:|---|---|
| L298N left PWM | D5 | `MOTOR_LEFT_PWM` | PWM enable/speed |
| L298N left IN1 | D7 | `MOTOR_LEFT_IN1` | Direction |
| L298N left IN2 | D8 | `MOTOR_LEFT_IN2` | Direction |
| L298N right PWM | D6 | `MOTOR_RIGHT_PWM` | PWM enable/speed |
| L298N right IN1 | D9 | `MOTOR_RIGHT_IN1` | Direction |
| L298N right IN2 | D10 | `MOTOR_RIGHT_IN2` | Direction |
| ESP32 communication TX | D2 | `ESP32_RX_PIN` | Uno receives ESP32 messages |
| ESP32 communication RX | D3 | `ESP32_TX_PIN` | Uno sends telemetry to ESP32 |
| Left IR line sensor | A0 | `LEFT_PIN` | Analog input |
| Centre IR line sensor | A1 | `CENTER_PIN` | Analog input |
| Right IR line sensor | A2 | `RIGHT_PIN` | Analog input |
| Ultrasonic TRIG | D11 | `TRIG_PIN` | `HC-SR04` trigger |
| Ultrasonic ECHO | D12 | `ECHO_PIN` | `HC-SR04` echo; 5 V echo to Uno or divider depends on protection |

The Uno uses SoftwareSerial on D2/D3. UNO D3 transmits at 9600 baud and UNO D2 receives. ESP32 GPIO16/17 crosses with UNO D3/D2.

## Main ESP32 — sensors, SD, and Uno link

| Device | ESP32 GPIO | Name in firmware | Interface |
|---|---:|---|---|
| DHT22 temperature/humidity | GPIO27 | `DHT_PIN` | 1-wire digital; use 3.3 V and a pull-up resistor |
| LDR sensor | GPIO34 | `LDR_PIN` | ADC only/input; 12-bit reads 0–4095 |
| Uno UART RX | GPIO16 | `ESP32_UART_RX_PIN` | ESP32 receives Uno UART TX/D3 |
| Uno UART TX | GPIO17 | `ESP32_UART_TX_PIN` | ESP32 sends to Uno UART RX/D2 |
| SD CS | GPIO5 | `SD_CS_PIN` | SPI chip select |
| SD SCK | GPIO18 | `SD_SCK_PIN` | SPI clock |
| SD MISO | GPIO19 | `SD_MISO_PIN` | SPI MISO |
| SD MOSI | GPIO23 | `SD_MOSI_PIN` | SPI MOSI |


### ESP32 power and level-shift notes

- DHT22 data is 3.3 V logic; use a 3.3 V supply and the required pull-up.
- LDR uses ADC GPIO34, which is input-only and not a 5 V tolerant pin.
- ESP32 GPIO16/17 and Uno D2/D3 should share ground. Apply suitable Uno-ESP32 voltage isolation; ESP32 GPIO is 3.3 V logic.
- Never place 5 V from a sensor directly on ESP32 GPIO.

## ESP32-CAM — AI-Thinker pinout

| Camera/function | GPIO | Name in firmware | Notes |
|---|---:|---|---|
| SCCB SDA | GPIO26 | `SIOD_GPIO_NUM` | Camera I2C SDA |
| SCCB SCL | GPIO27 | `SIOC_GPIO_NUM` | Camera I2C SCL |
| PCLK | GPIO22 | `PCLK_GPIO_NUM` | Pixel clock |
| XCLK | GPIO0 | `XCLK_GPIO_NUM` | Clock; GPIO0 participates in download mode |
| VSYNC | GPIO25 | `VSYNC_GPIO_NUM` | Vertical sync |
| HREF | GPIO23 | `HREF_GPIO_NUM` | Horizontal reference |
| D0/Y2 | GPIO5 | `Y2_GPIO_NUM` | Camera data |
| D1/Y3 | GPIO18 | `Y3_GPIO_NUM` | Camera data |
| D2/Y4 | GPIO19 | `Y4_GPIO_NUM` | Camera data |
| D3/Y5 | GPIO21 | `Y5_GPIO_NUM` | Camera data |
| D4/Y6 | GPIO36 | `Y6_GPIO_NUM` | Camera data/input-only |
| D5/Y7 | GPIO39 | `Y7_GPIO_NUM` | Camera data/input-only |
| D6/Y8 | GPIO34 | `Y8_GPIO_NUM` | Camera data/input-only |
| D7/Y9 | GPIO35 | `Y9_GPIO_NUM` | Camera data/input-only |
| PWDN | GPIO32 | `PWDN_GPIO_NUM` | Camera power-down |
| RESET | None | `RESET_GPIO_NUM = -1` | Board reset used by module/reset circuit |
| Built-in flash LED | GPIO4 | — | Standard AI-Thinker pin, not currently assigned in camera firmware |
| UART0 RX | GPIO3/U0R | — | Initial USB-UART download |
| UART0 TX | GPIO1/U0T | — | Initial USB-UART download |

GPIO0 must be grounded while booting/resetting only for first UART download mode. Release GPIO0 before normal boot.

## Motion/occupancy sensors

No PIR, mmWave, thermal-person, or other occupancy sensor has a GPIO assignment in the current firmware. The current camera and vision pipeline may infer occupancy visually, but that is not a physical occupancy sensor reading.

Before an occupancy sensor is added, reserve and document a GPIO and 3.3 V-compatible output. Recommended candidates must be checked against the ESP32 board pin restrictions and Wi-Fi/camera pin conflicts.

## L298N wiring summary

- Uno D5/D7/D8: left motor PWM, IN1, IN2
- Uno D6/D9/D10: right motor PWM, IN1, IN2
- L298N motor supply and logic supply must follow the module datasheet
- L298N ground must be common with Uno ground
- Do not power motors from Uno 5 V
- Motor enable jumpers normally connect PWM-enable inputs to the Uno outputs

## Cross-controller wiring summary

```text
Arduino Uno D3/TX  -> 3.3V-safe level shift -> ESP32 GPIO16/RX
Arduino Uno D2/RX  <- 3.3V-safe level signal <- ESP32 GPIO17/TX
Arduino Uno GND     ---------------------------- ESP32 GND

Arduino Uno D5,D6,D7,D8,D9,D10 -> L298N inputs
Arduino Uno D11,D12             -> HC-SR04 TRIG/ECHO
Arduino Uno A0,A1,A2             -> IR line sensor outputs

ESP32 GPIO27                     -> DHT22 data
ESP32 GPIO34                     -> LDR output
ESP32 GPIO5,18,19,23            -> SD SPI

ESP32-CAM separate 5V + GND supply recommended
```
