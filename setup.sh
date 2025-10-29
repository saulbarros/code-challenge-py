#!/bin/bash
# Setup script VENV and Dependencies installation
set -e
if [ ! -d "venv" ]; then
    echo "Create virtual environment"
    python3 -m venv venv
else
    echo "Venv already exists"
fi
source venv/bin/activate
pip install --upgrade pip
echo "Installing requirements/dep"
pip install -r requirements.txt

echo ""
echo "Setup complete"
echo "Virtual environment is activated"
