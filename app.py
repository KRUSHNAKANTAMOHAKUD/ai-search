from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
import pandas as pd
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from sentence_transformers import SentenceTransformer
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="AI Candidate Search API")

# Initialize Qdrant client
qdrant_client = QdrantClient(host="localhost", port=6333)

# Initialize sentence transformer model for embeddings
model = SentenceTransformer('all-MiniLM-L6-v2')

# Constants
COLLECTION_NAME = "candidates"
CSV_FILE_PATH = "data/qdrant/candidate/candidate_resumes_10000.csv"
VECTOR_SIZE = 384  # Dimension of all-MiniLM-L6-v2 embeddings
BATCH_SIZE = 100


class IndexResponse(BaseModel):
    message: str
    indexed_count: int
    collection_name: str


class SearchRequest(BaseModel):
    query: str
    limit: Optional[int] = 10


class CandidateResult(BaseModel):
    id: int
    score: float
    name: str
    title: str
    email: str
    skills: str
    work_experience: str
    education: str
    profile: str


class SearchResponse(BaseModel):
    results: List[CandidateResult]
    total_results: int


def create_text_for_embedding(row):
    """Create a comprehensive text representation of candidate data for embedding."""
    parts = [
        f"Name: {row['Name']}",
        f"Title: {row['Title']}",
        f"Skills: {row['Skills']}",
        f"Work Experience: {row['Work Experience']}",
        f"Education: {row['Education']}",
        f"Profile: {row['Profile']}"
    ]
    return " | ".join(parts)


@app.get("/")
def read_root():
    """Root endpoint with API information."""
    return {
        "message": "AI Candidate Search API",
        "endpoints": {
            "/index": "POST - Index candidate data from CSV",
            "/search": "POST - Search candidates using vector search",
            "/health": "GET - Check API health status"
        }
    }


@app.get("/health")
def health_check():
    """Health check endpoint."""
    try:
        # Check if Qdrant is accessible
        collections = qdrant_client.get_collections()
        return {
            "status": "healthy",
            "qdrant_connected": True,
            "collections": len(collections.collections)
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "qdrant_connected": False,
            "error": str(e)
        }


@app.post("/index", response_model=IndexResponse)
def index_candidates():
    """
    Index candidate data from CSV file into Qdrant vector database.
    Indexes 100 rows at a time.
    """
    try:
        logger.info(f"Starting indexing process from {CSV_FILE_PATH}")

        # Read CSV file
        df = pd.read_csv(CSV_FILE_PATH)
        logger.info(f"Loaded CSV with {len(df)} total rows")

        # Take first 100 rows
        df_batch = df.head(BATCH_SIZE)
        logger.info(f"Processing {len(df_batch)} rows for indexing")

        # Create or recreate collection
        try:
            qdrant_client.delete_collection(collection_name=COLLECTION_NAME)
            logger.info(f"Deleted existing collection: {COLLECTION_NAME}")
        except Exception:
            logger.info(f"Collection {COLLECTION_NAME} does not exist, creating new one")

        qdrant_client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE)
        )
        logger.info(f"Created collection: {COLLECTION_NAME}")

        # Prepare data for indexing
        points = []
        for idx, row in df_batch.iterrows():
            # Create text representation for embedding
            text_for_embedding = create_text_for_embedding(row)

            # Generate embedding
            vector = model.encode(text_for_embedding).tolist()

            # Create payload with candidate information
            payload = {
                "name": str(row['Name']),
                "title": str(row['Title']),
                "email": str(row['Email']),
                "address": str(row['Address']),
                "contact": str(row['Contact']),
                "skills": str(row['Skills']),
                "work_experience": str(row['Work Experience']),
                "education": str(row['Education']),
                "social_links": str(row['Social Links']),
                "profile": str(row['Profile'])
            }

            # Create point
            point = PointStruct(
                id=idx,
                vector=vector,
                payload=payload
            )
            points.append(point)

        # Upload points to Qdrant
        qdrant_client.upsert(
            collection_name=COLLECTION_NAME,
            points=points
        )

        logger.info(f"Successfully indexed {len(points)} candidates")

        return IndexResponse(
            message="Successfully indexed candidate data",
            indexed_count=len(points),
            collection_name=COLLECTION_NAME
        )

    except FileNotFoundError:
        logger.error(f"CSV file not found: {CSV_FILE_PATH}")
        raise HTTPException(status_code=404, detail=f"CSV file not found: {CSV_FILE_PATH}")
    except Exception as e:
        logger.error(f"Error during indexing: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error during indexing: {str(e)}")


@app.post("/search", response_model=SearchResponse)
def search_candidates(request: SearchRequest):
    """
    Search for candidates using vector search in Qdrant.

    Parameters:
    - query: Search query text
    - limit: Maximum number of results to return (default: 10)
    """
    try:
        logger.info(f"Searching for: '{request.query}' with limit: {request.limit}")
        print("Searching for: '{request.query}' with limit: {request.limit}")
        # Check if collection exists
        try:
            qdrant_client.get_collection(collection_name=COLLECTION_NAME)
        except Exception:
            raise HTTPException(
                status_code=404,
                detail=f"Collection '{COLLECTION_NAME}' not found. Please index data first using /index endpoint."
            )

        # Generate embedding for search query
        query_vector = model.encode(request.query).tolist()

        # Perform vector search
        search_results = qdrant_client.search(
            collection_name=COLLECTION_NAME,
            query_vector=query_vector,
            limit=request.limit
        )

        # Format results
        results = []
        for result in search_results:
            candidate = CandidateResult(
                id=result.id,
                score=result.score,
                name=result.payload.get("name", ""),
                title=result.payload.get("title", ""),
                email=result.payload.get("email", ""),
                skills=result.payload.get("skills", ""),
                work_experience=result.payload.get("work_experience", ""),
                education=result.payload.get("education", ""),
                profile=result.payload.get("profile", "")
            )
            results.append(candidate)

        logger.info(f"Found {len(results)} matching candidates")

        return SearchResponse(
            results=results,
            total_results=len(results)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during search: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error during search: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
