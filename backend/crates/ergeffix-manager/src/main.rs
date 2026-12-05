use axum::{
    Json, Router,
    body::Body,
    extract::{Path, State},
    http::{HeaderMap, StatusCode, header},
    response::{Html, IntoResponse, Response},
    routing::{get, post},
};
use rusqlite::{Connection, params};
use serde::{Deserialize, Serialize};
use std::{
    collections::HashMap,
    fs::{OpenOptions, create_dir_all},
    io::Write,
    net::SocketAddr,
    sync::{Arc, Mutex},
    time::{SystemTime, UNIX_EPOCH},
};

#[derive(Clone, Default)]
struct CameraCommand {
    capture_now: bool,
    interval_ms: u32,
    area: String,
    category: String,
    lighting: String,
}

#[derive(Clone)]
struct AppState {
    commands: Arc<Mutex<HashMap<String, CameraCommand>>>,
    db: Arc<Mutex<Connection>>,
}

impl AppState {
    fn camera_command(&self, camera_id: &str) -> CameraCommand {
        self.commands
            .lock()
            .unwrap()
            .get(camera_id)
            .cloned()
            .unwrap_or(CameraCommand {
                capture_now: false,
                interval_ms: 15_000,
                area: "house/estate area".to_string(),
                category: "objects".to_string(),
                lighting: "unspecified".to_string(),
            })
    }

    fn set_camera_command(&self, camera_id: &str, command: CameraCommand) {
        self.commands
            .lock()
            .unwrap()
            .insert(camera_id.to_string(), command);
    }
}

#[derive(Serialize)]
struct HealthResponse {
    service: &'static str,
    status: &'static str,
    version: &'static str,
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
    olloma: &'static str,
    camera: &'static str,
}

#[derive(Deserialize, Default)]
struct CommandInput {
    capture_now: Option<bool>,
    interval_ms: Option<u32>,
    area: Option<String>,
    category: Option<String>,
    lighting: Option<String>,
}

#[derive(Serialize)]
struct CommandResponse {
    capture_now: bool,
    interval_ms: u32,
    area: String,
    category: String,
    lighting: String,
}

impl From<CameraCommand> for CommandResponse {
    fn from(value: CameraCommand) -> Self {
        Self {
            capture_now: value.capture_now,
            interval_ms: value.interval_ms,
            area: value.area,
            category: value.category,
            lighting: value.lighting,
        }
    }
}

fn epoch_ms() -> u128 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_millis()
}

fn safe_name(value: &str) -> String {
    value
        .chars()
        .map(|ch| {
            if ch.is_ascii_alphanumeric() || ch == '-' || ch == '_' {
                ch
            } else {
                '-'
            }
        })
        .take(80)
        .collect()
}

async fn root(State(state): State<AppState>) -> Json<serde_json::Value> {
    Json(serde_json::json!({
        "service": "Ergeffix Rust Backend Manager",
        "status": "running",
        "version": env!("CARGO_PKG_VERSION"),
        "camera_dashboard": "/camera",
        "camera_count": state.commands.lock().unwrap().len()
    }))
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
        runtime: "rust-tokio",
        motor_control_enabled: false,
        integrations: Integrations {
            esp32: "connected_or_pending",
            arduino: "not_verified",
            olloma: "not_connected_by_manager",
            camera: "connected",
        },
    })
}

async fn get_camera_command(
    State(state): State<AppState>,
    Path(camera_id): Path<String>,
) -> Json<CommandResponse> {
    let mut command = state.camera_command(&camera_id);
    let consumed_now = command.capture_now;
    command.capture_now = false;
    state.set_camera_command(&camera_id, command.clone());

    let mut response = CommandResponse::from(command);
    response.capture_now = consumed_now;
    Json(response)
}

async fn set_camera_command(
    State(state): State<AppState>,
    Path(camera_id): Path<String>,
    Json(input): Json<CommandInput>,
) -> Json<CommandResponse> {
    let mut command = state.camera_command(&camera_id);
    if let Some(value) = input.capture_now {
        command.capture_now = value;
    }
    if let Some(value) = input.interval_ms {
        command.interval_ms = value.clamp(1_000, 3_600_000);
    }
    if let Some(value) = input.area {
        command.area = value;
    }
    if let Some(value) = input.category {
        command.category = value;
    }
    if let Some(value) = input.lighting {
        command.lighting = value;
    }
    state.set_camera_command(&camera_id, command.clone());
    Json(command.into())
}

async fn upload_camera_image(
    State(state): State<AppState>,
    Path(camera_id): Path<String>,
    headers: HeaderMap,
    body: axum::body::Bytes,
) -> impl IntoResponse {
    if body.is_empty() {
        return (
            StatusCode::BAD_REQUEST,
            Json(serde_json::json!({"error":"empty image"})),
        );
    }

    let camera_id = safe_name(&camera_id);
    let timestamp = epoch_ms();
    let image_dir = format!("data/camera/images/{}", camera_id);
    if let Err(error) = create_dir_all(&image_dir) {
        return (
            StatusCode::INTERNAL_SERVER_ERROR,
            Json(serde_json::json!({"error":error.to_string()})),
        );
    }

    let image_path = format!("{}/{}.jpg", image_dir, timestamp);
    if let Err(error) = std::fs::write(&image_path, &body) {
        return (
            StatusCode::INTERNAL_SERVER_ERROR,
            Json(serde_json::json!({"error":error.to_string()})),
        );
    }

    let header_value = |name: &str| {
        headers
            .get(name)
            .and_then(|value| value.to_str().ok())
            .unwrap_or("unspecified")
            .to_string()
    };
    let area = header_value("x-capture-area");
    let category = header_value("x-capture-category");
    let lighting = header_value("x-capture-lighting");

    let csv_path = "data/camera/camera_log.csv";
    let log_new = !std::path::Path::new(csv_path).exists();
    if let Ok(mut file) = OpenOptions::new().create(true).append(true).open(csv_path) {
        if log_new {
            let _ = writeln!(
                file,
                "timestamp_ms,camera_id,area,category,lighting,image_path,bytes"
            );
        }
        let _ = writeln!(
            file,
            "{},{},{},{},{},{},{}",
            timestamp,
            camera_id,
            csv_escape(&area),
            csv_escape(&category),
            csv_escape(&lighting),
            csv_escape(&image_path),
            body.len()
        );
    }

    if let Err(error) = state.db.lock().unwrap().execute(
        "INSERT INTO camera_captures
         (timestamp_ms, camera_id, area, category, lighting, image_path, bytes, content_type)
         VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, 'image/jpeg')",
        params![
            timestamp as i64,
            camera_id,
            area,
            category,
            lighting,
            image_path,
            body.len() as i64
        ],
    ) {
        return (
            StatusCode::INTERNAL_SERVER_ERROR,
            Json(serde_json::json!({"error":format!("database insert failed: {error}")})),
        );
    }

    let mut command = state.camera_command(&camera_id);
    command.capture_now = false;
    state.set_camera_command(&camera_id, command);

    (
        StatusCode::CREATED,
        Json(serde_json::json!({"stored":image_path,"timestamp_ms":timestamp,"bytes":body.len()})),
    )
}

fn csv_escape(value: &str) -> String {
    if value.contains(',') || value.contains('"') || value.contains('\n') {
        format!("\"{}\"", value.replace('"', "\"\""))
    } else {
        value.to_string()
    }
}

async fn latest_camera_image(Path(camera_id): Path<String>) -> Response {
    let camera_id = safe_name(&camera_id);
    let dir = format!("data/camera/images/{}", camera_id);
    let mut newest: Option<(u128, std::path::PathBuf)> = None;

    if let Ok(entries) = std::fs::read_dir(&dir) {
        for entry in entries.flatten() {
            let path = entry.path();
            if let Some(name) = path.file_stem().and_then(|name| name.to_str()) {
                if let Ok(timestamp) = name.parse::<u128>() {
                    if newest
                        .as_ref()
                        .map_or(true, |(newest_timestamp, _)| timestamp > *newest_timestamp)
                    {
                        newest = Some((timestamp, path));
                    }
                }
            }
        }
    }

    match newest.and_then(|(_, path)| std::fs::read(path).ok()) {
        Some(bytes) => Response::builder()
            .status(StatusCode::OK)
            .header(header::CONTENT_TYPE, "image/jpeg")
            .header(header::CACHE_CONTROL, "no-store")
            .body(Body::from(bytes))
            .unwrap(),
        None => (StatusCode::NOT_FOUND, "No image uploaded yet").into_response(),
    }
}

async fn camera_dashboard() -> Html<&'static str> {
    Html(
        r#"<!doctype html>
<html><head><meta charset="utf-8"><title>Ergeffix Camera</title><meta name="viewport" content="width=device-width"><style>
body{font-family:system-ui;background:#eef2f7;color:#172033;margin:0}main{max-width:1100px;margin:auto;padding:24px}.card{background:white;border-radius:16px;padding:18px;box-shadow:0 8px 24px #9aa6b244}img{width:100%;max-height:70vh;object-fit:contain;background:#111;border-radius:10px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}label{display:grid;gap:6px;font-weight:700}input,select,button{padding:10px;border:1px solid #ccd4e0;border-radius:8px}button{background:#155eef;color:white;font-weight:700;cursor:pointer}.row{display:flex;gap:12px;align-items:end;flex-wrap:wrap}.spacer{height:16px}
</style></head><body><main><h1>Ergeffix Camera Operations</h1><section class="card"><img id="live" alt="Latest camera image"><div class="spacer"></div><div class="grid">
<label>Camera ID<input id="camera" value="esp32-cam-room-1"></label>
<label>Area<input id="area" value="Living room"></label>
<label>Capture target<select id="category"><option>Areas in house/estate</option><option>BEE Mandate sticker</option><option>Objects in room</option><option>Lighting</option></select></label>
<label>Lighting<select id="lighting"><option>unspecified</option><option>sunlight</option><option>artificial</option></select></label>
<label>Interval (ms)<input id="interval" type="number" min="1000" max="3600000" value="15000"></label>
</div><div class="spacer"></div><div class="row"><button onclick="sendCommand(false)">Apply settings</button><button onclick="sendCommand(true)">Capture now</button><span id="status"></span></div></section></main>
<script>
const live=document.querySelector('#live'); const statusEl=document.querySelector('#status');
function refresh(){live.src='/api/camera/'+encodeURIComponent(camera.value)+'/latest.jpg?'+Date.now()}setInterval(refresh,3000); refresh();
async function sendCommand(now){const body={capture_now:now,interval_ms:Number(interval.value),area:area.value,category:category.value,lighting:lighting.value};const r=await fetch('/api/camera/'+encodeURIComponent(camera.value)+'/command',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});statusEl.textContent=r.ok?'Command sent':'Command failed';}
</script></body></html>"#,
    )
}

fn init_database(db: &Connection) -> Result<(), rusqlite::Error> {
    db.execute_batch(
        r#"
        CREATE TABLE IF NOT EXISTS camera_captures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp_ms INTEGER NOT NULL,
            camera_id TEXT NOT NULL,
            area TEXT NOT NULL,
            category TEXT NOT NULL,
            lighting TEXT NOT NULL,
            image_path TEXT NOT NULL,
            bytes INTEGER NOT NULL,
            content_type TEXT NOT NULL DEFAULT 'image/jpeg'
        );

        CREATE TABLE IF NOT EXISTS sensor_readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp_ms INTEGER NOT NULL,
            source_device TEXT NOT NULL,
            zone TEXT NOT NULL,
            temperature_c REAL,
            humidity_percent REAL,
            lux REAL,
            distance_cm REAL,
            ldr_adc INTEGER,
            raw_json TEXT,
            quality TEXT NOT NULL DEFAULT 'unknown'
        );

        CREATE TABLE IF NOT EXISTS analysis_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp_ms INTEGER NOT NULL,
            zone TEXT NOT NULL,
            model TEXT NOT NULL,
            analysis_type TEXT NOT NULL,
            result_json TEXT NOT NULL,
            source_camera_capture_id INTEGER,
            source_sensor_reading_id INTEGER
        );

        CREATE INDEX IF NOT EXISTS idx_camera_timestamp ON camera_captures(timestamp_ms);
        CREATE INDEX IF NOT EXISTS idx_sensor_timestamp ON sensor_readings(timestamp_ms);
        CREATE INDEX IF NOT EXISTS idx_sensor_zone ON sensor_readings(zone);
        "#,
    )
}

#[derive(Deserialize, Default)]
struct SensorReadingInput {
    timestamp_ms: Option<u128>,
    source_device: Option<String>,
    zone: Option<String>,
    temperature_c: Option<f64>,
    humidity_percent: Option<f64>,
    lux: Option<f64>,
    distance_cm: Option<f64>,
    ldr_adc: Option<i64>,
    raw_json: Option<serde_json::Value>,
    quality: Option<String>,
}

#[derive(Serialize)]
struct SensorReadingRecord {
    id: i64,
    timestamp_ms: i64,
    source_device: String,
    zone: String,
    temperature_c: Option<f64>,
    humidity_percent: Option<f64>,
    lux: Option<f64>,
    distance_cm: Option<f64>,
    ldr_adc: Option<i64>,
    raw_json: Option<serde_json::Value>,
    quality: String,
}

async fn upload_sensor_reading(
    State(state): State<AppState>,
    Json(input): Json<SensorReadingInput>,
) -> impl IntoResponse {
    let timestamp = input.timestamp_ms.unwrap_or(epoch_ms()) as i64;
    let source_device = input.source_device.unwrap_or_else(|| "esp32".to_string());
    let zone = input.zone.unwrap_or_else(|| "unspecified".to_string());
    let raw_json = input.raw_json.map(|value| value.to_string());
    let quality = input.quality.unwrap_or_else(|| "unknown".to_string());

    let db = state.db.lock().unwrap();
    let result = db.execute(
        "INSERT INTO sensor_readings
         (timestamp_ms, source_device, zone, temperature_c, humidity_percent, lux,
          distance_cm, ldr_adc, raw_json, quality)
         VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10)",
        params![
            timestamp,
            source_device,
            zone,
            input.temperature_c,
            input.humidity_percent,
            input.lux,
            input.distance_cm,
            input.ldr_adc,
            raw_json,
            quality,
        ],
    );

    match result {
        Ok(_) => {
            let row_id = db.last_insert_rowid();
            (
                StatusCode::CREATED,
                Json(serde_json::json!({"stored":true,"row_id":row_id,"timestamp_ms":timestamp})),
            )
        }
        Err(error) => (
            StatusCode::INTERNAL_SERVER_ERROR,
            Json(serde_json::json!({"error":error.to_string()})),
        ),
    }
}

async fn list_camera_captures(State(state): State<AppState>) -> Json<serde_json::Value> {
    let db = state.db.lock().unwrap();
    let mut statement = db
        .prepare(
            "SELECT id, timestamp_ms, camera_id, area, category, lighting, image_path, bytes
         FROM camera_captures ORDER BY timestamp_ms DESC LIMIT 100",
        )
        .unwrap();

    let captures = statement
        .query_map([], |row| {
            Ok(serde_json::json!({
                "id": row.get::<_, i64>(0)?,
                "timestamp_ms": row.get::<_, i64>(1)?,
                "camera_id": row.get::<_, String>(2)?,
                "area": row.get::<_, String>(3)?,
                "category": row.get::<_, String>(4)?,
                "lighting": row.get::<_, String>(5)?,
                "image_path": row.get::<_, String>(6)?,
                "bytes": row.get::<_, i64>(7)?
            }))
        })
        .and_then(|rows| rows.collect::<Result<Vec<_>, _>>());

    match captures {
        Ok(captures) => Json(serde_json::json!({"captures":captures,"count":captures.len()})),
        Err(error) => Json(serde_json::json!({"captures":[],"error":error.to_string()})),
    }
}

async fn list_sensor_readings(State(state): State<AppState>) -> Json<serde_json::Value> {
    let db = state.db.lock().unwrap();
    let mut statement = db
        .prepare(
            "SELECT id, timestamp_ms, source_device, zone, temperature_c, humidity_percent,
                lux, distance_cm, ldr_adc, raw_json, quality
         FROM sensor_readings ORDER BY timestamp_ms DESC LIMIT 1000",
        )
        .unwrap();

    let readings = statement
        .query_map([], |row| {
            let raw: Option<String> = row.get(9)?;
            Ok(SensorReadingRecord {
                id: row.get(0)?,
                timestamp_ms: row.get(1)?,
                source_device: row.get(2)?,
                zone: row.get(3)?,
                temperature_c: row.get(4)?,
                humidity_percent: row.get(5)?,
                lux: row.get(6)?,
                distance_cm: row.get(7)?,
                ldr_adc: row.get(8)?,
                raw_json: raw.and_then(|value| serde_json::from_str(&value).ok()),
                quality: row.get(10)?,
            })
        })
        .and_then(|rows| rows.collect::<Result<Vec<_>, _>>());

    match readings {
        Ok(readings) => Json(serde_json::json!({"readings":readings,"count":readings.len()})),
        Err(error) => Json(serde_json::json!({"readings":[],"error":error.to_string()})),
    }
}

#[tokio::main]
async fn main() {
    let _ = create_dir_all("data/camera");
    let db = Connection::open("data/ergeffix.db").expect("Could not open SQLite database");
    init_database(&db).expect("Could not initialize SQLite database");

    let state = AppState {
        commands: Arc::new(Mutex::new(HashMap::new())),
        db: Arc::new(Mutex::new(db)),
    };
    let app = Router::new()
        .route("/", get(root))
        .route("/health", get(health))
        .route("/api/status", get(status))
        .route("/camera", get(camera_dashboard))
        .route(
            "/api/camera/{camera_id}/command",
            get(get_camera_command).post(set_camera_command),
        )
        .route("/api/camera/{camera_id}/upload", post(upload_camera_image))
        .route(
            "/api/camera/{camera_id}/latest.jpg",
            get(latest_camera_image),
        )
        .route("/api/sensor/upload", post(upload_sensor_reading))
        .route("/api/camera/captures", get(list_camera_captures))
        .route("/api/sensor/readings", get(list_sensor_readings))
        .with_state(state);

    let address = SocketAddr::from(([0, 0, 0, 0], 8780));
    println!("Ergeffix Rust Backend Manager");
    println!("Listening at http://0.0.0.0:8780");
    println!("Camera dashboard: http://<server-ip>:8780/camera");

    let listener = tokio::net::TcpListener::bind(address)
        .await
        .expect("Could not bind to port 8780");
    axum::serve(listener, app)
        .await
        .expect("HTTP server failed");
}
