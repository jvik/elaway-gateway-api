#!/bin/sh

echo "Henter konfigurasjon fra Home Assistant..."
export ELAWAY_USER=$(jq --raw-output '.elaway_user' /data/options.json)
export ELAWAY_PASSWORD=$(jq --raw-output '.elaway_password' /data/options.json)
export ELAWAY_CLIENT_ID=$(jq --raw-output '.elaway_client_id' /data/options.json)
export ELAWAY_CLIENT_SECRET=$(jq --raw-output '.elaway_client_secret' /data/options.json)
export CLIENT_ID=$(jq --raw-output '.client_id' /data/options.json)
export PORT=$(jq --raw-output '.port' /data/options.json)

echo "Starter Elaway Gateway API med originale Docker-innstillinger..."

# Dette trikset henter den opprinnelige kommandoen som imaget ditt ble født med!
if [ -n "$@" ]; then
    exec "$@"
else
    # Hvis imaget bruker en standard CMD/Entrypoint i bakgrunnen
    exec npm start 2>/dev/null || exec node index.js 2>/dev/null || exec node dist/main.js
fi
