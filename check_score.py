from pinecone_store import PineconeRAGStore

store = PineconeRAGStore()
topic = "what is impact of war on stcok market"
query_embedding = store.embeddings.embed_query(topic)

results = store.index.query(
    vector=query_embedding,
    top_k=3,
    include_metadata=True
)

for match in results.matches:
    print(f"Score: {match.score}, text snippet: {match.metadata.get('text', '')[:50]}")
