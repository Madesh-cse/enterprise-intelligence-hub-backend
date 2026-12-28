from uuid import UUID
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models.document import Document
from app.core.storage import storage
from app.services.document.text_extraction_service import ( extract_text,clean_extracted_text,)
from app.services.rag.document_chunk_service import ( create_document_chunks,)


def process_document( db: Session, document_id: UUID, organization_id: UUID,) -> Document:
    """
    Extract and clean text from an uploaded document.
    Save the extracted content and processing status.
    """
    #Find document within the organization
    document = (
        db.query(Document)
        .filter(
            Document.id == document_id,
            Document.organization_id == organization_id,
        )
        .first()
    )

    if not document:
        raise HTTPException(status_code=404, detail="Document not found.",)
    try:
        #Update processing status
        document.status = "PROCESSING"
        db.commit()
        # Retrieve original file
        file_bytes = storage.get_file(document.storage_key)
        extracted_text = extract_text( file_bytes, document.original_filename,)
        cleaned_text = clean_extracted_text(extracted_text)
        if not cleaned_text:
            raise ValueError( "No readable text could be extracted from this document.")
        document.extracted_text = cleaned_text
        document.status = "READY"
        db.commit()
        db.refresh(document)
        create_document_chunks( db=db, document_id=document_id,organization_id=organization_id)
        db.refresh(document)
        return document

    except Exception as error:
        db.rollback()
        # Mark document as failed
        try:
            failed_document = (
                db.query(Document)
                .filter(
                    Document.id == document_id,
                    Document.organization_id == organization_id,
                )
                .first()
            )

            if failed_document:
                failed_document.status = "FAILED"
                db.commit()
        except Exception:
            db.rollback()
        if isinstance(error, HTTPException):
            raise
        raise HTTPException(
            status_code=500,
            detail=f"Document processing failed: {str(error)}",
        ) from error
