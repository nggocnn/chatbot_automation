import os
from functools import lru_cache
import logging

from openai import OpenAI
# from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np


logger = logging.getLogger(__name__)

# Initialize embedding model based on configuration
USE_OPENAI_EMBEDDINGS = os.getenv("INCLUDE_EMBEDDING_SCORE", "true").lower() == "true"
EMBEDDING_MODEL_NAME = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")

# Initialize clients lazily
embedding_client = None
model = None

def _get_embedding_client():
    """Lazy initialization of OpenAI embedding client"""
    global embedding_client
    if embedding_client is None:
        embedding_client = OpenAI(
            api_key=os.getenv("OPENAI_EMBEDDING_API_KEY"),
            base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
        )
    return embedding_client

# def _get_sentence_model():
#     """Lazy initialization of sentence transformer model"""
#     global model
#     if model is None:
#         model = SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')
#     return model

@lru_cache(maxsize=10000)
def get_openai_embedding(text: str):
    """Get embedding using OpenAI API"""
    try:
        client = _get_embedding_client()
        response = client.embeddings.create(
            model=EMBEDDING_MODEL_NAME,
            input=text.strip()
        )
        return response.data[0].embedding
    except Exception as e:
        logger.error(f"OpenAI embedding error: {e}")
        return None

# @lru_cache(maxsize=10000)
# def get_sentence_transformer_embedding(text: str):
#     """Get embedding using sentence-transformers"""
#     model_instance = _get_sentence_model()
#     return model_instance.encode([text])[0]

def get_embedding(text: str):
    """Get text embedding using the configured method"""
    if USE_OPENAI_EMBEDDINGS:
        return get_openai_embedding(text)
    # else:
    #     return get_sentence_transformer_embedding(text)

def semantic_similarity(a: str, b: str) -> float:
    """
    Compare semantic similarity between two texts (0-1)
    Uses OpenAI embeddings if configured, fallback to sentence-transformers
    """
    if not a or not b:
        return 0.0
    
    try:
        emb1 = get_embedding(a)
        emb2 = get_embedding(b)
        
        if emb1 is None or emb2 is None:
            logger.warning("Could not generate embeddings, returning 0.0 similarity")
            return 0.0
        
        # Calculate cosine similarity
        if USE_OPENAI_EMBEDDINGS:
            # OpenAI embeddings are already normalized
            dot_product = np.dot(emb1, emb2)
            score = dot_product  # Cosine similarity for normalized vectors
        else:
            # Use sklearn for sentence-transformers
            score = cosine_similarity([emb1], [emb2])[0][0]
        
        return round(float(score), 3)
        
    except Exception as e:
        logger.error(f"Error calculating similarity: {e}")
        return 0.0

def test_embedding_setup():
    """Test function to verify embedding configuration"""
    test_text = "Hello world"
    embedding = get_embedding(test_text)
    
    if embedding is not None:
        logger.info(f"Embedding setup working. Method: {'OpenAI' if USE_OPENAI_EMBEDDINGS else 'SentenceTransformer'}")
        logger.info(f"Embedding dimension: {len(embedding)}")
        return True
    else:
        logger.error("Embedding setup failed")
        return False