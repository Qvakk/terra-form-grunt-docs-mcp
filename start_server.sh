#!/bin/bash

# Start script for MCP Server on Unix-like systems

echo "Starting Terragrunt/Terraform Docs MCP Server..."
echo "================================================="

# Check if Python is installed
if ! command -v python3 &> /dev/null
then
    echo "Error: Python is not installed or not in PATH"
    echo "Please install Python 3.14 or later"
    exit 1
fi

# Check if requirements are installed
echo "Checking dependencies..."
if ! python3 -c "import fastapi" 2>/dev/null; then
    echo "Installing dependencies..."
    pip install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "Error: Failed to install dependencies"
        exit 1
    fi
fi

# Start the server
echo "Starting server..."
python3 -m app.main