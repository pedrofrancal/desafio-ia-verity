from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import vertexai
from vertexai.language_models import TextEmbeddingInput, TextEmbeddingModel

from api.mcp.rag.app.models import ExamRecord

_EMBEDDING_MODEL = "text-embedding-004"
_DEFAULT_THRESHOLD = 0.6
_DEFAULT_LIMIT = 5
_DEFAULT_LOCATION = "us-central1"


@dataclass
class SearchHit:
    code: str
    name: str
    category: str
    score: float


class VertexAISearcher:
    """Semantic search over exam records using Vertex AI text embeddings."""

    def __init__(
        self,
        records: list[ExamRecord],
        project: str,
        location: str = _DEFAULT_LOCATION,
        threshold: float = _DEFAULT_THRESHOLD,
        limit: int = _DEFAULT_LIMIT,
    ) -> None:
        vertexai.init(project=project, location=location)
        self._model = TextEmbeddingModel.from_pretrained(_EMBEDDING_MODEL)
        self._records = records
        self._threshold = threshold
        self._limit = limit

        inputs = [TextEmbeddingInput(r.name, "RETRIEVAL_DOCUMENT") for r in records]
        result = self._model.get_embeddings(inputs)
        self._vectors = np.array([e.values for e in result])

    def search(self, query: str) -> list[SearchHit]:
        """Return up to *limit* exam records semantically matching *query*."""
        if not query.strip():
            return []

        query_vec = np.array(
            self._model.get_embeddings([TextEmbeddingInput(query, "RETRIEVAL_QUERY")])[0].values
        )
        scores = self._vectors @ query_vec
        top_indices = np.argsort(scores)[::-1][: self._limit]

        return [
            SearchHit(
                code=self._records[i].code,
                name=self._records[i].name,
                category=self._records[i].category,
                score=round(float(scores[i]), 4),
            )
            for i in top_indices
            if scores[i] >= self._threshold
        ]
