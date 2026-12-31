from uuid import UUID
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.rag.chunking_service import split_text_into_chunks
from app.services.rag.vector_store_service import store_document_chunks


def create_document_chunks( db: Session, document_id: UUID, organization_id: UUID,) -> list[DocumentChunk]:
    """
    Generate and persist chunks for an organization's document.

    Existing chunks are replaced so reprocessing does not
    create duplicate chunk records.
    """
    document = ( db.query(Document)
        .filter(
            Document.id == document_id,
            Document.organization_id == organization_id,
        )
        .first()
    )

    if not document:
        raise HTTPException( status_code=404, detail="Document not found.",  )

    if document.status != "READY":
        raise HTTPException(  status_code=400, detail="Document must be READY before chunking.", )

    if not document.extracted_text:
        raise HTTPException(  status_code=400, detail="Document has no extracted text.", )

    #Generate chunks
    chunks = split_text_into_chunks(document.extracted_text)

    if not chunks:
        raise HTTPException(  status_code=400,  detail="No chunks could be generated.", )

    try:
        #Remove previously generated chunks
        db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document_id,
            DocumentChunk.organization_id == organization_id,
        ).delete(synchronize_session=False)
        chunk_records = []

        for index, content in enumerate(chunks):
            chunk = DocumentChunk(
                organization_id=organization_id,
                document_id=document_id,
                chunk_index=index,
                content=content,
            )

            chunk_records.append(chunk)

        # Persist all chunks in one transaction
        db.add_all(chunk_records)
        db.flush()
        # Store embeddings and metadata in ChromaDB.
        store_document_chunks(
            organization_id=organization_id,
            knowledge_base_id=document.knowledge_base_id,
            document_id=document_id,
            chunks=chunk_records,
        )
        db.commit()
        return chunk_records

    except Exception:
        db.rollback()
        raise


def get_document_chunks( db: Session, document_id: UUID, organization_id: UUID,) -> list[DocumentChunk]:
    """Retrieve chunks belonging to an authorized document."""
    document = (db.query(Document)
        .filter(
            Document.id == document_id,
            Document.organization_id == organization_id,
        )
        .first()
    )

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    return (
        db.query(DocumentChunk)
        .filter(
            DocumentChunk.document_id == document_id,
            DocumentChunk.organization_id == organization_id,
        )
        .order_by(DocumentChunk.chunk_index.asc())
        .all()
    )
