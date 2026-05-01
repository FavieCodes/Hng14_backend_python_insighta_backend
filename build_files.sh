#!/bin/bash
set -e
pip install -r requirements.txt --break-system-packages
python vercel_build.py