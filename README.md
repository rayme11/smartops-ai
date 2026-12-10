# SmartOps AI: Local-to-Azure Engineering Lab

A hands-on lab for building an AI-assisted IT operations platform with Java Spring Boot, Python FastAPI, an MCP server, retrieval-augmented generation (RAG), Playwright, DeepEval, and Azure Container Apps. Start locally with mock data and free or low-cost services, then map each component to Azure.

## 1. Architecture at a glance

### Local and Azure 1-to-1 comparison

```mermaid
flowchart LR
    subgraph Local["Local development"]
        LUser[User / Browser]
        LJava[Java Spring Boot]
        LPython[Python FastAPI]
        LVector[Local ChromaDB]
        LData[Mock tickets and runbooks]
        LMCP[MCP Server]
        LLM[Groq / Gemini / OpenRouter]
        LUser --> LJava --> LPython
        LPython --> LVector
        LVector --- LData
        LPython --> LMCP --> LLM
    end

    subgraph Azure["Azure lab deployment"]
        AUser[User / Browser]
        AJava[Azure Container Apps: Java]
        APython[Azure Container Apps: Python]
        AVector[Azure AI Search or managed vector store]
        AData[Azure Blob Storage]
        AMCP[Azure Container Apps: MCP]
        AModel[Azure OpenAI or selected model provider]
        AUser --> AJava --> APython
        APython --> AVector
        AVector --- AData
        APython --> AMCP --> AModel
    end

    LUser -. equivalent entry point .-> AUser
    LJava -. equivalent service .-> AJava
    LPython -. equivalent service .-> APython
    LVector -. equivalent retrieval .-> AVector
    LData -. equivalent source data .-> AData
    LMCP -. equivalent tool service .-> AMCP
    LLM -. equivalent model endpoint .-> AModel
```

### End-to-end request sequence

```mermaid
sequenceDiagram
    actor User
    participant Java as Java Spring Boot
    participant Python as Python FastAPI
    participant RAG as RAG / vector store
    participant MCP as MCP Server
    participant LLM as LLM provider

    User->>Java: Ask about an incident
    Java->>Python: Forward question and context
    Python->>RAG: Retrieve relevant tickets and runbooks
    RAG-->>Python: Relevant context
    Python->>MCP: Request approved operational tools/context
    MCP-->>Python: Tool results
    Python->>LLM: Prompt with question, retrieved context, and tool results
    LLM-->>Python: Grounded response
    Python-->>Java: Response and supporting details
    Java-->>User: Display answer
```

## 2. Live Progress Tracker

Mark each step `[x]` when it is complete. Tutors should check this section and inspect `services/` before continuing.

### Phase 1 — Local foundations
- [ ] 1.1 — Inspect the starter data and configure the local development environment
- [ ] 1.2 — Build the Java Spring Boot service and expose a health endpoint
- [ ] 1.3 — Build the Python FastAPI service and connect it to the Java service

### Phase 2 — Retrieval and tools
- [ ] 2.1 — Load mock tickets and runbooks into a local retrieval store
- [ ] 2.2 — Add grounded RAG responses to the Python service
- [ ] 2.3 — Add MCP tools and connect them to the agent workflow

### Phase 3 — Quality and evaluation
- [ ] 3.1 — Add Playwright API tests for the service workflow
- [ ] 3.2 — Add Playwright UI tests for the user experience
- [ ] 3.3 — Create DeepEval cases and evaluate response quality

### Phase 4 — Azure deployment
- [ ] 4.1 — Containerize and verify each service locally
- [ ] 4.2 — Deploy the services to Azure Container Apps
- [ ] 4.3 — Run cloud verification, review costs, and tear down lab resources

## 3. Switching between GitHub Copilot and Kilo Code

Both tools should use the workspace instructions in `AGENTS.md`; GitHub Copilot also reads `.github/copilot-instructions.md`. Before switching tools, update the Live Progress Tracker to reflect the last completed step and save your work. Open the same project folder in the other tool, ask it to read the tracker and inspect `services/`, and continue from the first unchecked step. Keep instructions and progress in these shared files rather than relying on chat history.

## 4. Local setup

1. Copy `.env.example` to `.env` if you need to restore the local configuration template. The starter `.env` is intentionally populated with blank API keys.
2. Set only the API key for the model provider you choose; `ACTIVE_PROVIDER` accepts `groq`, `google`, or `openrouter`.
3. Use the sample incidents in `data/mock/tickets.json` and the database timeout guidance in `data/runbooks/database-timeout.md` as initial lab data.
4. Follow the Live Progress Tracker one step at a time. Keep local validation and cloud credentials separate.

The default goal is $0 or low-cost learning: use local mocks and free tiers where available. Azure Container Apps Consumption can incur usage charges; verify current pricing and tear down Azure resources after each lab.

