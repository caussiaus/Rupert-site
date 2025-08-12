#!/bin/bash

echo "🚀 Enhanced Rupert Agentic System - Deployment Script"
echo "===================================================="

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 is not installed. Please install Python3 first."
    exit 1
fi

# Create necessary directories
echo "📁 Creating necessary directories..."
mkdir -p logs data cache

# Check if virtual environment exists
if [ ! -d "rupert_env" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv rupert_env
fi

# Activate virtual environment and install dependencies
echo "📦 Installing dependencies..."
source rupert_env/bin/activate
pip install flask flask-cors redis requests numpy pandas

# Set environment variables
export GOOGLE_API_KEY="AIzaSyCLHlPGHP2kQfNxq0uuezz9dolBRE89ZwQ"
export GOOGLE_SEARCH_ENGINE_ID="25b9baa0890084ebb"

echo "🔧 Environment variables set:"
echo "   - GOOGLE_API_KEY: ${GOOGLE_API_KEY:0:10}..."
echo "   - GOOGLE_SEARCH_ENGINE_ID: $GOOGLE_SEARCH_ENGINE_ID"

# Stop any existing processes
echo "🛑 Stopping existing processes..."
pkill -f "python app.py" || true

# Start the application
echo "🚀 Starting Enhanced Rupert application..."
python app.py &
APP_PID=$!

# Wait for application to start
echo "⏳ Waiting for application to start..."
sleep 5

# Test the application
echo "🧪 Testing the application..."
curl -f http://localhost:8000/health || {
    echo "❌ Health check failed"
    kill $APP_PID 2>/dev/null || true
    exit 1
}

echo ""
echo "✅ Enhanced Rupert Agentic System deployed successfully!"
echo ""
echo "🌐 Access your application at:"
echo "   - Main Application: http://localhost:8000"
echo "   - Health Check: http://localhost:8000/health"
echo "   - System Status: http://localhost:8000/api/system/status"
echo ""
echo "📊 API Endpoints:"
echo "   - Research Analysis: POST http://localhost:8000/api/analyze"
echo "   - Data Sources: GET http://localhost:8000/api/data_sources"
echo "   - Analysis Types: GET http://localhost:8000/api/analysis_types"
echo ""
echo "📈 System Features:"
echo "   ✅ Google Custom Search integration"
echo "   ✅ SEC EDGAR data integration"
echo "   ✅ Multi-analysis type support"
echo "   ✅ Dynamic configuration system"
echo "   ✅ Hierarchical data source fallback"
echo "   ✅ Zero hardcoded limitations"
echo ""
echo "🎯 Ready for testing!"
echo ""
echo "🔧 Management Commands:"
echo "   - Stop application: pkill -f 'python app.py'"
echo "   - View logs: tail -f logs/rupert_app.log"
echo "   - Restart: ./scripts/deploy.sh"
echo ""
echo "Press Ctrl+C to stop the application"
echo "Application PID: $APP_PID"

# Keep the script running
wait $APP_PID 