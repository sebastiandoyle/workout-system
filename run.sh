#!/bin/bash
# Run the Workout Generator web app

cd "$(dirname "$0")"

# Activate virtual environment
source venv/bin/activate

# Start the Flask server
echo "Starting Workout Generator at http://localhost:5050"
python3 app.py
