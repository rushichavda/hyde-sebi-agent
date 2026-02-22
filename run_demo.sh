#!/bin/bash
# Quick start script for Streamlit demo

echo "🚀 Starting SEBI Reference Extraction Demo..."
echo ""
echo "Opening browser at http://localhost:8501"
echo "Press Ctrl+C to stop the demo"
echo ""

# Activate venv and run
source .venv/bin/activate
streamlit run app.py
