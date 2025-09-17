#!/bin/bash

# Atlas Data Platform - Redis Setup Script
# ========================================
# 
# This script automates the Redis setup process for local development
# including Docker container management and validation testing.
#
# Usage:
#   ./start-redis.sh [command]
#
# Commands:
#   start    - Start Redis container (default)
#   stop     - Stop Redis container
#   restart  - Restart Redis container
#   status   - Check Redis container status
#   logs     - Show Redis container logs
#   test     - Run Redis connection tests
#   clean    - Remove Redis container and data
#   help     - Show this help message

set -e  # Exit on any error

# Configuration
CONTAINER_NAME="atlas-redis"
REDIS_PORT="6379"
REDIS_VERSION="7-alpine"
REDIS_DATA_DIR="./redis-data"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

log_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

log_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

log_error() {
    echo -e "${RED}❌ $1${NC}"
}

log_header() {
    echo -e "\n${BLUE}$1${NC}"
    echo "$(printf '=%.0s' $(seq 1 ${#1}))"
}

# Check if Docker is running
check_docker() {
    if ! docker info > /dev/null 2>&1; then
        log_error "Docker is not running. Please start Docker Desktop first."
        exit 1
    fi
}

# Check if container exists
container_exists() {
    docker ps -a --format "table {{.Names}}" | grep -q "^${CONTAINER_NAME}$"
}

# Check if container is running
container_running() {
    docker ps --format "table {{.Names}}" | grep -q "^${CONTAINER_NAME}$"
}

# Start Redis container
start_redis() {
    log_header "Starting Redis for Atlas Data Platform"
    
    check_docker
    
    if container_running; then
        log_warning "Redis container '$CONTAINER_NAME' is already running"
        show_status
        return 0
    fi
    
    if container_exists; then
        log_info "Starting existing Redis container..."
        docker start $CONTAINER_NAME
    else
        log_info "Creating new Redis container..."
        
        # Create data directory if it doesn't exist
        mkdir -p $REDIS_DATA_DIR
        
        # Run Redis container with persistence
        docker run -d \
            --name $CONTAINER_NAME \
            -p $REDIS_PORT:6379 \
            -v "$(pwd)/$REDIS_DATA_DIR:/data" \
            redis:$REDIS_VERSION \
            redis-server --appendonly yes --appendfsync everysec
    fi
    
    # Wait for Redis to be ready
    log_info "Waiting for Redis to be ready..."
    for i in {1..30}; do
        if docker exec $CONTAINER_NAME redis-cli ping > /dev/null 2>&1; then
            log_success "Redis is ready!"
            break
        fi
        if [ $i -eq 30 ]; then
            log_error "Redis failed to start within 30 seconds"
            exit 1
        fi
        sleep 1
    done
    
    show_status
}

# Stop Redis container
stop_redis() {
    log_header "Stopping Redis Container"
    
    if container_running; then
        log_info "Stopping Redis container..."
        docker stop $CONTAINER_NAME
        log_success "Redis container stopped"
    else
        log_warning "Redis container is not running"
    fi
}

# Restart Redis container
restart_redis() {
    log_header "Restarting Redis Container"
    stop_redis
    sleep 2
    start_redis
}

# Show Redis status
show_status() {
    log_header "Redis Status"
    
    if container_running; then
        log_success "Container Status: Running"
        
        # Get container info
        CONTAINER_ID=$(docker ps --filter "name=$CONTAINER_NAME" --format "{{.ID}}")
        UPTIME=$(docker ps --filter "name=$CONTAINER_NAME" --format "{{.Status}}")
        
        log_info "Container ID: $CONTAINER_ID"
        log_info "Uptime: $UPTIME"
        log_info "Port: localhost:$REDIS_PORT"
        
        # Test Redis connection
        if docker exec $CONTAINER_NAME redis-cli ping > /dev/null 2>&1; then
            log_success "Redis Connection: OK"
            
            # Get Redis info
            VERSION=$(docker exec $CONTAINER_NAME redis-cli info server | grep redis_version | cut -d: -f2 | tr -d '\r')
            MEMORY=$(docker exec $CONTAINER_NAME redis-cli info memory | grep used_memory_human | cut -d: -f2 | tr -d '\r')
            CLIENTS=$(docker exec $CONTAINER_NAME redis-cli info clients | grep connected_clients | cut -d: -f2 | tr -d '\r')
            
            log_info "Redis Version: $VERSION"
            log_info "Memory Usage: $MEMORY"
            log_info "Connected Clients: $CLIENTS"
        else
            log_error "Redis Connection: Failed"
        fi
    elif container_exists; then
        log_warning "Container Status: Stopped"
    else
        log_warning "Container Status: Not Found"
    fi
    
    echo ""
    log_info "Data Directory: $(pwd)/$REDIS_DATA_DIR"
    if [ -d "$REDIS_DATA_DIR" ]; then
        DATA_SIZE=$(du -sh "$REDIS_DATA_DIR" 2>/dev/null | cut -f1 || echo "unknown")
        log_info "Data Size: $DATA_SIZE"
    fi
}

# Show Redis logs
show_logs() {
    log_header "Redis Container Logs"
    
    if container_exists; then
        docker logs --tail 50 -f $CONTAINER_NAME
    else
        log_error "Redis container does not exist"
        exit 1
    fi
}

# Run Redis tests
run_tests() {
    log_header "Running Redis Connection Tests"
    
    if ! container_running; then
        log_error "Redis container is not running. Start it first with: $0 start"
        exit 1
    fi
    
    # Check if test script exists
    if [ ! -f "test_redis.py" ]; then
        log_error "test_redis.py not found in current directory"
        exit 1
    fi
    
    # Check if requirements are installed
    log_info "Checking Python dependencies..."
    
    if ! python3 -c "import redis, pydantic_settings" 2>/dev/null; then
        log_warning "Required Python packages not found. Installing..."
        
        if [ -f "requirements.txt" ]; then
            pip3 install -r requirements.txt
        else
            pip3 install redis pydantic-settings
        fi
    fi
    
    # Run the test script
    log_info "Running Redis tests..."
    python3 test_redis.py
}

# Clean up Redis (remove container and data)
clean_redis() {
    log_header "Cleaning Up Redis"
    
    read -p "⚠️  This will remove the Redis container and ALL data. Continue? (y/N): " -n 1 -r
    echo
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        if container_running; then
            log_info "Stopping Redis container..."
            docker stop $CONTAINER_NAME
        fi
        
        if container_exists; then
            log_info "Removing Redis container..."
            docker rm $CONTAINER_NAME
        fi
        
        if [ -d "$REDIS_DATA_DIR" ]; then
            log_info "Removing Redis data directory..."
            rm -rf "$REDIS_DATA_DIR"
        fi
        
        log_success "Redis cleanup completed"
    else
        log_info "Cleanup cancelled"
    fi
}

# Install Python dependencies
install_deps() {
    log_header "Installing Python Dependencies"
    
    if [ -f "requirements.txt" ]; then
        log_info "Installing from requirements.txt..."
        pip3 install -r requirements.txt
        log_success "Dependencies installed successfully"
    else
        log_warning "requirements.txt not found, installing basic dependencies..."
        pip3 install redis pydantic-settings
        log_success "Basic dependencies installed"
    fi
}

# Show help
show_help() {
    cat << EOF
Atlas Data Platform - Redis Setup Script

USAGE:
    $0 [COMMAND]

COMMANDS:
    start       Start Redis container (default)
    stop        Stop Redis container  
    restart     Restart Redis container
    status      Show Redis container status and info
    logs        Show Redis container logs (follow mode)
    test        Run Redis connection and functionality tests
    install     Install required Python dependencies
    clean       Remove Redis container and data (WARNING: destructive)
    help        Show this help message

EXAMPLES:
    $0              # Start Redis (default command)
    $0 start        # Start Redis explicitly
    $0 status       # Check if Redis is running
    $0 test         # Test Redis connectivity
    $0 logs         # Watch Redis logs
    $0 restart      # Restart Redis container
    $0 clean        # Remove everything (be careful!)

CONFIGURATION:
    Container Name: $CONTAINER_NAME
    Redis Port:     $REDIS_PORT
    Redis Version:  $REDIS_VERSION
    Data Directory: $REDIS_DATA_DIR

For more information, see README.md
EOF
}

# Main script logic
main() {
    local command=${1:-start}
    
    case $command in
        start)
            start_redis
            ;;
        stop)
            stop_redis
            ;;
        restart)
            restart_redis
            ;;
        status)
            show_status
            ;;
        logs)
            show_logs
            ;;
        test)
            run_tests
            ;;
        install)
            install_deps
            ;;
        clean)
            clean_redis
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            log_error "Unknown command: $command"
            echo ""
            show_help
            exit 1
            ;;
    esac
}

# Run main function with all arguments
main "$@"
