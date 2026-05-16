FROM jvik/elaway-gateway-api:latest

EXPOSE 3000

CMD [ "/bin/sh", "-c", "export ELAWAY_USER=$(bashio::config 'elaway_user') && export ELAWAY_PASSWORD=$(bashio::config 'elaway_password') && export ELAWAY_CLIENT_ID=$(bashio::config 'elaway_client_id') && export ELAWAY_CLIENT_SECRET=$(bashio::config 'elaway_client_secret') && export CLIENT_ID=$(bashio::config 'client_id') && export PORT=$(bashio::config 'port') && node dist/main.js" ]
