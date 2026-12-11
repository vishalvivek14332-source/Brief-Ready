from flask import Blueprint, current_app, jsonify, request, session

from app.services.document_extractor import (
    MAX_DOCUMENT_BYTES,
    DocumentExtractionError,
    DocumentValidationError,
    extract_document_text,
)

documents_bp = Blueprint("documents", __name__)


@documents_bp.post("/api/documents/extract")
def extract_uploaded_document():
    """Extract readable requirement text from an uploaded PDF or DOCX in memory."""
    if current_app.config.get("AUTH_REQUIRED", True) and not session.get("user_id"):
        return (
            jsonify(
                {
                    "error": "Authentication required",
                    "message": "Please sign in to upload and extract requirement documents.",
                }
            ),
            401,
        )

    uploaded = request.files.get("file")
    if uploaded is None or not (uploaded.filename or "").strip():
        return (
            jsonify(
                {
                    "error": "No file uploaded",
                    "message": "Please select a .pdf or .docx document to upload.",
                }
            ),
            400,
        )

    raw_bytes = uploaded.stream.read(MAX_DOCUMENT_BYTES + 1)
    try:
        result = extract_document_text(
            raw_bytes=raw_bytes,
            filename=uploaded.filename,
            content_type=uploaded.mimetype,
        )
    except DocumentValidationError as exc:
        return (
            jsonify(
                {
                    "error": "Invalid document",
                    "message": str(exc),
                }
            ),
            400,
        )
    except DocumentExtractionError as exc:
        return (
            jsonify(
                {
                    "error": "Document extraction failed",
                    "message": str(exc),
                }
            ),
            422,
        )

    return (
        jsonify(
            {
                "filename": result.filename,
                "file_type": result.file_type,
                "file_size": result.file_size,
                "character_count": result.character_count,
                "extracted_text": result.extracted_text,
                "truncated": result.truncated,
            }
        ),
        200,
    )
