#!/bin/bash

# Synthetic Data Generation Application Setup Script

echo "🔮 Setting up Synthetic Data Generation Application..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp env.example .env
    echo "⚠️  Please edit .env file and add your API keys:"
    echo "   - GOOGLE_API_KEY (required)"
    echo "   - LANGFUSE_* keys (optional)"
    echo ""
    echo "Press Enter when you've configured the .env file..."
    read
fi

# Build and start the application
echo "🚀 Building and starting the application..."
docker-compose up --build -d

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 10

# Check if services are running
if docker-compose ps | grep -q "Up"; then
    echo "✅ Application is running!"
    echo ""
    echo "🌐 Access the application at: http://localhost:8501"
    echo "🗄️  Database is available at: localhost:5432"
    echo ""
    echo "📊 To view logs: docker-compose logs -f app"
    echo "🗄️  To view database logs: docker-compose logs -f postgres"
    echo ""
    echo "🛑 To stop the application: docker-compose down"
else
    echo "❌ Failed to start the application. Check logs with: docker-compose logs"
    exit 1
fi

