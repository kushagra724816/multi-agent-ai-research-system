"""
pinecone_config.py — Pinecone vector database initialisation.
Creates the index if it doesn't exist and returns a ready-to-use client.
"""

from pinecone import Pinecone, ServerlessSpec
import os
from dotenv import load_dotenv

load_dotenv()

INDEX_NAME   = "jarvis-research"
DIMENSION    = 1024         # matches  embedding size
METRIC       = "cosine"
CLOUD        = "aws"
REGION       = "us-east-1"  # free-tier region for Pinecone Serverless


def get_pinecone_index():
    """
    Initialise Pinecone, create the serverless index if needed,
    and return the Index object.
    """
    api_key = os.getenv("PINECONE_API_KEY")
    if not api_key:
        raise EnvironmentError("PINECONE_API_KEY is not set in your .env file.")

    pc = Pinecone(api_key=api_key)

    existing = [name for name in pc.list_indexes().names()]
    if INDEX_NAME not in existing:
        print(f"[Pinecone] Creating index '{INDEX_NAME}'…")
        pc.create_index(
            name=INDEX_NAME,
            dimension=DIMENSION,
            metric=METRIC,
            spec=ServerlessSpec(cloud=CLOUD, region=REGION),
        )
        print(f"[Pinecone] Index '{INDEX_NAME}' created.")
    else:
        print(f"[Pinecone] Using existing index '{INDEX_NAME}'.")

    return pc.Index(INDEX_NAME)