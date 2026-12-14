#!/usr/bin/env bash
set -eu
python3 desk.py 8220 & P=$!
trap 'kill $P' EXIT
sleep .5
node checkdesk.js
