#!/bin/bash
set -xe
python3 -m venv venv || python -m venv venv
source venv/bin/activate || source venv/Scripts/activate

pip install --no-cache-dir -r requirements.txt


pip freeze
