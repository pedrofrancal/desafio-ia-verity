"""Tests for the OCR MCP layer (PII masking at boundary)."""

from unittest.mock import patch

import pytest

from shared.security import mask_pii


class TestPiiMaskingAtBoundary:
    """Verify that extract_text always returns masked output."""

    def test_mask_pii_clears_cpf(self):
        text = "Paciente CPF: 123.456.789-00 compareceu."
        result = mask_pii(text)
        assert "123.456.789-00" not in result.text
        assert "[MASKED]" in result.text
        assert result.mask_count >= 1

    def test_mask_pii_clears_phone(self):
        text = "Contato: (11) 99999-1234 ou (21) 3333-4444."
        result = mask_pii(text)
        assert "(11) 99999-1234" not in result.text
        assert result.mask_count >= 1

    def test_mask_pii_no_pii(self):
        text = "Hemograma Completo — resultado normal."
        result = mask_pii(text)
        assert result.mask_count == 0
        assert result.text == text

    def test_mask_pii_dob(self):
        text = "Data de nascimento: 15/08/1990."
        result = mask_pii(text)
        assert "15/08/1990" not in result.text
        assert result.mask_count >= 1

    def test_masked_text_is_string(self):
        result = mask_pii("anything")
        assert isinstance(result.text, str)

    def test_extract_text_tool_masks_output(self, tmp_path):
        """extract_text must NOT return unmasked PII — Vision API is mocked."""
        stub_text = "Paciente: João da Silva, CPF: 111.222.333-44"

        with patch(
            "api.mcp.ocr.app.main._extract_text_google_vision",
            return_value=stub_text,
        ):
            from api.mcp.ocr.app.main import extract_text

            result = extract_text(str(tmp_path / "test.png"))

        assert "111.222.333-44" not in result["raw_text"]
        assert "[MASKED]" in result["raw_text"]

    def test_server_fails_without_credentials(self, monkeypatch):
        """Importing the OCR server without GOOGLE_APPLICATION_CREDENTIALS must raise."""
        import importlib
        import sys

        monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
        # Remove cached module so the module-level check runs again
        for mod in list(sys.modules):
            if "api.mcp.ocr.app.main" in mod:
                del sys.modules[mod]

        with pytest.raises(EnvironmentError, match="GOOGLE_APPLICATION_CREDENTIALS"):
            importlib.import_module("api.mcp.ocr.app.main")
