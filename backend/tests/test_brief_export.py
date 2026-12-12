import io

from app import create_app
from docx import Document
from pypdf import PdfReader

from tests.test_conflict_detection_round3 import CONFLICT_SOURCE, _conflict_payload


def _setup_user_and_record(tmp_path):
    app = create_app(
        ratelimit_enabled=False,
        auth_db_path=str(tmp_path / "export_test.db"),
    )
    client_a = app.test_client()
    client_b = app.test_client()

    csrf_a = client_a.post(
        "/api/auth/signup",
        json={
            "full_name": "Exporter A",
            "email": "exporta@example.com",
            "password": "StrongPassword123!",
            "accept_terms": True,
        },
    ).get_json()["csrf_token"]

    csrf_b = client_b.post(
        "/api/auth/signup",
        json={
            "full_name": "Exporter B",
            "email": "exportb@example.com",
            "password": "StrongPassword123!",
            "accept_terms": True,
        },
    ).get_json()["csrf_token"]

    payload = _conflict_payload()
    payload["confirmed_requirements"] = [
        {
            "requirement": "Field operations app",
            "evidence": "mobile application for iOS and Android",
            "category": "functional",
            "explanation": "Explicitly requested.",
        }
    ]
    payload["missing_requirements"] = [
        {
            "field": "Budget",
            "reason": "No budget range was specified.",
            "importance": "high",
        }
    ]
    payload["deliverables"] = [
        {
            "item": "Field operations specification",
            "source_requirement": "Field operations app",
            "status": "pending",
        }
    ]

    created = client_a.post(
        "/api/analyses",
        json={"sourceText": CONFLICT_SOURCE, "analysis": payload},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert created.status_code == 201
    rec_id = created.get_json()["record"]["id"]

    # Mark conflict-0 as resolved
    client_a.patch(
        f"/api/analyses/{rec_id}",
        json={"conflictStates": {"conflict-0": {"status": "resolved"}}},
        headers={"X-CSRF-Token": csrf_a},
    )
    return app, client_a, csrf_a, client_b, csrf_b, rec_id


def test_pdf_export_contains_cover_sections_conflicts_and_tbc(tmp_path):
    _, client_a, csrf_a, _, _, rec_id = _setup_user_and_record(tmp_path)

    resp = client_a.post(
        f"/api/analyses/{rec_id}/export",
        json={"format": "pdf", "client_name": "Acme Logistics"},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert resp.status_code == 200
    assert resp.mimetype == "application/pdf"
    assert "attachment;" in resp.headers.get("Content-Disposition", "")
    assert resp.data.startswith(b"%PDF-")

    reader = PdfReader(io.BytesIO(resp.data))
    assert len(reader.pages) >= 3
    full_text = " ".join(
        (page.extract_text() or "") for page in reader.pages
    )
    full_text = " ".join(full_text.split())
    assert "Field Operations App" in full_text
    assert "Acme Logistics" in full_text
    assert "Table of Contents" in full_text
    assert "To Be Confirmed" in full_text
    assert "Mobile App vs. Desktop-Browser Exclusivity" in full_text
    assert "Resolved" in full_text


def test_docx_export_contains_sections_tables_conflicts_and_tbc(tmp_path):
    _, client_a, csrf_a, _, _, rec_id = _setup_user_and_record(tmp_path)

    resp = client_a.post(
        f"/api/analyses/{rec_id}/export",
        json={"format": "docx", "client_name": "Acme Logistics"},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert resp.status_code == 200
    assert (
        resp.mimetype
        == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    assert resp.data.startswith(b"PK")

    doc = Document(io.BytesIO(resp.data))
    all_text = "\n".join(p.text for p in doc.paragraphs)
    for tbl in doc.tables:
        for row in tbl.rows:
            all_text += "\n" + " ".join(c.text for c in row.cells)

    assert "Field Operations App" in all_text
    assert "Acme Logistics" in all_text
    assert "To Be Confirmed" in all_text
    assert "Mobile App vs. Desktop-Browser Exclusivity" in all_text
    assert "Resolved" in all_text


def test_export_rejects_invalid_format_and_unauthorized_users(tmp_path):
    app, client_a, csrf_a, client_b, csrf_b, rec_id = _setup_user_and_record(tmp_path)

    bad_fmt = client_a.post(
        f"/api/analyses/{rec_id}/export",
        json={"format": "exe"},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert bad_fmt.status_code == 400

    # Cross-user export must return 404
    other_user = client_b.post(
        f"/api/analyses/{rec_id}/export",
        json={"format": "pdf"},
        headers={"X-CSRF-Token": csrf_b},
    )
    assert other_user.status_code == 404

    # Unauthenticated export must return 401
    unauth = app.test_client()
    csrf_u = unauth.get("/api/auth/csrf").get_json()["csrf_token"]
    unauth_resp = unauth.post(
        f"/api/analyses/{rec_id}/export",
        json={"format": "pdf"},
        headers={"X-CSRF-Token": csrf_u},
    )
    assert unauth_resp.status_code == 401
