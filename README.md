# Redis Setup

# Redis Setup for Atlas Data Platform

This folder contains everything you need to set up Redis locally for your Atlas Data Platform development environment.

## 📋 Prerequisites

- **Docker**: Make sure Docker Desktop is installed and running
- **Python 3.11+**: For running the test script
- **Terminal/Command Line**: Access to bash/zsh

## 🚀 Quick Start

### 1. Start Docker Desktop
```bash
# On macOS
open -a Docker

# On Windows
# Start Docker Desktop from the Start menu

# On Linux
sudo systemctl start docker
```

### 2. Run Redis Container
```bash
# Navigate to the redis-setup directory
cd redis-setup

# Run the setup script (or copy the command below)
./start-redis.sh

# Or run manually:
docker run -d \
  --name atlas-redis \
  -p 6379:6379 \
  -v atlas_redis_data:/data \
  redis:7-alpine \
  redis-server --appendonly yes --maxmemory 512mb --maxmemory-policy allkeys-lru
```

### 3. Verify Redis is Running
```bash
# Check container status
docker ps | grep atlas-redis

# Test Redis connection
docker exec -it atlas-redis redis-cli ping
# Should respond with: PONG
```

### 4. Install Python Dependencies
```bash
# Install required packages
pip install -r requirements.txt

# Or with conda
conda install redis-py pydantic-settings -c conda-forge
```

### 5. Test Atlas Integration
```bash
# Copy environment file
cp .env.example .env

# Run the test script
python test_redis.py
```

## 🐳 Docker Commands Reference

### Start Redis
```bash
docker run -d \
  --name atlas-redis \
  -p 6379:6379 \
  -v atlas_redis_data:/data \
  redis:7-alpine \
  redis-server --appendonly yes --maxmemory 512mb --maxmemory-policy allkeys-lru
```

### Stop Redis
```bash
docker stop atlas-redis
```

### Start Existing Container
```bash
docker start atlas-redis
```

### Remove Container (will lose data)
```bash
docker stop atlas-redis
docker rm atlas-redis
docker volume rm atlas_redis_data  # Optional: removes persisted data
```

### View Redis Logs
```bash
docker logs atlas-redis
```

### Connect to Redis CLI
```bash
docker exec -it atlas-redis redis-cli
```

### Monitor Redis
```bash
# Real-time monitoring
docker exec -it atlas-redis redis-cli monitor

# Get info
docker exec -it atlas-redis redis-cli info

# Check memory usage
docker exec -it atlas-redis redis-cli info memory
```

## ⚙️ Redis Configuration Explained

The Redis container is configured with these optimizations for Atlas:

```bash
--appendonly yes                    # Enable persistence (data survives restarts)
--maxmemory 512mb                   # Limit memory usage to 512MB
--maxmemory-policy allkeys-lru      # Evict least recently used keys when full
```

### Port Mapping
- **Host Port**: 6379 (accessible from your machine)
- **Container Port**: 6379 (Redis standard port)

### Data Persistence
- **Volume**: `atlas_redis_data` stores Redis data
- **Location**: Docker manages the volume location
- **Backup**: Data persists across container restarts

## 🔧 Atlas Configuration

Your Atlas application connects to Redis using these environment variables:

```properties
# Basic Redis connection
REDIS_URL=redis://localhost:6379

# Celery job queue (uses Redis database 0)
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

## 🧪 Testing Redis

The `test_redis.py` script validates:

1. **Basic Connection**: PING/PONG test
2. **Data Operations**: SET/GET operations
3. **Rate Limiting**: Sorted set operations (used by middleware)
4. **Job Queues**: List operations (used by Celery)
5. **Memory Usage**: Current Redis memory consumption

## 🚨 Troubleshooting

### Docker Issues
```bash
# Check if Docker is running
docker --version
docker ps

# Restart Docker Desktop (macOS/Windows)
# Or restart Docker service (Linux)
sudo systemctl restart docker
```

### Port Already in Use
```bash
# Check what's using port 6379
lsof -i :6379

# Stop conflicting Redis instance
brew services stop redis  # If installed via Homebrew
```

### Container Won't Start
```bash
# Check Docker logs
docker logs atlas-redis

# Remove and recreate container
docker stop atlas-redis
docker rm atlas-redis
# Then run the start command again
```

### Connection Refused
```bash
# Ensure Redis container is running
docker ps | grep atlas-redis

# Check container logs
docker logs atlas-redis

# Test with Redis CLI
docker exec -it atlas-redis redis-cli ping
```

## 🌐 Production Deployment

For production, consider these Redis hosting options:

### AWS ElastiCache
```properties
REDIS_URL=redis://atlas-cache.abc123.cache.amazonaws.com:6379
```

### Google Cloud Memorystore
```properties
REDIS_URL=redis://10.1.2.3:6379
```

### Azure Cache for Redis
```properties
REDIS_URL=redis://:access-key@atlas-cache.redis.cache.windows.net:6380
```

## 📊 Redis Usage in Atlas

Redis powers these Atlas features:

- **🚦 Rate Limiting**: Tracks API request limits per user/IP
- **⚡ Caching**: Stores metadata and query results
- **🔄 Job Queues**: Manages background data processing tasks
- **📈 Session Storage**: Handles user authentication state
- **🔍 Request Deduplication**: Prevents duplicate operations

## 🧹 Cleanup

To completely remove Redis setup:

```bash
# Stop and remove container
docker stop atlas-redis
docker rm atlas-redis

# Remove volume (optional - will delete all data)
docker volume rm atlas_redis_data

# Remove Redis image (optional)
docker rmi redis:7-alpine
```
# redis_setup
