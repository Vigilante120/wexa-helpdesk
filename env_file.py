# Let's create the Docker Compose file first
docker_compose = """version: '3.8'

services:
  # MongoDB Database
  mongo:
    image: mongo:7.0
    container_name: wexa-mongo
    ports:
      - "27017:27017"
    environment:
      MONGO_INITDB_DATABASE: helpdesk
    volumes:
      - mongo_data:/data/db
    networks:
      - wexa-network

  # Redis for Queue Management
  redis:
    image: redis:7.2-alpine
    container_name: wexa-redis
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    networks:
      - wexa-network

  # Node.js Backend API Gateway
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: wexa-backend
    ports:
      - "8080:8080"
    environment:
      - NODE_ENV=development
      - PORT=8080
      - MONGO_URI=mongodb://mongo:27017/helpdesk
      - JWT_SECRET=wexa-super-secret-key-change-in-production
      - REDIS_URL=redis://redis:6379
      - AGENT_WORKER_URL=http://agent-worker:8000
    depends_on:
      - mongo
      - redis
    volumes:
      - ./backend:/app
      - /app/node_modules
    networks:
      - wexa-network
    command: npm run dev

  # Python FastAPI Agent Worker
  agent-worker:
    build:
      context: ./agent-worker
      dockerfile: Dockerfile
    container_name: wexa-agent
    ports:
      - "8000:8000"
    environment:
      - PYTHON_ENV=development
      - REDIS_URL=redis://redis:6379
      - MONGO_URI=mongodb://mongo:27017/helpdesk
      - STUB_MODE=true
      - OPENAI_API_KEY=
      - AUTO_CLOSE_ENABLED=true
      - CONFIDENCE_THRESHOLD=0.78
    depends_on:
      - mongo
      - redis
    volumes:
      - ./agent-worker:/app
    networks:
      - wexa-network
    command: uvicorn main:app --host 0.0.0.0 --port 8000 --reload

  # React Frontend
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    container_name: wexa-frontend
    ports:
      - "5173:5173"
    environment:
      - VITE_API_URL=http://localhost:8080/api
    depends_on:
      - backend
    volumes:
      - ./frontend:/app
      - /app/node_modules
    networks:
      - wexa-network
    command: npm run dev

volumes:
  mongo_data:
  redis_data:

networks:
  wexa-network:
    driver: bridge
"""

# Save docker-compose.yml
with open('docker-compose.yml', 'w') as f:
    f.write(docker_compose)

print("✅ Created docker-compose.yml")
print("=" * 40)
print(docker_compose[:500] + "...")