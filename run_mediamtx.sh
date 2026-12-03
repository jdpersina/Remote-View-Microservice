#!/bin/bash
# This script loads camera addresses from .env, then starts MediaMTX.
cd "$(dirname "$0")"
if [ -f .env ]; then
    set -a
    source .env
    set +a
fi
exec ./mediamtx mediamtx.yml
