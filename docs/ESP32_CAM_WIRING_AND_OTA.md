# ESP32-CAM wiring and OTA flashing

This assumes a board such as the AI-Thinker ESP32-CAM with only 5V, GND and GPIO contacts: it has no native USB connector.

## Power

- Supply 5 V at the ESP32-CAM `5V` pin and ground at `GND`.
- Do not assume that a second ESP32 can power the camera continuously. A common ESP32 development board can provide 5 V, but the camera and flash LED can briefly require 400–500 mA or more. A dedicated regulated 5 V supply is preferred.
- Connect the ESP32-CAM ground and ESP32/host ground together.
- Keep the 5 V rail short and well decoupled. Add a 470–1000 µF electrolytic capacitor close to the ESP32-CAM 5V/GND pins, if not already on the board.
- Do not connect bare 5 V to ESP32-CAM GPIO or to the 3.3 V pin.

For a practical desktop/bench setup:

```text
5 V regulated supply (+) ---- ESP32-CAM 5V
5 V regulated supply (-) ---- ESP32-CAM GND
                              + second-ESP32 GND

ESP32-CAM 3.3V pin -> optional 3.3V logic reference only
                      Do not use as the main 5V power source
```

ESP32-CAM overload can reboot when capturing or using the flash. A powered USB/UART programmer does not solve that if its 5 V rail cannot supply enough current.

## First flashing limitation

A completely unprogrammed ESP32-CAM cannot receive OTA firmware. OTA is only possible after a working OTA-capable firmware has already been installed.

For the first load, use a USB-to-UART adapter:

```text
USB-TTL TX -> ESP32-CAM U0R (RX)
USB-TTL RX -> ESP32-CAM U0T (TX)
USB-TTL GND -> ESP32-CAM GND
USB-TTL 5V -> ESP32-CAM 5V only if its current limit is sufficient
GPIO0 -> GND while powering/resetting to enter download mode
IO0/GPIO0 -> released (not grounded) after flashing
RESET/EN -> USB-TTL DTR/RTS automatically, or momentarily pulse GND to reset
```

TX/RX must cross. Use 3.3 V logic, never 5 V UART logic.

A normal USB cable cannot flash this board directly; the ESP32-CAM must be connected to a USB-UART programmer or to a suitably wired passthrough host.

## Wi-Fi OTA after initial programming

The firmware in `firmware/esp32_cam` starts ArduinoOTA after Wi-Fi connects:

- OTA name: `ergeffix-cam.local`
- OTA password: `ergeffixota`
- Dashboard: `http://<camera-ip>/`
- Live stream: `http://<camera-ip>/stream`

Configure the real Wi-Fi network and backend address in `firmware/esp32_cam/include/CameraConfig.h`, then perform the initial UART flash. Future updates can use:

```sh
pio run -d firmware/esp32_cam -t upload
```

If the board cannot expose its mDNS name, set `upload_port` to the camera's LAN IP address.

## AI/second ESP32 integration

A second ESP32 may serve as a UART bridge, OTA host, or separate existing ESP32 telemetry controller, but it must not supply camera power unless specifically measured as capable of it.

For the recommended robot layout:

```text
5 V supply --> ESP32-CAM 5V
              ESP32-CAM GND ------- ESP32 GND

ESP32-CAM U0T <-> USB-UART or programming passthrough only during initial flash
ESP32-CAM U0R <-> USB-UART or programming passthrough only during initial flash

ESP32-CAM Wi-Fi ---> Ergeffix Rust backend :8780
ESP32-CAM /stream --> operator/AI camera dashboard
```

The existing ESP32 robot controller can communicate with the camera over Wi-Fi or UART separately. The ESP32-CAM should upload images to the backend and receive capture instructions from the backend.
