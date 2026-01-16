#!/bin/bash
# Script to build and run the RustDesk MCP server in a Docker container

set -e

# Configuration
IMAGE_NAME="rustdesk-mcp-server"
CONTAINER_NAME="rustdesk-mcp"
MCP_PORT="${MCP_PORT:-8000}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}=== RustDesk MCP Server Docker Setup ===${NC}"

# Build the Docker image
echo -e "${YELLOW}Building Docker image...${NC}"
docker build -f Dockerfile.mcp -t "$IMAGE_NAME" .

# Stop and remove existing container if it exists
if docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    echo -e "${YELLOW}Stopping existing container...${NC}"
    docker stop "$CONTAINER_NAME" 2>/dev/null || true
    docker rm "$CONTAINER_NAME" 2>/dev/null || true
fi

# Run the container in detached mode with port mapping
echo -e "${YELLOW}Starting MCP server container...${NC}"
docker run -d \
    --name "$CONTAINER_NAME" \
    --restart unless-stopped \
    -p "${MCP_PORT}:${MCP_PORT}" \
    -e MCP_PORT="$MCP_PORT" \
    "$IMAGE_NAME"

# Wait a moment for the container to start
sleep 2

# Check if the container is running
if docker ps --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    echo -e "${GREEN}✓ MCP server is running in background!${NC}"
    echo ""
    echo "Container details:"
    docker ps --filter "name=$CONTAINER_NAME" --format "table {{.ID}}\t{{.Names}}\t{{.Status}}\t{{.Ports}}"
    echo ""
    echo -e "${GREEN}=== MCP SERVER CONNECTION INFO ===${NC}"
    
    # Detect the host IP address
    if command -v hostname >/dev/null 2>&1; then
        HOST_IP=$(hostname -I 2>/dev/null | awk '{print $1}')
    else
        HOST_IP="127.0.0.1"
    fi
    
    echo ""
    echo -e "${YELLOW}Connect to MCP server at:${NC}"
    echo -e "  ${GREEN}http://${HOST_IP}:${MCP_PORT}${NC}"
    echo ""
    echo "Or use localhost for local connections:"
    echo -e "  ${GREEN}http://127.0.0.1:${MCP_PORT}${NC}"
    echo ""
    echo "MCP Server endpoints:"
    echo "  - SSE endpoint: http://${HOST_IP}:${MCP_PORT}/sse"
    echo "  - Messages endpoint: http://${HOST_IP}:${MCP_PORT}/messages/"
    echo "  - Streamable HTTP: http://${HOST_IP}:${MCP_PORT}/mcp"
    echo ""
    echo "To view logs:"
    echo "  docker logs -f $CONTAINER_NAME"
    echo ""
    echo "To stop the server:"
    echo "  docker stop $CONTAINER_NAME"
    echo ""
    echo "To start the server again:"
    echo "  docker start $CONTAINER_NAME"
else
    echo -e "${RED}✗ Failed to start container${NC}"
    echo "Check logs with: docker logs $CONTAINER_NAME"
    exit 1
fi
