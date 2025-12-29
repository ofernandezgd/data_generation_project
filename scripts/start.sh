#!/bin/bash

# Synthetic Data Generation Application - Quick Start
# This script will help you get the application running quickly

echo "🔮 Synthetic Data Generation Application"
echo "========================================"
echo ""

# Check if we're in the right directory
if [ ! -f "app.py" ]; then
    echo "❌ Error: Please run this script from the Synthetic_Data_Generation directory"
    echo "   Current directory: $(pwd)"
    exit 1
fi

echo "✅ Found application files"
echo ""

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "📝 Creating .env file from template..."
    cp env.example .env
    echo ""
    echo "⚠️  IMPORTANT: You need to configure your API keys!"
    echo ""
    echo "Please edit the .env file and add your Google Gemini API key:"
    echo "   GOOGLE_API_KEY=your_actual_api_key_here"
    echo ""
    echo "You can get your API key from: https://aistudio.google.com/app/apikey"
    echo ""
    read -p "Press Enter when you've configured the .env file..."
    echo ""
fi

# Check if Docker is available
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first:"
    echo "   https://docs.docker.com/get-docker/"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first:"
    echo "   https://docs.docker.com/compose/install/"
    exit 1
fi

echo "✅ Docker and Docker Compose are available"
echo ""

# Check if API key is configured
if grep -q "your_gemini_api_key_here" .env 2>/dev/null; then
    echo "⚠️  Warning: You still need to configure your API key in .env file"
    echo "   Please edit .env and replace 'your_gemini_api_key_here' with your actual key"
    echo ""
    read -p "Press Enter when you've configured the API key..."
    echo ""
fi

echo "🚀 Starting the application..."
echo "   This may take a few minutes on first run..."
echo ""

# Start the application
docker-compose up --build -d

# Wait for services to start
echo "⏳ Waiting for services to start..."
sleep 15

# Check if services are running
if docker-compose ps | grep -q "Up"; then
    echo ""
    echo "🎉 Application is running successfully!"
    echo ""
    echo "🌐 Access the application at: http://localhost:8501"
    echo "🗄️  Database is available at: localhost:5432"
    echo ""
    echo "📊 Quick Start Guide:"
    echo "   1. Open http://localhost:8501 in your browser"
    echo "   2. Go to 'Data Generation' tab"
    echo "   3. Upload sample_schema.sql or paste DDL manually"
    echo "   4. Click 'Generate Data'"
    echo "   5. Try the 'Talk to your Data' tab for queries"
    echo ""
    echo "📚 Documentation:"
    echo "   • README.md - Complete documentation"
    echo "   • QUICKSTART.md - Quick start guide"
    echo "   • TESTING.md - Testing procedures"
    echo "   • DEPLOYMENT.md - Deployment guide"
    echo ""
    echo "🛠️  Useful Commands:"
    echo "   • View logs: docker-compose logs -f app"
    echo "   • Stop app: docker-compose down"
    echo "   • Restart: docker-compose restart"
    echo ""
    echo "🆘 Need Help?"
    echo "   • Check TESTING.md for troubleshooting"
    echo "   • Review README.md for detailed instructions"
    echo ""
else
    echo ""
    echo "❌ Failed to start the application"
    echo ""
    echo "🔍 Troubleshooting:"
    echo "   1. Check if port 8501 is available"
    echo "   2. Verify your API key is correct"
    echo "   3. Check logs: docker-compose logs"
    echo ""
    echo "📞 Common Issues:"
    echo "   • Port conflict: Change port in docker-compose.yml"
    echo "   • API key error: Check .env file configuration"
    echo "   • Database error: Restart with 'docker-compose down && docker-compose up --build'"
    echo ""
    exit 1
fi

echo "✨ Setup complete! Enjoy generating synthetic data! 🎉"

