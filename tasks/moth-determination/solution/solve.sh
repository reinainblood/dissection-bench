#!/bin/bash
set -eu
cd /app && python3 "$(dirname "$0")/oracle.py"
