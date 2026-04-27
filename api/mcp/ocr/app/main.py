"""OCR MCP Server — exposes extract_text tool with PII masking at the boundary.

Start with::

    poetry run python -m api.mcp.ocr.app.main

Requires:
    GOOGLE_APPLICATION_CREDENTIALS — path to a GCP service account JSON key.
"""

import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from shared.contracts.ocr import OCRResult
from shared.logging import configure_logging, get_logger
from shared.security import MaskedText, mask_pii

configure_logging(service="mcp-ocr")
logger = get_logger(__name__)

_PORT = int(os.getenv("FASTMCP_PORT", "8001"))
mcp = FastMCP("ocr-server", host="0.0.0.0", port=_PORT)

_GCP_CREDENTIALS = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "")
if not _GCP_CREDENTIALS:
    raise EnvironmentError(
        "GOOGLE_APPLICATION_CREDENTIALS is not set. "
        "Provide the path to a valid GCP service account JSON key file."
    )


def _extract_text_google_vision(image_path: str) -> str:
    """Use Google Cloud Vision API to extract text from an image."""
    from google.cloud import vision  # type: ignore[import]

    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    client = vision.ImageAnnotatorClient()
    with open(image_path, "rb") as f:
        content = f.read()
    image = vision.Image(content=content)
    response = client.text_detection(image=image)
    if response.error.message:
        raise RuntimeError(f"Vision API error: {response.error.message}")
    annotations = response.text_annotations
    return annotations[0].description if annotations else ""


@mcp.tool()
def extract_text(image_path: str) -> dict:
    """Extract text from a medical document image and mask any PII.

    PII masking is applied at this boundary before the text is returned to
    any LLM or downstream consumer.

    Args:
        image_path: Absolute or relative path to the image file.

    Returns:
        A dict with keys: raw_text (masked), image_path, word_count.
    """
    logger.info("ocr_start", image_path=image_path)

    raw_text = _extract_text_google_vision(image_path)

    masked: MaskedText = mask_pii(raw_text)

    result = OCRResult(
        raw_text=masked.text,
        image_path=image_path,
        word_count=len(masked.text.split()),
    )

    logger.info(
        "ocr_complete",
        image_path=image_path,
        word_count=result.word_count,
        pii_masks_applied=masked.mask_count,
    )

    return result.model_dump()


if __name__ == "__main__":
    mcp.run(transport="sse")
