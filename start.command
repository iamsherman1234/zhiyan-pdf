#!/bin/bash
cd "$(dirname "$0")" || exit 1
PORT=8765
echo "Starting Zhiyan PDF Local Workbench (http://127.0.0.1:${PORT})..."
(sleep 1.2 && open "http://127.0.0.1:${PORT}") &
exec python3 server.py --host 127.0.0.1 --port "${PORT}"
