#!/bin/sh

set -e

mkdir -p /tmp/vnc-tokens

export DISPLAY=:99

Xvfb :99 -screen 0 1280x800x24 -ac -nolisten tcp \
    >/tmp/xvfb.log 2>&1 &

sleep 2

x11vnc \
    -display :99 \
    -rfbport 5900 \
    -localhost \
    -nopw \
    -forever \
    -shared \
    -quiet \
    >/tmp/x11vnc.log 2>&1 &

sleep 2

exec python bot.py￼Enter
