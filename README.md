# AI Search

A vector-based search application using Qdrant vector database.

## Project Structure

```
ai-search/
├── bin/                 # Executables
│   └── qdrant          # Qdrant binary
├── config/             # Configuration files
│   └── qdrant/         # Qdrant configuration
│       └── config.yaml
├── data/               # Data storage
│   └── qdrant/         # Qdrant vector data
├── scripts/            # Utility scripts
│   ├── start-qdrant.sh # Start Qdrant server
│   └── stop-qdrant.sh  # Stop Qdrant server
├── docs/               # Documentation
├── docker-compose.yml  # Docker setup (alternative)
├── Makefile           # Project commands
└── README.md          # This file
```

## Quick Start

### Prerequisites
- Docker and Docker Compose installed on your system
- Python 3.8+ for the FastAPI application

### Start Qdrant Database

**Option 1: Using Docker (Recommended)**
```bash
docker run -p 6333:6333 -p 6334:6334 \
    -v $(pwd)/storage:/qdrant/storage:z \
    qdrant/qdrant
```

**Option 2: Using Docker Compose**
Create a `docker-compose.yml` file and run:
```bash
docker-compose up -d
```

**Option 3: Using Qdrant Binary**
If you have the Qdrant binary installed:
```bash
./bin/qdrant
```

### Stop Qdrant Server

**If using Docker run command:**
```bash
# Find the Qdrant container
docker ps | grep qdrant

# Stop the container (replace CONTAINER_ID with actual ID)
docker stop CONTAINER_ID

# Or stop all Qdrant containers
docker ps -q --filter ancestor=qdrant/qdrant | xargs docker stop
```

**If using Docker Compose:**
```bash
docker-compose down
```

**If using Qdrant Binary:**
```bash
# Find the Qdrant process
ps aux | grep qdrant | grep -v grep

# Kill the process (replace PID with actual process ID)
kill PID

# Or forcefully kill if needed
kill -9 PID

# Or use pkill to kill by name
pkill -f qdrant
```

### Check Qdrant Status
```bash
# Check if Qdrant is running
curl http://localhost:6333/health

# Or check running processes
ps aux | grep qdrant | grep -v grep

# Or check Docker containers
docker ps | grep qdrant
```

## API Endpoints

- **Web UI**: http://localhost:6333/dashboard
- **HTTP API**: http://localhost:6333
- **gRPC API**: localhost:6334

## AI Candidate Search Application

This project includes a FastAPI application for indexing and searching candidate resumes using vector search.

### Setup

1. **Install Python dependencies**:
```bash
pip install -r requirements.txt
```

2. **Start Qdrant** (see "Start Qdrant Database" section above for detailed options):
```bash
# Using Docker (recommended)
docker run -d -p 6333:6333 -p 6334:6334 \
    -v $(pwd)/storage:/qdrant/storage:z \
    qdrant/qdrant

# Or if you have Qdrant binary
./bin/qdrant
```

3. **Run the FastAPI application**:
```bash
python app.py
```

The API will be available at `http://localhost:8000`

### API Endpoints

The application provides three main endpoints:

#### 1. Health Check
```bash
GET http://localhost:8000/health
```
Check if the API and Qdrant connection are working.

#### 2. Index Candidates
```bash
POST http://localhost:8000/index
```
Indexes the first 100 candidates from the CSV file into Qdrant vector database.

Example:
```bash
curl -X POST "http://localhost:8000/index"
```

Response:
```json
{
  "message": "Successfully indexed candidate data",
  "indexed_count": 100,
  "collection_name": "candidates"
}
```

#### 3. Search Candidates
```bash
POST http://localhost:8000/search
```
Search for candidates using natural language queries.

Example:
```bash
curl -X POST "http://localhost:8000/search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Python developer with machine learning experience",
    "limit": 5
  }'
```

Response:
```json
{
  "results": [
    {
      "id": 0,
      "score": 0.85,
      "name": "John Doe",
      "title": "ML Engineer",
      "email": "john@example.com",
      "skills": "Python, TensorFlow, Machine Learning",
      "work_experience": "[{...}]",
      "education": "[...]",
      "profile": "..."
    }
  ],
  "total_results": 5
}
```

### Usage Examples

1. **Index candidate data**:
```bash
curl -X POST "http://localhost:8000/index"
```

2. **Search for candidates**:
```bash
# Search for Python developers
curl -X POST "http://localhost:8000/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "Python developer", "limit": 10}'

# Search for data scientists with AWS experience
curl -X POST "http://localhost:8000/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "data scientist AWS cloud experience", "limit": 5}'

# Search for frontend developers
curl -X POST "http://localhost:8000/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "React frontend developer", "limit": 10}'
```

### Interactive API Documentation

Once the application is running, you can access:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Qdrant Direct Access

- **Web UI**: http://localhost:6333/dashboard
- **HTTP API**: http://localhost:6333
- **gRPC API**: localhost:6334