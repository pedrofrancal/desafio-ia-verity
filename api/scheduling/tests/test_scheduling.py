"""Tests for the Scheduling FastAPI application."""

import pytest
from fastapi.testclient import TestClient

from api.scheduling.app.main import app

client = TestClient(app)


class TestHealthEndpoint:
    def test_health_ok(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestScheduleEndpoint:
    def test_schedule_single_exam(self):
        payload = {"exam_codes": ["HEM-001"]}
        response = client.post("/schedule", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["scheduling_id"]
        assert len(data["exams"]) == 1
        exam = data["exams"][0]
        assert exam["code"] == "HEM-001"
        assert exam["status"] == "confirmed"
        assert exam["confirmation_number"].startswith("CONF-HEM-001-")

    def test_schedule_multiple_exams(self):
        payload = {"exam_codes": ["HEM-001", "BIO-001", "IMG-001"]}
        response = client.post("/schedule", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert len(data["exams"]) == 3
        codes = [e["code"] for e in data["exams"]]
        assert "HEM-001" in codes
        assert "BIO-001" in codes

    def test_schedule_with_correlation_id(self):
        payload = {
            "exam_codes": ["CAR-001"],
            "correlation_id": "test-corr-123",
        }
        response = client.post("/schedule", json=payload)
        assert response.status_code == 201

    def test_schedule_empty_codes_rejected(self):
        payload = {"exam_codes": []}
        response = client.post("/schedule", json=payload)
        assert response.status_code == 422

    def test_schedule_missing_codes_rejected(self):
        payload = {}
        response = client.post("/schedule", json=payload)
        assert response.status_code == 422

    def test_response_has_created_at(self):
        payload = {"exam_codes": ["END-001"]}
        response = client.post("/schedule", json=payload)
        assert response.status_code == 201
        assert "created_at" in response.json()
