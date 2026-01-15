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

## 🏗️ Architecture
Frontend (React) → Nginx → FastAPI Backend → Database Layer
↓
RAG Pipeline
↓
┌─────────┬─────────┐
↓ ↓ ↓
PostgreSQL ChromaDB Redis
(Orders) (Vectors) (Cache)
↓
Ollama LLM
↓
AI Response

## Quick Start

### Prerequisites
- Python 3.10+, Node.js 18+
- PostgreSQL, Redis, Ollama

### Setup
```bash
# Backend
conda create -n customer-service python=3.10 -y
conda activate customer-service
pip install -r requirements.txt

# Database
createdb customer_service
python init_database.py

# Ollama models
ollama pull llama3.2:3b
ollama pull nomic-embed-text

# Start services
python -m app.main          # Backend: http://localhost:8000
cd frontend && npm install && npm start  # Frontend: http://localhost:3000
