"""Unit tests for upload validation helpers."""

import pytest

from app.services.paper_service import (
    PaperUploadValidationError,
    validate_non_empty_upload,
    validate_pdf_upload_metadata,
    validate_upload_size,
)


def test_validate_pdf_upload_metadata_accepts_standard_pdf() -> None:
    assert validate_pdf_upload_metadata("paper.pdf", "application/pdf") == "paper.pdf"


def test_validate_pdf_upload_metadata_sanitizes_path_like_filename() -> None:
    assert validate_pdf_upload_metadata("../paper.pdf", "application/pdf") == "paper.pdf"


def test_validate_pdf_upload_metadata_accepts_octet_stream_for_pdf_name() -> None:
    assert (
        validate_pdf_upload_metadata("paper.PDF", "application/octet-stream")
        == "paper.PDF"
    )


def test_validate_pdf_upload_metadata_rejects_non_pdf_extension() -> None:
    with pytest.raises(PaperUploadValidationError):
        validate_pdf_upload_metadata("notes.txt", "text/plain")


def test_validate_upload_size_rejects_oversized_payload() -> None:
    with pytest.raises(PaperUploadValidationError):
        validate_upload_size(51 * 1024 * 1024, 50)


def test_validate_non_empty_upload_rejects_zero_bytes() -> None:
    with pytest.raises(PaperUploadValidationError):
        validate_non_empty_upload(0)
