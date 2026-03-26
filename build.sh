#!/bin/bash
set -e
cd "$(dirname "$0")"
echo "Building ISLM_ADAS_Model.app..."
python3 -m PyInstaller ISLM_ADAS_Model.spec
echo ""
echo "Build complete. Application is in the dist/ folder."
