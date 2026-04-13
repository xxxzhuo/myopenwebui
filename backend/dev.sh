export CORS_ALLOW_ORIGIN="http://localhost:2888;http://localhost:8765"
PORT="${PORT:-8765}"
uvicorn open_webui.main:app --port $PORT --host 0.0.0.0 --forwarded-allow-ips '*' --reload
