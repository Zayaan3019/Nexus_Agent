#!/bin/bash
set -e

# Start virtual display
Xvfb :99 -screen 0 1920x1080x24 &
export DISPLAY=:99

# Start VNC server (optional, for debugging)
if [ "$ENABLE_VNC" = "true" ]; then
    x11vnc -display :99 -forever -nopw -listen 0.0.0.0 -xkb &
fi

# Start window manager
fluxbox &

# Wait for X server
sleep 2

# Start application based on mode
if [ "$MODE" = "api" ]; then
    echo "Starting Nexus API..."
    exec python api.py
elif [ "$MODE" = "ui" ]; then
    echo "Starting Nexus UI..."
    exec streamlit run app.py --server.port 8501 --server.address 0.0.0.0
else
    echo "Starting both UI and API..."
    streamlit run app.py --server.port 8501 --server.address 0.0.0.0 &
    exec python api.py
fi
