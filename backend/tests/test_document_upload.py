import io
import pytest
from docx import Document
from pypdf import PdfWriter
from reportlab.pdfgen import canvas

from app import create_app


def _make_pdf_bytes(text: str, encrypt_password: str | None = None) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 720, text)
    c.save()
    pdf_bytes = buf.getvalue()
    if encrypt_password:
        reader = __import__("pypdf").PdfReader(io.BytesIO(pdf_bytes))
        writer = PdfWriter()
        for page in reader.pages:
            writer.add_page(page)
        writer.encrypt(encrypt_password)
        enc_buf = io.BytesIO()
        writer.write(enc_buf)
        return enc_buf.getvalue()
    return pdf_bytes


def _make_docx_bytes(paragraphs: list[str], table_rows: list[list[str]] | None = None) -> bytes:
    doc = Document()
    for p in paragraphs:
        doc.add_paragraph(p)
    if table_rows:
        table = doc.add_table(rows=len(table_rows), cols=len(table_rows[0]))
        for r_idx, row in enumerate(table_rows):
            for c_idx, val in enumerate(row):
                table.cell(r_idx, c_idx).text = val
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _authed_client(tmp_path):
    app = create_app(
        ratelimit_enabled=False,
        auth_db_path=str(tmp_path / "docs_test.db"),
    )
    client = app.test_client()
    resp = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Doc Tester",
            "email": "doctester@example.com",
            "password": "StrongPassword123!",
            "accept_terms": True,
        },
    )
    assert resp.status_code == 201
    csrf = resp.get_json()["csrf_token"]
    return app, client, csrf


def test_valid_pdf_upload_extracts_text(tmp_path):
    _, client, csrf = _authed_client(tmp_path)
    pdf_bytes = _make_pdf_bytes("Build a client portal with PostgreSQL and Render.")

    resp = client.post(
        "/api/documents/extract",
        data={"file": (io.BytesIO(pdf_bytes), "../../requirements.pdf")},
        headers={"X-CSRF-Token": csrf},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["filename"] == "requirements.pdf"
    assert data["file_type"] == "pdf"
    assert "Build a client portal with PostgreSQL and Render." in data["extracted_text"]
    assert data["truncated"] is False


def test_valid_docx_upload_extracts_paragraphs_and_tables(tmp_path):
    _, client, csrf = _authed_client(tmp_path)
    docx_bytes = _make_docx_bytes(
        ["Users must register with email and password."],
        table_rows=[["Budget", "$15,000"], ["Deadline", "6 weeks"]],
    )

    resp = client.post(
        "/api/documents/extract",
        data={"file": (io.BytesIO(docx_bytes), "scope.docx")},
        headers={"X-CSRF-Token": csrf},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["file_type"] == "docx"
    assert "Users must register with email and password." in data["extracted_text"]
    assert "Budget | $15,000" in data["extracted_text"]


def test_unsupported_and_spoofed_files_rejected(tmp_path):
    _, client, csrf = _authed_client(tmp_path)

    txt_resp = client.post(
        "/api/documents/extract",
        data={"file": (io.BytesIO(b"hello world requirements"), "notes.txt")},
        headers={"X-CSRF-Token": csrf},
        content_type="multipart/form-data",
    )
    assert txt_resp.status_code == 400

    spoof_pdf = client.post(
        "/api/documents/extract",
        data={"file": (io.BytesIO(b"NOT A REAL PDF"), "fake.pdf")},
        headers={"X-CSRF-Token": csrf},
        content_type="multipart/form-data",
    )
    assert spoof_pdf.status_code == 400


def test_empty_and_corrupted_documents_rejected(tmp_path):
    _, client, csrf = _authed_client(tmp_path)

    empty_resp = client.post(
        "/api/documents/extract",
        data={"file": (io.BytesIO(b""), "empty.pdf")},
        headers={"X-CSRF-Token": csrf},
        content_type="multipart/form-data",
    )
    assert empty_resp.status_code == 400

    corrupt_pdf = client.post(
        "/api/documents/extract",
        data={"file": (io.BytesIO(b"%PDF-1.4\ncorrupted-bytes"), "broken.pdf")},
        headers={"X-CSRF-Token": csrf},
        content_type="multipart/form-data",
    )
    assert corrupt_pdf.status_code == 422

    corrupt_docx = client.post(
        "/api/documents/extract",
        data={"file": (io.BytesIO(b"PK\x03\x04corrupted"), "broken.docx")},
        headers={"X-CSRF-Token": csrf},
        content_type="multipart/form-data",
    )
    assert corrupt_docx.status_code == 422


def test_password_protected_pdf_and_docx_handled_gracefully(tmp_path):
    _, client, csrf = _authed_client(tmp_path)

    enc_pdf = _make_pdf_bytes("Confidential requirements", encrypt_password="secret")
    pdf_resp = client.post(
        "/api/documents/extract",
        data={"file": (io.BytesIO(enc_pdf), "locked.pdf")},
        headers={"X-CSRF-Token": csrf},
        content_type="multipart/form-data",
    )
    assert pdf_resp.status_code == 422
    assert "password-protected" in pdf_resp.get_json()["message"].lower()

    enc_docx_header = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 128
    docx_resp = client.post(
        "/api/documents/extract",
        data={"file": (io.BytesIO(enc_docx_header), "locked.docx")},
        headers={"X-CSRF-Token": csrf},
        content_type="multipart/form-data",
    )
    assert docx_resp.status_code == 422
    assert "password-protected" in docx_resp.get_json()["message"].lower()


def test_oversized_document_rejected(tmp_path):
    _, client, csrf = _authed_client(tmp_path)
    too_big = b"%PDF-1.4\n" + (b"A" * (5 * 1024 * 1024 + 100))

    resp = client.post(
        "/api/documents/extract",
        data={"file": (io.BytesIO(too_big), "huge.pdf")},
        headers={"X-CSRF-Token": csrf},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 400
    assert "5 mb" in resp.get_json()["message"].lower()


def test_unauthorized_and_missing_csrf_rejected(tmp_path):
    app = create_app(
        ratelimit_enabled=False,
        auth_db_path=str(tmp_path / "unauth_docs.db"),
    )
    unauth_client = app.test_client()
    csrf = unauth_client.get("/api/auth/csrf").get_json()["csrf_token"]

    resp = unauth_client.post(
        "/api/documents/extract",
        data={"file": (io.BytesIO(_make_pdf_bytes("Some requirements text")), "req.pdf")},
        headers={"X-CSRF-Token": csrf},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 401

    _, authed, _ = _authed_client(tmp_path)
    no_csrf = authed.post(
        "/api/documents/extract",
        data={"file": (io.BytesIO(_make_pdf_bytes("Some requirements text")), "req.pdf")},
        content_type="multipart/form-data",
    )
    assert no_csrf.status_code == 403
