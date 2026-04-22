import os
from dotenv import load_dotenv
load_dotenv()

from pinecone_store import PineconeRAGStore

def main():
    try:
        print("Initializing store...")
        store = PineconeRAGStore()
        print("Initialized.")
        
        text = "This is a test document to check if embeddings and pinecone upsert work."
        metadata = {"url": "test", "title": "test"}
        
        print("Storing content...")
        chunks_stored = store.store_content(text, metadata)
        print(f"Stored {chunks_stored} chunks.")
        
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    main()
