#!/bin/bash
set -e

echo "Starting Docker deployment..."

echo "Creating persistent volume and network..."
docker volume create mysql_subscriber_data >/dev/null
docker network create subscriber-network >/dev/null 2>&1 || true

echo "Launching MySQL container..."
docker rm -f subscriber-db 2>/dev/null || true
docker run -d \
  --name subscriber-db \
  --network subscriber-network \
  --env-file .env \
  -v mysql_subscriber_data:/var/lib/mysql \
  -v ./init.sql:/docker-entrypoint-initdb.d/init.sql:Z \
  mysql:8.4

echo "Waiting for MySQL to initialize..."
until docker exec subscriber-db mysqladmin ping -h 127.0.0.1 --silent; do
  sleep 2
done

echo "Building and launching Web UI container..."
docker build -t subscriber-manager .
docker rm -f subscriber-web 2>/dev/null || true
docker run -d \
  --name subscriber-web \
  --network subscriber-network \
  --env-file .env \
  -v "$(pwd)/.env:/app/.env:Z" \
  -p 5050:5000 \
  subscriber-manager

echo "Done! Open http://localhost:5050 in your browser."