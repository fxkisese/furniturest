# Furniture Intelligence Engine

An enterprise-grade AI-powered furniture inventory management and e-commerce platform.

## Project Structure

```
Furniture-Intelligence/
├── frontend/          # React/Next.js admin dashboard and storefront
├── backend/           # Node.js API, services, database layer
├── ai/                # Python AI pipeline (vision, LLM, embeddings, training)
├── analytics/         # Analytics aggregation and reporting services
├── inventory/         # Inventory and warehouse management service
├── recommendation/    # Recommendation engine (vector similarity)
├── reports/           # Scheduled report generation
├── datasets/          # Training datasets and label files
├── documentation/     # Architecture and API docs
└── docker/            # Docker and docker-compose configuration
```

## Quick Start

```bash
# 1. Copy environment files
cp .env.example .env

# 2. Start all services
docker-compose up -d

# 3. Run database migrations
cd backend && npm run db:migrate

# 4. Seed reference data
cd backend && npm run db:seed

# 5. Start the AI pipeline
cd ai && python -m uvicorn inference.main:app --reload
```

## Tech Stack

| Layer         | Technology                              |
|---------------|-----------------------------------------|
| Frontend      | Next.js 14, React 18, TypeScript        |
| Backend API   | Node.js, Express, TypeScript            |
| AI Pipeline   | Python 3.11, FastAPI, PyTorch           |
| Vision Models | YOLOv8, CLIP, Depth Anything v2, SAM   |
| LLM           | Gemini 1.5 Pro / GPT-4o                 |
| Databases     | PostgreSQL, MongoDB, Redis, Pinecone    |
| Storage       | AWS S3 + CloudFront CDN                 |
| Event Bus     | Apache Kafka                            |
| Container     | Docker + Kubernetes                     |

## Documentation

- [Architecture Design](./documentation/architecture.md)
- [Database Schema](./documentation/database-schema.md)
- [AI Engine Design](./documentation/ai-engine.md)
- [API Reference](./documentation/api-reference.md)
- [Upload Workflow](./documentation/upload-workflow.md)
- [Deployment Guide](./documentation/deployment.md)
