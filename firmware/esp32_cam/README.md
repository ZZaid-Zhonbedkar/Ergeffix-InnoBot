# Ergeffix ESP32-CAM

Captures room, object, BEE sticker, and sunlight/artificial-light observations. Images are streamed locally and uploaded to the Rust backend.

## Configuration

Edit `include/CameraConfig.h`, set the Wi-Fi credentials and the IP/port of the Ergeffix backend, then build.

## Flashing

- A board without USB needs an initial USB-UART programmer and GPIO0 boot mode.
- Power the camera from a stable regulated 5 V supply; 400–500 mA or more may be required.
- Subsequent updates use Wi-Fi OTA: `pio run -d firmware/esp32_cam -t upload`.
- OTA host/password: `ergeffix-cam.local` / `ergeffixota`.
- See `docs/ESP32_CAM_WIRING_AND_OTA.md` for wiring and download-mode details.

## Network endpoints

- `/` local camera status
- `/stream` MJPEG live stream
- `/capture` capture and return one JPEG
- `/api/control` get or set capture interval and capture target

Images are posted to `http://<backend-host>:8780/api/camera/<camera-id>/upload`.
