"""RAG MCP Server — exposes a single MCP tool: search_exams.

Start with::

    poetry run python -m api.mcp.rag.app.main
    # or from Docker
    uvicorn api.mcp.rag.app.main:mcp --port 8002
"""

import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from api.mcp.rag.app.models import load_knowledge_base
from api.mcp.rag.app.search import VertexAISearcher
from shared.contracts.rag import ExamSearchResult
from shared.logging import configure_logging, get_logger

configure_logging(service="mcp-rag")
logger = get_logger(__name__)

_FIXTURES_PATH = Path(os.getenv("FIXTURES_PATH", "data/fixtures/exams.json"))
_PROJECT = os.environ["GOOGLE_CLOUD_PROJECT"]

_records = load_knowledge_base(_FIXTURES_PATH)
_searcher = VertexAISearcher(_records, project=_PROJECT)

logger.info("rag_kb_loaded", record_count=len(_records))

_PORT = int(os.getenv("FASTMCP_PORT", "8002"))
mcp = FastMCP("rag-server", host="0.0.0.0", port=_PORT)


@mcp.tool()
def search_exams(query: str) -> list[dict]:
    """Search the medical exam knowledge base using fuzzy matching.

    Args:
        query: A free-text exam name or partial name (in Portuguese).

    Returns:
        A list of matching exam records ordered by relevance score (descending).
        Each record has: code, name, category, score.
    """
    hits = _searcher.search(query)
    results = [
        ExamSearchResult(
            code=hit.code,
            name=hit.name,
            category=hit.category,
            score=hit.score,
        ).model_dump()
        for hit in hits
    ]
    logger.info("rag_search", query=query, hits=len(results))
    return results


if __name__ == "__main__":
    mcp.run(transport="sse")
