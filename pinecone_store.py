import os
import uuid
from typing import List, Dict, Any
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
from langchain_pinecone import PineconeEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_groq import ChatGroq

load_dotenv()

INDEX_NAME = "jarvis-research"
DIMENSION = 1024  # multilingual-e5-large dimension
METRIC = "cosine"
CLOUD = "aws"
REGION = "us-east-1"

class PineconeRAGStore:
    def __init__(self):
        """Initialize Pinecone client and ensure the index matches our requirements."""
        pinecone_api_key = os.getenv("PINECONE_API_KEY")
        if not pinecone_api_key:
            raise ValueError("PINECONE_API_KEY environment variable is missing")
            
        self.pc = Pinecone(api_key=pinecone_api_key)
        self.embeddings = PineconeEmbeddings(
            model="multilingual-e5-large",
            pinecone_api_key=pinecone_api_key
        )
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=100,
            separators=["\n\n", "\n", " ", ""]
        )
        
        self.llm = ChatGroq(
            model="openai/gpt-oss-20b",
            temperature=0.1,
            groq_api_key=os.getenv("GROQ_API_KEY")
        )
        
        self._ensure_index()
        self.index = self.pc.Index(INDEX_NAME)

    def _ensure_index(self):
        """Ensure the index exists and has the correct dimension."""
        existing_indexes = [name for name in self.pc.list_indexes().names()]
                      
        if INDEX_NAME in existing_indexes:
            index_info = self.pc.describe_index(INDEX_NAME)
            if index_info.dimension != DIMENSION:
                print(f"[Pinecone] Deleting index '{INDEX_NAME}' due to dimension mismatch ({index_info.dimension} != {DIMENSION}).")
                self.pc.delete_index(INDEX_NAME)
                existing_indexes.remove(INDEX_NAME)
                
        if INDEX_NAME not in existing_indexes:
            print(f"[Pinecone] Creating index '{INDEX_NAME}' with dimension {DIMENSION}...")
            self.pc.create_index(
                name=INDEX_NAME,
                dimension=DIMENSION,
                metric=METRIC,
                spec=ServerlessSpec(cloud=CLOUD, region=REGION),
            )
            print(f"[Pinecone] Index '{INDEX_NAME}' created.")

    def _generate_title(self, text: str) -> str:
        """Generate a short, meaningful title for a chunk of text."""
        try:
            prompt = f"Generate a short, meaningful title (5-10 words) for the following text. Return ONLY the title, no quotes or preamble:\n\n{text[:1500]}"
            response = self.llm.invoke(prompt)
            title = response.content.strip()
            # Basic cleaning
            title = title.strip('"').strip("'").split('\n')[0]
            if len(title.split()) < 2: # Fallback if too short/generic
                raise ValueError("Too short")
            return title
        except Exception:
            # Fallback: First sentence or first 8 words
            first_sent = text.split('.')[0].strip()
            words = first_sent.split()
            if len(words) > 10:
                return " ".join(words[:8]) + "..."
            return first_sent if len(words) > 2 else text[:50] + "..."

    def store_content(self, text: str, metadata: Dict[str, Any]) -> int:
        """
        Chunk the content, convert to embeddings, and store in Pinecone.
        Returns the number of chunks stored.
        """
        if not text or not text.strip():
            print("[PineconeRAGStore] store_content: text is empty.")
            return 0
            
        chunks = self.text_splitter.split_text(text)
        if not chunks:
            print("[PineconeRAGStore] store_content: no chunks generated.")
            return 0
            
        print(f"[PineconeRAGStore] store_content: generating titles and embedding {len(chunks)} chunks...")
        vectors = []
        
        # Batch embed and upsert to avoid timeouts and rate limits
        batch_size = 90
        for i in range(0, len(chunks), batch_size):
            chunk_batch = chunks[i:i + batch_size]
            
            # Embed the batch
            embeddings = self.embeddings.embed_documents(chunk_batch)
            
            batch_vectors = []
            for j, (chunk, embedding) in enumerate(zip(chunk_batch, embeddings)):
                chunk_index = i + j
                chunk_id = str(uuid.uuid4())
                
                # Generate unique title for each chunk
                chunk_title = self._generate_title(chunk)
                
                chunk_metadata = {
                    **metadata,
                    "title": chunk_title,
                    "text": chunk,
                    "chunk_index": chunk_index
                }
                
                batch_vectors.append({
                    "id": chunk_id,
                    "values": embedding,
                    "metadata": chunk_metadata
                })
                
            self.index.upsert(vectors=batch_vectors)
            vectors.extend(batch_vectors)
            
        return len(chunks)

    def query_context(self, query: str, top_k: int = 3, threshold: float = 0.85) -> tuple[str, bool]:
        """
        Retrieve the most relevant chunks from Pinecone.
        Returns a tuple of (context_string, is_sufficient_match).
        """
        query_embedding = self.embeddings.embed_query(query)
        results = self.index.query(
            vector=query_embedding,
            top_k=top_k,
            include_metadata=True
        )
        
        if not results.matches:
            return "No relevant context found.", False
            
        context_parts = []
        best_score = 0.0
        for match in results.matches:
            meta = match.metadata or {}
            url = meta.get("url", "Unknown source")
            text = meta.get("text", "")
            score = match.score
            if score > best_score:
                best_score = score
            score_rounded = round(score, 4)
            context_parts.append(f"[Source: {url} | Relevance Score: {score_rounded}]\n{text}")
            
        is_sufficient = best_score >= threshold
        return "\n\n---\n\n".join(context_parts), is_sufficient
