# Desafio Técnico - Agendamento de Exames via IA

Solução para o desafio sênior de IA: um transpilador de especificações JSON para agentes Python com Google ADK, servidores MCP/SSE para OCR e RAG, API FastAPI de agendamento, camada de mascaramento de PII e runtime CLI.

O foco da entrega é demonstrar uma arquitetura extensível: o domínio médico é um exemplo de uso, enquanto o transpilador aceita uma spec genérica e pode evoluir para novos targets/templates sem alterar seu fluxo principal.

## Visão Geral

Componentes principais:

- `transpiler/`: pipeline agentic em Google ADK que compila specs JSON em módulos Python executáveis.
- `api/mcp/ocr/`: servidor MCP via SSE que extrai texto com Google Cloud Vision e mascara PII antes de retornar dados.
- `api/mcp/rag/`: servidor MCP via SSE que consulta uma base fictícia com mais de 100 exames.
- `api/scheduling/`: API FastAPI para confirmar agendamentos.
- `runtime/cli/`: CLI que transpila a spec, executa o agente gerado e envia o resultado para a API.

```mermaid
flowchart LR
    User[Usuário CLI] --> Runtime[Runtime CLI]
    Runtime --> Transpiler[ADK Transpiler]
    Transpiler --> Generated[Agente Python Gerado]
    Generated --> OCR[MCP OCR SSE]
    OCR --> Vision[Google Cloud Vision]
    Generated --> RAG[MCP RAG SSE]
    RAG --> KB[(Exames fictícios)]
    Runtime --> Scheduling[FastAPI Scheduling]
    Scheduling --> Swagger[/Swagger docs/]
```

## Fluxo de Dados

```mermaid
sequenceDiagram
    participant CLI as Runtime CLI
    participant Agent as Agente ADK gerado
    participant OCR as MCP OCR
    participant Guard as PII Masker
    participant RAG as MCP RAG
    participant API as Scheduling API

    CLI->>Agent: prompt com caminho da imagem
    Agent->>OCR: extract_text(image_path) via SSE
    OCR->>Guard: mask_pii(raw_text)
    Guard-->>OCR: texto mascarado
    OCR-->>Agent: OCRResult seguro
    Agent->>RAG: search_exams(nome do exame) via SSE
    RAG-->>Agent: códigos e scores
    Agent-->>CLI: JSON [{"name", "code"}]
    CLI->>API: POST /schedule
    API-->>CLI: confirmações de agendamento
```

## Transpilador ADK

O transpilador é implementado como uma pipeline determinística orientada a agente. A fachada pública continua sendo `AgentTranspiler`, mas ela delega a compilação para `TranspilationPipelineAgent`, que registra um workflow ADK `SequentialAgent` com estágios explícitos:

```mermaid
flowchart TD
    A[load_spec] --> C[validate_spec]
    C --> D[render_template]
    D --> E[syntax_check]
    E --> F[persist_module]
```

Essa abordagem usa ADK para estruturar a transpilação sem delegar a geração final de código ao LLM. O resultado é reprodutível, testável e com mensagens de erro por estágio.

O módulo gerado expõe:

- `build_agent()`: cria o `LlmAgent` do Google ADK.
- `root_agent`: agente raiz para execução/inspeção compatível com ADK.
- `run(prompt: str)`: contrato preservado para o CLI atual.

## Spec JSON

Exemplo em `data/fixtures/agent-spec.json`:

```json
{
  "kind": "adk_agent",
  "agent": {
    "name": "medical_scheduler",
    "model": "gemini-3-flash-preview",
    "instruction": "You are a medical exam scheduling assistant. {{ role_context }}",
    "description": "Schedules medical exams from a document image using OCR and RAG tools."
  },
  "tools": [
    {
      "name": "ocr_tool",
      "type": "mcp_sse",
      "url": "http://localhost:8001/sse",
      "description": "Extracts masked text from a medical document image."
    }
  ],
  "runtime": {
    "target": "adk_python_agent",
    "runner": "in_memory",
    "entrypoint": "run"
  },
  "metadata": {
    "role_context": "All personal data has been masked upstream."
  }
}
```

Essa é a única spec aceita pelo transpilador. Como o desafio não é um produto em produção, não há versionamento nem compatibilidade com formatos antigos: a especificação mais nova é sempre a fonte de verdade.

Campos principais:

- `kind`: tipo de artefato a gerar; hoje `adk_agent`.
- `agent`: nome, modelo, instrução e descrição do agente ADK.
- `tools`: ferramentas declaradas; hoje o tipo suportado é `mcp_sse`.
- `runtime`: target de geração e entrypoint.
- `metadata`: valores usados para interpolar placeholders simples da instrução.

## Pré-requisitos

- Python 3.12+
- Poetry 2.x
- Docker Compose
- GCP com Cloud Vision API, Vertex AI API e Generative Language API habilitadas
- Service account JSON e `GEMINI_API_KEY`

Configure o ambiente:

```bash
cp .env.example .env
poetry install
```

Preencha no `.env`:

```bash
GOOGLE_APPLICATION_CREDENTIALS=/caminho/para/service-account.json
GOOGLE_CLOUD_PROJECT=seu-projeto-gcp
GEMINI_API_KEY=sua-chave-gemini
```

## Execução Local

Transpilar uma spec:

```bash
poetry run python -m transpiler.app.main \
  data/fixtures/agent-spec.json \
  --output-dir runtime/generated
```

Subir OCR, RAG e Scheduling:

```bash
docker compose up --build -d mcp-ocr mcp-rag scheduling
```

Executar o CLI em modo direto:

```bash
poetry run python -m runtime.cli.app.main \
  --spec data/fixtures/agent-spec.json \
  --image data/samples/order.png
```

Executar o menu interativo:

```bash
poetry run python -m runtime.cli.app.main
```

Swagger da API de agendamento:

- `http://localhost:8003/docs`
- endpoint principal: `POST /schedule`

## Docker

Subir os serviços base:

```bash
docker compose up --build -d
```

Executar também o container do runtime:

```bash
docker compose --profile run up --build runtime
```

Portas:

| Serviço | Porta | Descrição |
|---|---:|---|
| MCP OCR | `8001` | OCR via MCP/SSE |
| MCP RAG | `8002` | Busca semântica via MCP/SSE |
| Scheduling API | `8003` | FastAPI + Swagger |

## Testes

```bash
poetry run pytest -q
```

Testes focados no transpilador e runtime:

```bash
poetry run pytest transpiler/tests runtime/cli/tests -q
```

Lint opcional:

```bash
poetry run ruff check .
```

## Evidências

- `video_cli.mp4`: gravação do fluxo no terminal.
- `data/samples/order.png`: imagem fictícia usada como entrada.
- `data/fixtures/exams.json`: base fictícia com mais de 100 exames e códigos.
- Swagger disponível em `http://localhost:8003/docs` após subir o serviço `scheduling`.
- Logs por serviço em `logs/` quando executado localmente ou via Docker.

## Segurança e PII

O ponto de controle de PII fica no servidor MCP OCR. O texto bruto extraído por Vision API é processado por `mask_pii()` antes de ser retornado ao agente ou persistido em logs. A implementação mascara padrões de CPF, RG, datas de nascimento, telefones e nomes associados a palavras-chave de documentos médicos fictícios.

## Decisões e Limitações

- A geração de código é template-based para garantir previsibilidade e revisão simples.
- O ADK estrutura a transpilação como pipeline agentic determinística, sem geração livre de código por LLM.
- O registry de templates possui inicialmente o target `adk_python_agent`, preparado para novos targets.
- O RAG usa embeddings Vertex AI sobre fixtures locais; em produção, a base poderia ser substituída por um índice vetorial persistente.
- A API de agendamento é fictícia e não persiste dados em banco.

## Transparência e Uso de IA

IA foi usada como apoio de engenharia, sempre dentro de um fluxo planejado. Primeiro defini o objetivo técnico de cada mudança, depois dividi a implementação por módulos menores, como transpilador, modelos de spec, geração de templates, testes e documentação. Em cada etapa, a IA foi usada para acelerar alternativas de implementação, sugerir casos de teste e revisar consistência entre contratos, mas as decisões finais de arquitetura e integração foram mantidas sob revisão manual.
