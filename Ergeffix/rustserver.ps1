Set-Location "C:\Users\DANISH\OneDrive\Desktop\Ergeffix Temporary\Ergeffix"

@'
use axum::{
    routing::get,
    Json, Router,
};
use serde::Serialize;
use std::net::SocketAddr;

#[derive(Serialize)]
struct HealthResponse {
    service: &'static str,
    status: &'static str,
    version: &'static str,
}

#[derive(Serialize)]
struct Device {
    name: &'static str,
    device_type: &'static str,
    status: &'static str,
    control_enabled: bool,
}

#[derive(Serialize)]
struct ManagerStatus {
    service: &'static str,
    status: &'static str,
    runtime: &'static str,
    motor_control_enabled: bool,
    integrations: Integrations,
}

#[derive(Serialize)]
struct Integrations {
    esp32: &'static str,
    arduino: &'static str,
    ollama: &'static str,
    camera: &'static str,
}

async fn root() -> Json<HealthResponse> {
    Json(HealthResponse {
        service: "Ergeffix Rust Backend Manager",
        status: "running",
        version: env!("CARGO_PKG_VERSION"),
    })
}

async fn health() -> Json<HealthResponse> {
    Json(HealthResponse {
        service: "ergeffix-manager",
        status: "healthy",
        version: env!("CARGO_PKG_VERSION"),
    })
}

async fn status() -> Json<ManagerStatus> {
    Json(ManagerStatus {
        service: "Ergeffix Rust Backend Manager",
        status: "running",
        runtime: "windows",
        motor_control_enabled: false,
        integrations: Integrations {
            esp32: "not_verified",
            arduino: "not_verified",
            ollama: "not_connected_by_manager",
            camera: "not_connected_by_manager",
        },
    })
}

async fn devices() -> Json<Vec<Device>> {
    Json(vec![
        Device {
            name: "ESP32",
            device_type: "microcontroller",
            status: "not_verified",
            control_enabled: false,
        },
        Device {
            name: "Arduino UNO R3",
            device_type: "microcontroller",
            status: "not_verified",
            control_enabled: false,
        },
    ])
}

#[tokio::main]
async fn main() {
    let app = Router::new()
        .route("/", get(root))
        .route("/health", get(health))
        .route("/api/status", get(status))
        .route("/api/devices", get(devices));

    let address = SocketAddr::from(([127, 0, 0, 1], 8780));

    println!("Ergeffix Rust Backend Manager");
    println!("Listening at http://{address}");
    println!("Motor control: DISABLED");

    let listener = tokio::net::TcpListener::bind(address)
        .await
        .expect("Could not bind to port 8780");

    axum::serve(listener, app)
        .await
        .expect("HTTP server failed");
}
'@ | Set-Content -Encoding utf8 .\backend\crates\ergeffix-manager\src\main.rs

Write-Output "Rust API source created."
