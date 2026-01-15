# 🤖 Enterprise AI Customer Service RAG System

A production-ready intelligent customer service system built with Retrieval-Augmented Generation (RAG) architecture, featuring local LLM integration, hybrid retrieval strategy, and comprehensive monitoring.

## 🚀 Key Features

- **🧠 Hybrid RAG Architecture**: Combines exact database queries with vector similarity search
- **📊 High Performance**: 200+ QPS, <500ms P99 latency
- **🏠 Local LLM**: Ollama integration for data privacy
- **⚡ Real-time Caching**: Redis-powered multi-layer caching
- **📈 Complete Monitoring**: Prometheus + Grafana + LangSmith tracing
- **🌐 Modern UI**: React TypeScript frontend with real-time chat
- **🐳 Container Ready**: Full Docker Compose deployment

## 🏗️ Architecture
┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│ Frontend │────│ Nginx │────│ FastAPI │
│ React │ │ Load Balancer│ │ Backend │
└─────────────┘ └─────────────┘ └─────────────┘
│
┌─────────────────────────┼─────────────────────────┐
│ │ │
┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│ PostgreSQL │ │ ChromaDB │ │ Redis │
│ Database │ │ Vector Store│ │ Cache │
└─────────────┘ └─────────────┘ └─────────────┘
│
┌─────────────┐
│ Ollama │
│ Local LLM │
└─────────────┘

## 🛠️ Tech Stack

**Backend:**
- FastAPI (Python 3.10+)
- SQLAlchemy + PostgreSQL
- ChromaDB (Vector Database)
- Redis (Caching)
- Ollama (Local LLM)

**Frontend:**
- React 18 + TypeScript
- Modern CSS with responsive design
- Real-time chat interface

**Monitoring & DevOps:**
- Prometheus (Metrics)
- Grafana (Dashboards)
- LangSmith (AI Tracing)
- Docker + Docker Compose
- Nginx (Load Balancing)

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- Docker & Docker Compose
- PostgreSQL
- Redis
- Ollama

### 1. Clone Repository

```bash
git clone https://github.com/yourusername/intelligent-customer-service.git
cd intelligent-customer-service
2. Setup Backend
bash

Collapse
Save
Copy
1
2
3
4
5
6
7
8
9
10
# Create conda environment
conda create -n customer-service python=3.10 -y
conda activate customer-service

# Install dependencies
pip install -r requirements.txt

# Setup environment variables
cp .env.example .env
# Edit .env with your configurations
3. Setup Database
bash

Collapse
Save
Copy
1
2
3
4
5
6
7
8
9
# Start PostgreSQL and Redis
brew services start postgresql
brew services start redis

# Create database
createdb customer_service

# Initialize database
python init_database.py
4. Setup Ollama
bash

Collapse
Save
Copy
1
2
3
4
5
6
7
# Install and start Ollama
brew install ollama
ollama serve

# Pull required models
ollama pull llama3.2:3b
ollama pull nomic-embed-text
5. Start Backend
bash

Collapse
Save
Copy
1
python -m app.main
Backend will be available at http://localhost:8000

6. Setup Frontend
bash

Collapse
Save
Copy
1
2
3
cd frontend
npm install
npm start
Frontend will be available at http://localhost:3000

🐳 Docker Deployment
For production deployment with full monitoring stack:

bash

Collapse
Save
Copy
1
2
3
4
5
# Deploy with Docker Compose
./deploy.sh

# Or manually
docker-compose up --build -d
Services:

Frontend: http://localhost
API: http://localhost:8000
Grafana: http://localhost:3000 (admin/admin)
Prometheus: http://localhost:9090
📊 API Documentation
Once running, visit:

API Docs: http://localhost:8000/docs
Health Check: http://localhost:8000/api/v1/health
Metrics: http://localhost:8000/metrics
Main Endpoints
bash

Collapse
Save
Copy
1
2
3
4
5
6
7
8
9
10
11
12
13
14
15
16
17
# Chat with the AI
POST /api/v1/chat
{
  "query": "How do I check my order status?",
  "session_id": "optional-session-id"
}

# Get system stats
GET /api/v1/chat/stats

# Submit feedback
POST /api/v1/chat/feedback
{
  "session_id": "session-id",
  "satisfaction_score": 1,
  "comments": "Helpful response"
}
🔧 Configuration
Key configuration options in .env:

env

Collapse
Save
Copy
1
2
3
4
5
6
7
8
9
10
11
12
13
14
15
16
17
18
# Database
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/customer_service

# Redis
REDIS_URL=redis://localhost:6379/0

# Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:3b
OLLAMA_EMBEDDING_MODEL=nomic-embed-text

# Performance
SIMILARITY_THRESHOLD=0.5
MAX_RETRIEVAL_DOCS=5
REDIS_TTL=3600

# Monitoring (Optional)
LANGSMITH_API_KEY=your_key_here
📈 Monitoring
The system includes comprehensive monitoring:

Prometheus Metrics: Request latency, success rates, cache hit rates
Grafana Dashboards: System health, performance metrics
LangSmith Tracing: AI conversation flows and retrieval analysis
Health Checks: Automated service health monitoring
🧪 Development
Running Tests
bash

Collapse
Save
Copy
1
2
3
4
5
6
# Backend tests
python -m pytest

# Frontend tests
cd frontend
npm test
Code Structure

Collapse

Run
Save
Copy
1
2
3
4
5
6
7
8
9
10
├── app/
│   ├── api/          # FastAPI routes and middleware
│   ├── config/       # Configuration management
│   ├── data/         # Database models and vector storage
│   ├── retrieval/    # RAG retrieval logic
│   ├── services/     # Business logic and RAG pipeline
│   └── monitoring/   # Metrics and tracing
├── frontend/         # React TypeScript frontend
├── docker/          # Docker configurations
└── docs/            # Documentation
🤝 Contributing
Fork the repository
Create a feature branch (git checkout -b feature/amazing-feature)
Commit your changes (git commit -m 'Add amazing feature')
Push to the branch (git push origin feature/amazing-feature)
Open a Pull Request
📝 License
This project is licensed under the MIT License - see the LICENSE file for details.

🙏 Acknowledgments
Ollama for local LLM inference
ChromaDB for vector storage
LangChain for RAG framework
FastAPI for the API framework
