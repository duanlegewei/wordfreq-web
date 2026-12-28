#!/usr/bin/env bash
set -e
PORT="${PORT:-8501}"
exec python -m streamlit run app.py \
  --server.port "$PORT" \
  --server.address 0.0.0.0 \
  --server.headless true \
  --browser.gatherUsageStats false \
  --server.enableXsrfProtection=false \
  --server.enableCORS=false
