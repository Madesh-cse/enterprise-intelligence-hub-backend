from openai import OpenAI
from app.core.config import settings

openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)

def generate_embedding(text: str) -> list[float]:
    """
    Generate an embedding vector for a text input.
    """

    if not text or not text.strip():
        raise ValueError("Text cannot be empty.")
    response = openai_client.embeddings.create(
        model=settings.EMBEDDING_MODEL,
        input=text,
        dimensions=settings.EMBEDDING_DIMENSIONS,
    )
    embedding = response.data[0].embedding
    return embedding


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Generate embeddings for multiple text inputs.
    """
    if not texts:
        return []
    if any(not text or not text.strip() for text in texts):
        raise ValueError("All texts must contain valid content.")
    response = openai_client.embeddings.create(
        model=settings.EMBEDDING_MODEL,
        input=texts,
        dimensions=settings.EMBEDDING_DIMENSIONS,
    )
    # Preserve the original input order.
    ordered_embeddings = sorted(
        response.data,
        key=lambda item: item.index,
    )
    return [
        item.embedding
        for item in ordered_embeddings
    ]
