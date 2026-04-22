from pinecone_store import PineconeRAGStore
import time

print("Deleting all test records from Pinecone...")
store = PineconeRAGStore()

# Pinecone serverless doesn't support delete_all=True directly easily
# We can just delete the index and recreate it
print("Deleting index...")
store.pc.delete_index("jarvis-research")

print("Waiting a bit before recreating...")
time.sleep(10)

print("Recreating index via ensure_index...")
store._ensure_index()
print("Done.")
