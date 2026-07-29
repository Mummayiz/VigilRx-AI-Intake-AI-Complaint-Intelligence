"""End-to-end API tests using the FastAPI TestClient + mocked LLM + SQLite."""
import io

SAMPLE = (
    "Apollo Hospital reported black particulate matter inside 40 vials of "
    "Amoxicillin 500mg injection, batch AMX-2024-0847."
)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_extract_populates_form_and_risk(client):
    r = client.post("/api/v1/extract", json={"text": SAMPLE})
    assert r.status_code == 200
    body = r.json()
    assert body["complaint"]["product_name"] == "Amoxicillin Injection"
    assert body["risk_assessment"]["risk_level"] == "Critical"
    assert body["understanding"]


def test_edit_complaint_changes_only_target_field(client):
    current = {
        "customer_name": "Apollo Hospital",
        "product_name": "Amoxicillin Injection",
        "initial_severity": "Medium",
    }
    r = client.post(
        "/api/v1/edit-complaint",
        json={"instruction": "Change severity to High", "current_complaint": current},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["complaint"]["initial_severity"] == "High"
    # Other fields preserved.
    assert body["complaint"]["customer_name"] == "Apollo Hospital"
    assert body["complaint"]["product_name"] == "Amoxicillin Injection"
    assert "initial_severity" in body["changed_fields"]


def test_edit_document(client):
    r = client.post(
        "/api/v1/edit-document",
        json={
            "instruction": "Remove shipping details",
            "document_text": "Amoxicillin complaint. Shipping: DHL 12345.",
        },
    )
    assert r.status_code == 200
    assert "shipping details removed" in r.json()["document_text"]


def test_risk_assessment(client):
    r = client.post(
        "/api/v1/risk-assessment",
        json={"complaint": {"description": "Foreign particles in sterile vials."}},
    )
    assert r.status_code == 200
    assert r.json()["risk_level"] == "Critical"


def test_chat(client):
    r = client.post(
        "/api/v1/chat",
        json={
            "message": "Why is this high risk?",
            "complaint": {"description": "Foreign particles in sterile vials."},
            "history": [],
        },
    )
    assert r.status_code == 200
    assert r.json()["reply"]


def test_upload_txt(client):
    file = io.BytesIO(b"Complaint about cracked Metformin blister pack, lot MET77B.")
    r = client.post(
        "/api/v1/upload",
        files={"file": ("complaint.txt", file, "text/plain")},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["char_count"] > 0
    assert "Metformin" in body["extracted_text"]


def test_save_list_and_get_roundtrip(client):
    payload = {
        "complaint": {
            "customer_name": "Apollo Hospital",
            "product_name": "Amoxicillin Injection",
            "description": "Foreign particles found.",
            "initial_severity": "Critical",
        },
        "risk_assessment": {"risk_level": "Critical", "confidence_score": 0.9},
        "extracted_text": "raw complaint text",
    }
    r = client.post("/api/v1/complaints", json=payload)
    assert r.status_code == 200
    new_id = r.json()["id"]

    r = client.get("/api/v1/complaints")
    assert r.status_code == 200
    assert any(c["id"] == new_id for c in r.json())

    r = client.get(f"/api/v1/complaints/{new_id}")
    assert r.status_code == 200
    body = r.json()
    assert body["customer_name"] == "Apollo Hospital"
    assert body["risk_assessment"]["risk_level"] == "Critical"


def test_get_missing_complaint_returns_404(client):
    r = client.get("/api/v1/complaints/does-not-exist")
    assert r.status_code == 404
