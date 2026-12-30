import uuid
from uuid import UUID
from pathlib import Path
from fastapi import UploadFile, HTTPException, status
from sqlalchemy.orm import Session
from app.models.document import Document
from app.models.knowledge_base import KnowledgeBase
from app.core.storage import storage
from app.services.document.document_processing_service import process_document
from app.services.rag.vector_storage_service import delete_document_vectors


MAX_FILE_SIZE = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".pdf": ("PDF", "application/pdf"),
    ".docx": (
        "DOCX",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ),
    ".txt": ("TXT", "text/plain"),
}


async def upload_document(db: Session,file: UploadFile,knowledge_base_id: uuid.UUID,organization_id: uuid.UUID,uploaded_by: uuid.UUID,) -> Document:
    #  Validate filename and extension
    original_filename = Path(file.filename or "").name
    if not original_filename or original_filename in {".", ".."}:
        raise HTTPException(status_code=400,detail="Invalid filename.",)

    extension = Path(original_filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, DOCX and TXT files are allowed.",
        )
    file_type, expected_mime_type = ALLOWED_EXTENSIONS[extension]

    #Validate MIME type
    if file.content_type != expected_mime_type:
        raise HTTPException(
            status_code=400,
            detail="File MIME type does not match the allowed file type.",
        )

    # Verify Knowledge Base belongs to the organization
    knowledge_base = (
        db.query(KnowledgeBase)
        .filter(
            KnowledgeBase.id == knowledge_base_id,
            KnowledgeBase.organization_id == organization_id,
        )
        .first()
    )

    if not knowledge_base:
        raise HTTPException(
            status_code=404,
            detail="Knowledge Base not found.",
        )

    #Read and validate file size
    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty.",
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size cannot exceed 10 MB.",
        )

    # Generate a unique storage key
    document_id = uuid.uuid4()
    storage_key = (
        f"{organization_id}/"
        f"{knowledge_base_id}/"
        f"{document_id}{extension}"
    )
    #Save actual file in storage
    storage.save_file(storage_key, content)
    #Create database metadata
    document = Document(
        id=document_id,
        organization_id=organization_id,
        knowledge_base_id=knowledge_base_id,
        uploaded_by=uploaded_by,
        original_filename=original_filename,
        storage_key=storage_key,
        file_type=file_type,
        mime_type=expected_mime_type,
        file_size=len(content),
        status="UPLOADED",
    )

    try:
        db.add(document)
        db.commit()
        db.refresh(document)
        # Automatically process the uploaded document
        processed_document = process_document(
          db=db,
          document_id=document.id,
          organization_id=organization_id,
        )
        return processed_document

    except Exception:
        db.rollback()
        # Remove stored file if database operation fails.
        storage.delete_file(storage_key)
        raise
    finally:
        await file.close()
        
    
# Get the Document service
def get_documents(db: Session,knowledge_base_id: UUID,organization_id: UUID,) -> list[Document]:
    documents = (
        db.query(Document)
        .filter(
            Document.knowledge_base_id == knowledge_base_id,
            Document.organization_id == organization_id,
        )
        .order_by(Document.created_at.desc())
        .all()
    )

    return documents

# Get the document by id service
def get_document_by_id(db: Session,document_id: UUID,knowledge_base_id: UUID,organization_id: UUID,) -> Document:
    document = (
        db.query(Document)
        .filter(
            Document.id == document_id,
            Document.knowledge_base_id == knowledge_base_id,
            Document.organization_id == organization_id,
        )
        .first()
    )
    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )
    return document

# Get the document content and meta data
def get_document_file(db: Session,document_id: UUID,knowledge_base_id: UUID,organization_id: UUID,) -> tuple[Document, bytes]:
    document = get_document_by_id(
        db=db,
        document_id=document_id,
        knowledge_base_id=knowledge_base_id,
        organization_id=organization_id,
    )
    try:
        content = storage.get_file(document.storage_key)
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Document file not found in storage.",
        )

    return document, content

# Delete documents Id by service
def delete_document(db: Session,document_id: UUID,knowledge_base_id: UUID,organization_id: UUID,) -> None:
    # Find document within the authorized organization
    document = (
        db.query(Document)
        .filter(
            Document.id == document_id,
            Document.knowledge_base_id == knowledge_base_id,
            Document.organization_id == organization_id,
        )
        .first()
    )
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )
    storage_key = document.storage_key

    # Delete file from storage
    try:
       delete_document_vectors(organization_id=organization_id, document_id=document.id,)
       db.delete(document)
       db.commit()

    except Exception as Error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to delete document and its associated data.",
        ) from Error

    # Delete the original file after database deletion.
    try:
        storage.delete_file(storage_key)
    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=("Document metadata and vectors were deleted, "
                "but the original file could not be deleted."),
        ) from error

