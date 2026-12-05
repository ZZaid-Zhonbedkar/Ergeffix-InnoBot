# Ergeffix MCP database server

This server reads the persistent SQLite capture database and exposes it to MCP clients and Jupyter notebooks.

## Tools

- `database_summary`
- `list_camera_captures`
- `list_sensor_readings`
- `get_latest_zone_state`
- `get_capture_image`
- `export_sensor_csv`

## Run

```sh
"venv/bin/python" python/mcp_server/database_server.py
```

The server uses stdio transport. The database path is `data/ergeffix.db` relative to the project root.
