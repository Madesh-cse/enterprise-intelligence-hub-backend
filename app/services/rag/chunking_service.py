from langchain_text_splitters import RecursiveCharacterTextSplitter

# Initial MVP chunking configuration
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    separators=["\n\n", "\n", ". ", " ", "",],
    length_function=len,
)

def split_text_into_chunks(text: str) -> list[str]:
    """
    Split extracted document text into smaller chunks.
    Args:
        text: Cleaned document text.
    Returns:
        List of text chunks.
    """
    if not text or not text.strip():
        return []
    chunks = text_splitter.split_text(text)
    # Remove any empty chunks
    return [
        chunk.strip()
        for chunk in chunks
        if chunk.strip()
    ]
