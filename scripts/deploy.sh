#!/bin/bash
# Zero-downtime deploy script for Shaveri AI
set -e

echo "=== Shaveri AI - Deployment ==="
echo "$(date)"
echo ""

DEPLOY_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$DEPLOY_DIR"

# Pull latest code
echo "1. Pulling latest code..."
git pull origin main

# Build new images
echo "2. Building Docker images..."
cd docker
docker compose build

# Rolling restart
echo "3. Restarting services..."

# Restart backend (zero-downtime with multiple workers)
docker compose up -d --no-deps backend
echo "   Backend restarted"

# Restart AI service
docker compose up -d --no-deps ai_service
echo "   AI Service restarted"

# Restart Celery workers
docker compose up -d --no-deps celery_worker celery_beat
echo "   Celery workers restarted"

# Reload Nginx (no downtime)
docker compose exec nginx nginx -s reload 2>/dev/null || docker compose up -d --no-deps nginx
echo "   Nginx reloaded"

# Health check
echo ""
echo "4. Health checks..."
sleep 3

BACKEND_HEALTH=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health 2>/dev/null || echo "000")
AI_HEALTH=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8001/health 2>/dev/null || echo "000")

echo "   Backend: $BACKEND_HEALTH"
echo "   AI Service: $AI_HEALTH"

if [ "$BACKEND_HEALTH" = "200" ] && [ "$AI_HEALTH" = "200" ]; then
    echo ""
    echo "=== Deployment Successful ==="
else
    echo ""
    echo "⚠ Some services may not be healthy. Check logs:"
    echo "   docker compose logs --tail=50 backend"
    echo "   docker compose logs --tail=50 ai_service"
fi

echo ""
echo "Deploy completed at $(date)"
