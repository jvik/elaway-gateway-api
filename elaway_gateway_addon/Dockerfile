FROM jvik/elaway-gateway-api:latest

# Installer jq for å kunne lese Home Assistant sin konfigurasjonsfil
USER root
RUN apt-get update && apt-get install -y jq && rm -rf /var/lib/apt/lists/*

EXPOSE 3000

# Vi henter variablene direkte fra /data/options.json, eksporterer dem, 
# går til riktig mappe (/app) og starter appen din
CMD [ "/bin/sh", "-c", "\
export ELAWAY_USER=$(jq --raw-output '.elaway_user' /data/options.json) && \
export ELAWAY_PASSWORD=$(jq --raw-output '.elaway_password' /data/options.json) && \
export ELAWAY_CLIENT_ID=$(jq --raw-output '.elaway_client_id' /data/options.json) && \
export ELAWAY_CLIENT_SECRET=$(jq --raw-output '.elaway_client_secret' /data/options.json) && \
export CLIENT_ID=$(jq --raw-output '.client_id' /data/options.json) && \
export PORT=$(jq --raw-output '.port' /data/options.json) && \
cd /app && node dist/main.js" ]
