import os
from dotenv import load_dotenv
load_dotenv()

from pinecone_store import PineconeRAGStore

def main():
    try:
        store = PineconeRAGStore()
        
        # Create a large text string
        text = "This is a test document. " * 500 # ~12,500 chars
        metadata = {"url": "test", "title": "test"}
        
        print("Storing content...")
        chunks_stored = store.store_content(text, metadata)
        print(f"Stored {chunks_stored} chunks.")
        
    except Exception as e:
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
