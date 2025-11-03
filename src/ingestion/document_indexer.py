"""Document indexer using ChromaDB for semantic search.

This module handles embedding generation and vector storage for semantic search
across all ingested documents.
"""

import logging
from typing import Any, Dict, List

import chromadb
from chromadb.config import Settings
from openai import OpenAI
from tqdm import tqdm

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DocumentIndexer:
    """Indexes documents using ChromaDB and OpenAI embeddings."""

    def __init__(
        self,
        openai_api_key: str,
        collection_name: str = "dsr_documents",
        persist_directory: str = "./chroma_db"
    ):
        """Initialize document indexer.

        Args:
            openai_api_key: OpenAI API key for embeddings.
            collection_name: Name of the ChromaDB collection.
            persist_directory: Directory to persist ChromaDB data.
        """
        self.openai_client = OpenAI(api_key=openai_api_key)
        self.collection_name = collection_name
        self.persist_directory = persist_directory

        # Initialize ChromaDB client
        try:
            self.client = chromadb.PersistentClient(
                path=self.persist_directory,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            logger.info(f"ChromaDB client initialized at {persist_directory}")
        except Exception as e:
            logger.error(f"Error initializing ChromaDB: {str(e)}")
            raise

        # Get or create collection
        try:
            # Try to get existing collection
            self.collection = self.client.get_collection(name=self.collection_name)
            logger.info(f"Using existing collection: {collection_name}")
        except Exception:
            # Create new collection if it doesn't exist
            try:
                self.collection = self.client.create_collection(
                    name=self.collection_name,
                    metadata={"hnsw:space": "cosine"}
                )
                logger.info(f"Created new collection: {collection_name}")
            except Exception as e:
                logger.error(f"Error creating collection: {str(e)}")
                raise

    def create_embedding(self, text: str) -> List[float]:
        """Create embedding for text using OpenAI.

        Args:
            text: Text to embed.

        Returns:
            Embedding vector.

        Raises:
            Exception: If embedding generation fails.
        """
        try:
            response = self.openai_client.embeddings.create(
                input=text,
                model="text-embedding-3-small"
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Error creating embedding: {str(e)}")
            raise

    def index_documents(self, chunks: List[Dict[str, Any]]) -> None:
        """Index a batch of document chunks.

        Args:
            chunks: List of chunks with 'text' and 'metadata' keys.
        """
        if not chunks:
            logger.warning("No chunks to index")
            return

        logger.info(f"Indexing {len(chunks)} document chunks...")

        # Prepare data for indexing
        texts = []
        metadatas = []
        ids = []

        for idx, chunk in enumerate(tqdm(chunks, desc="Preparing chunks")):
            texts.append(chunk["text"])
            # Convert metadata to ChromaDB-compatible format (all values must be strings/numbers)
            metadata = {}
            for key, value in chunk["metadata"].items():
                if isinstance(value, (str, int, float)):
                    metadata[key] = value
                else:
                    metadata[key] = str(value)

            metadatas.append(metadata)
            ids.append(f"chunk_{idx}")

        # Create embeddings
        logger.info("Creating embeddings...")
        embeddings = []
        for text in tqdm(texts, desc="Embedding texts"):
            try:
                embedding = self.create_embedding(text)
                embeddings.append(embedding)
            except Exception as e:
                logger.error(f"Error creating embedding: {str(e)}")
                # Add zero vector as fallback
                embeddings.append([0.0] * 1536)

        # Add to collection
        try:
            logger.info("Adding documents to ChromaDB collection...")
            self.collection.add(
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )
            logger.info(f"Successfully indexed {len(chunks)} chunks")

        except Exception as e:
            logger.error(f"Error adding documents to collection: {str(e)}")
            raise

    def search(
        self,
        query: str,
        n_results: int = 5,
        filter_metadata: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """Search for relevant document chunks using semantic search.

        Args:
            query: Search query text.
            n_results: Number of results to return.
            filter_metadata: Optional metadata filters.

        Returns:
            List of relevant chunks with similarity scores:
            {
                "text": "...",
                "metadata": {...},
                "distance": float,
                "similarity": float
            }
        """
        try:
            logger.info(f"Searching for: '{query[:50]}...'")
            
            # Create embedding for query
            query_embedding = self.create_embedding(query)

            # Search collection
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=filter_metadata,
                include=["documents", "metadatas", "distances"]
            )

            # Format results
            formatted_results = []
            if results["documents"] and len(results["documents"]) > 0:
                for idx in range(len(results["documents"][0])):
                    formatted_results.append({
                        "text": results["documents"][0][idx],
                        "metadata": results["metadatas"][0][idx],
                        "distance": results["distances"][0][idx],
                        "similarity": 1.0 - results["distances"][0][idx]  # Convert distance to similarity
                    })

            logger.info(f"Found {len(formatted_results)} results")
            return formatted_results

        except Exception as e:
            logger.error(f"Error during search: {str(e)}")
            return []

    def reset_collection(self) -> None:
        """Reset the collection (delete all data)."""
        try:
            self.client.delete_collection(name=self.collection_name)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info(f"Reset collection: {self.collection_name}")
        except Exception as e:
            logger.error(f"Error resetting collection: {str(e)}")
            raise

    def get_collection_info(self) -> Dict[str, Any]:
        """Get information about the collection.

        Returns:
            Dictionary with collection statistics.
        """
        try:
            count = self.collection.count()
            return {
                "name": self.collection_name,
                "count": count,
                "persist_directory": self.persist_directory
            }
        except Exception as e:
            logger.error(f"Error getting collection info: {str(e)}")
            return {}


if __name__ == "__main__":
    # Example usage
    import os
    from dotenv import load_dotenv

    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        print("OPENAI_API_KEY not found in environment")
    else:
        indexer = DocumentIndexer(openai_api_key=api_key)
        info = indexer.get_collection_info()
        print(f"Collection info: {info}")

        # Test search
        results = indexer.search("adverse events")
        for result in results:
            print(f"\nSimilarity: {result['similarity']:.3f}")
            print(f"Text: {result['text'][:200]}...")

