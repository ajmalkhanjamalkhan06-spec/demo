#!/bin/bash
# Start FastAPI backend in the background
python backend/server.py &
# Wait a few seconds for it to boot
sleep 5
# Start Streamlit frontend
streamlit run frontend/app.py --server.port 7860 --server.address 0.0.0.0
