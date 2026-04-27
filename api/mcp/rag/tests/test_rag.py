"""Tests for the RAG knowledge-base loader and Vertex AI semantic searcher."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from api.mcp.rag.app.models import ExamRecord, load_knowledge_base
from api.mcp.rag.app.search import VertexAISearcher

SAMPLE_RECORDS = [
    ExamRecord(
        code="HEM-001",
        name="Hemograma Completo",
        category="Haematology",
        description="Avaliação completa do sangue.",
    ),
    ExamRecord(
        code="BIO-001",
        name="Glicemia em Jejum",
        category="Biochemistry",
        description="Mede glicose em jejum.",
    ),
    ExamRecord(
        code="BIO-002",
        name="Hemoglobina Glicada (HbA1c)",
        category="Biochemistry",
        description="Controle glicêmico de longo prazo.",
    ),
]


def _make_embedding(values: list[float]) -> MagicMock:
    emb = MagicMock()
    emb.values = values
    return emb


def _unit(v: list[float]) -> list[float]:
    arr = np.array(v, dtype=float)
    return (arr / np.linalg.norm(arr)).tolist()


# Pre-built unit vectors so cosine similarity = dot product
_HEM_VEC = _unit([1.0, 0.0, 0.0])
_GLI_VEC = _unit([0.0, 1.0, 0.0])
_HBA_VEC = _unit([0.0, 0.0, 1.0])
_DOC_VECS = [_HEM_VEC, _GLI_VEC, _HBA_VEC]


def _make_searcher(threshold: float = 0.6) -> VertexAISearcher:
    """Build a VertexAISearcher with mocked Vertex AI calls."""
    with (
        patch("api.mcp.rag.app.search.vertexai.init"),
        patch("api.mcp.rag.app.search.TextEmbeddingModel") as MockModel,
    ):
        mock_model = MagicMock()
        MockModel.from_pretrained.return_value = mock_model
        mock_model.get_embeddings.return_value = [_make_embedding(v) for v in _DOC_VECS]

        searcher = VertexAISearcher(SAMPLE_RECORDS, project="test-proj", threshold=threshold)
        searcher._model = mock_model
    return searcher


class TestLoadKnowledgeBase:
    def test_loads_real_fixture(self):
        fixtures = Path(__file__).parents[4] / "data" / "fixtures" / "exams.json"
        if not fixtures.exists():
            pytest.skip("exams.json fixture not found")
        records = load_knowledge_base(fixtures)
        assert len(records) >= 100

    def test_loads_sample_json(self, tmp_path: Path):
        data = [
            {
                "code": r.code,
                "name": r.name,
                "category": r.category,
                "description": r.description,
            }
            for r in SAMPLE_RECORDS
        ]
        p = tmp_path / "exams.json"
        p.write_text(json.dumps(data), encoding="utf-8")
        records = load_knowledge_base(p)
        assert len(records) == 3
        assert records[0].code == "HEM-001"


class TestVertexAISearcher:
    def setup_method(self):
        self.searcher = _make_searcher()

    def test_top_match_returned(self):
        self.searcher._model.get_embeddings.return_value = [_make_embedding(_HEM_VEC)]
        results = self.searcher.search("Hemograma Completo")
        assert len(results) >= 1
        assert results[0].code == "HEM-001"

    def test_different_query_returns_correct_record(self):
        self.searcher._model.get_embeddings.return_value = [_make_embedding(_GLI_VEC)]
        results = self.searcher.search("glicemia")
        assert any(r.code == "BIO-001" for r in results)

    def test_empty_query_returns_empty(self):
        results = self.searcher.search("   ")
        assert results == []

    def test_no_match_below_threshold(self):
        self.searcher._model.get_embeddings.return_value = [_make_embedding(_unit([0.1, 0.1, 0.1]))]
        searcher = _make_searcher(threshold=0.99)
        searcher._model.get_embeddings.return_value = [_make_embedding(_unit([0.1, 0.1, 0.1]))]
        results = searcher.search("xyz")
        assert results == []

    def test_results_sorted_by_score_descending(self):
        self.searcher._model.get_embeddings.return_value = [_make_embedding(_unit([0.8, 0.5, 0.1]))]
        results = self.searcher.search("hemoglobina")
        scores = [r.score for r in results]
        assert scores == sorted(scores, reverse=True)

    def test_score_is_normalized(self):
        self.searcher._model.get_embeddings.return_value = [_make_embedding(_HEM_VEC)]
        results = self.searcher.search("hemograma")
        for r in results:
            assert 0.0 <= r.score <= 1.0
