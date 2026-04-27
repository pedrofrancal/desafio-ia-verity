# Desafio Técnico — Agendamento de Exames via IA

Transpilador que converte um JSON em um agente Python (Google ADK). O agente gerado usa MCP/SSE para orquestrar OCR → RAG → agendamento de exames.

## Pré-requisitos

- Python 3.12+, [Poetry](https://python-poetry.org/) ≥ 2.0, Docker Compose
- GCP: Cloud Vision API, Vertex AI API e Generative Language API habilitadas
- Service account key JSON + Gemini API key ([AI Studio](https://aistudio.google.com/apikey))

## Configuração

```bash
cp .env.example .env
# Preencher: GOOGLE_APPLICATION_CREDENTIALS, GOOGLE_CLOUD_PROJECT, GEMINI_API_KEY

poetry install
```

## Uso

```bash
# Subir os serviços
docker compose up --build -d

# CLI interativo
poetry run python -m runtime.cli.app.main

# Ou direto (automação)
poetry run python -m runtime.cli.app.main \
    --spec data/fixtures/agent-spec-local.json \
    --image data/samples/order.png
```

Serviços: OCR `:8001` · RAG `:8002` · Scheduling `:8003` · Swagger `localhost:8003/docs`

## Testes

```bash
poetry run pytest -v
```

## Variáveis de ambiente

| Variável | Obrigatória | Padrão | Descrição |
|---|---|---|---|
| `GOOGLE_APPLICATION_CREDENTIALS` | ✓ | — | Path do JSON da service account |
| `GOOGLE_CLOUD_PROJECT` | ✓ | — | ID do projeto GCP |
| `GEMINI_API_KEY` | ✓ | — | API key do Gemini |
| `LOG_DIR` | — | `logs` | Diretório dos arquivos de log |
| `LOG_FORMAT` | — | `console` | `console` ou `json` |
| `SCHEDULING_API_URL` | — | `http://localhost:8003` | URL da Scheduling API |
