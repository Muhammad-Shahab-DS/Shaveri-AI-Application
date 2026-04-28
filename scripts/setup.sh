#!/bin/bash
# First-time server setup for Shaveri AI on Oracle Cloud VM
set -e

echo "=== Shaveri AI - Server Setup ==="
echo ""

# Update system
echo "1. Updating system packages..."
sudo apt-get update && sudo apt-get upgrade -y

# Install Docker
echo "2. Installing Docker..."
if ! command -v docker &> /dev/null; then
    curl -fsSL https://get.docker.com -o get-docker.sh
    sudo sh get-docker.sh
    sudo usermod -aG docker $USER
    rm get-docker.sh
    echo "Docker installed successfully"
else
    echo "Docker already installed"
fi

# Install Docker Compose
echo "3. Installing Docker Compose..."
if ! command -v docker-compose &> /dev/null; then
    sudo apt-get install -y docker-compose-plugin
    echo "Docker Compose installed"
else
    echo "Docker Compose already installed"
fi

# Install Certbot for SSL
echo "4. Installing Certbot..."
if ! command -v certbot &> /dev/null; then
    sudo apt-get install -y certbot
    echo "Certbot installed"
else
    echo "Certbot already installed"
fi

# Create directories
echo "5. Creating directories..."
sudo mkdir -p /var/shaveri/uploads/tenants
sudo mkdir -p /var/shaveri/logs
sudo chown -R $USER:$USER /var/shaveri

# Setup .env file
echo "6. Setting up environment..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env from .env.example"
    echo "⚠ IMPORTANT: Edit .env with your actual configuration!"
else
    echo ".env already exists"
fi

# SSL Certificate
echo ""
echo "7. SSL Certificate Setup"
echo "   Run the following command with your domain:"
echo "   sudo certbot certonly --standalone -d shaveri.ai -d www.shaveri.ai"
echo "   Then copy certs to docker/nginx/ssl/"
echo ""

# Build and start
echo "8. Building Docker images..."
cd docker
docker compose build

echo ""
echo "=== Setup Complete ==="
echo ""
echo "Next steps:"
echo "  1. Edit .env with your MongoDB, API keys, and other configuration"
echo "  2. Run: python scripts/seed_admin.py"
echo "  3. Setup SSL: sudo certbot certonly --standalone -d yourdomain.com"
echo "  4. Copy SSL certs: cp /etc/letsencrypt/live/yourdomain.com/*.pem docker/nginx/ssl/"
echo "  5. Start services: cd docker && docker compose up -d"
echo "  6. Access dashboard at https://yourdomain.com"
echo ""
