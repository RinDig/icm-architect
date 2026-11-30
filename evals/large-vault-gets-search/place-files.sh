#!/usr/bin/env bash
set -eu
python3 "$(dirname "$0")/files/make_vault.py" ops-notes 1500
