# SmartOps AI: Local-to-Azure Engineering Lab

A chapter-based, hands-on lab for building an AI-assisted IT operations platform with Java Spring Boot, Python FastAPI, an MCP server, RAG, Playwright, DeepEval, and Azure Container Apps. The repository root is the project home page; application code stays in `services/`, sample data in `data/`, and step-by-step lessons in `docs/chapters/`.

## Project architecture

```mermaid
flowchart LR
    User[User / Browser]
    Java[Java Spring Boot]
    Python[Python FastAPI]
    Retrieval[Local retrieval store]
    Data[Mock tickets and runbooks]
    MCP[MCP server]
    Model[Selected LLM provider]

    User --> Java --> Python
    Python --> Retrieval
    Retrieval --- Data
    Python --> MCP --> Model
```

In the Azure phase, the services can be mapped to Azure Container Apps, Azure AI Search, Blob Storage, and an approved model endpoint. Azure deployment instructions belong in the corresponding chapter guide; no Azure resources are needed for the initial local chapters.

## Learning path and progress

Use the root tracker as the single progress source. Each chapter guide contains its own detailed lesson and links to the code it changes.

### Phase 1 - Local foundations

- [X] 1.1 - Inspect starter data and configure the local environment - [Chapter guide](docs/chapters/phase-1-local-foundations/1.1-local-setup/README.md)
- [X] 1.2 - Build the Java Spring Boot service and expose a health endpoint - [Chapter guide](docs/chapters/phase-1-local-foundations/1.2-java-health/README.md)
- [X] 1.3 - Build the Python FastAPI service and connect it to Java - [Chapter guide](docs/chapters/phase-1-local-foundations/1.3-fastapi-java/README.md)

### Phase 2 - Retrieval and tools

- [X] 2.1 - Load mock tickets and runbooks into a local retrieval store - [Chapter guide](docs/chapters/phase-2-retrieval-and-tools/2.1-local-retrieval/README.md)
- [X] 2.2 - Add grounded RAG responses to Python - [Chapter guide](docs/chapters/phase-2-retrieval-and-tools/2.2-grounded-rag/README.md)
- [X] 2.3 - Add MCP tools and connect them to the agent workflow - [Chapter guide](docs/chapters/phase-2-retrieval-and-tools/2.3-mcp-tools/README.md)

### Phase 3 - Quality and evaluation

- [X] 3.1 - Add Playwright API tests - [Chapter guide](docs/chapters/phase-3-quality-and-evaluation/3.1-playwright-api/README.md)
- [ ] 3.2 - Add Playwright UI tests
- [ ] 3.3 - Create DeepEval cases and evaluate response quality

### Phase 4 - Azure deployment

- [ ] 4.1 - Containerize and verify each service locally
- [ ] 4.2 - Deploy services to Azure Container Apps
- [ ] 4.3 - Verify cloud behavior, review costs, and tear down lab resources

## Repository map

```text
README.md                         # Project overview, progress, and navigation
docs/chapters/                    # One lesson README per chapter
services/java-core/               # Java service source, tests, and service guide
services/python-agent/            # Python agent source
services/mcp-server/              # MCP server source
data/mock/                        # Sample incident data
data/runbooks/                    # Sample operational runbooks
infra/azure/                      # Azure deployment artifacts
```

Chapter guides teach and implement one milestone. A service-level README, such as [Java Core service guide](services/java-core/README.md), documents how to run and operate that service after its chapter.

## Chapter branch workflow

Keep `main` as the integrated, demo-ready project at the end of each phase. Within a phase, use one integration branch plus one branch per chapter. Merge each chapter into the phase integration branch; merge the integration branch into `main` only after the whole phase is complete.

```mermaid
flowchart LR
    Main[main: last completed phase]
    Phase[phase integration branch]
    Chapter1[chapter branch]
    Chapter2[next chapter branch]

    Main --> Phase
    Phase --> Chapter1
    Chapter1 -->|merge after chapter| Phase
    Phase --> Chapter2
    Chapter2 -->|merge after chapter| Phase
    Phase -->|merge when phase is complete| Main
```

### Start a new phase

Create the phase integration branch from the latest `main`, then create each chapter branch from that integration branch. For example, after Phase 1 is merged:

```powershell
git switch main
git pull --ff-only
git switch -c phase-2-retrieval-and-tools
git switch -c chapter-2.1-local-retrieval
```

For a fresh clone, first run:

```powershell
git clone https://github.com/rayme11/smartops-ai.git
Set-Location smartops-ai
git switch main
git pull --ff-only
git switch -c phase-2-retrieval-and-tools
git switch -c chapter-2.1-local-retrieval
```

### Continue within a phase

After a chapter is complete, commit and push its branch, then merge it into the phase integration branch. Start the next chapter from the updated integration branch:

**PowerShell**

```powershell
git switch phase-2-retrieval-and-tools
git pull --ff-only
git merge --ff-only chapter-2.2-grounded-rag
git push origin phase-2-retrieval-and-tools
git switch -c chapter-2.3-mcp-tools
```

If using pull requests, target the phase integration branch for chapter PRs.

### Complete a phase

When all chapter branches in the phase have been merged and validated, merge the phase integration branch into `main`:

```powershell
git switch main
git pull --ff-only
git merge --ff-only phase-2-retrieval-and-tools
git push origin main
```

If a branch already exists locally, use `git switch <branch-name>` instead of `git switch -c`.

## Common local setup

### Prerequisites

- Git
- JDK 25 for the Java service; the project includes Maven Wrapper scripts, so a separate Maven install is not required
- PowerShell 5.1 or later on Windows; Bash or Zsh on macOS/Linux
- Install Python, Node.js, Docker, and Azure CLI when their chapters introduce them

Verify Git and Java:

**PowerShell**

```powershell
git --version
java -version
javac -version
```

**Bash (macOS/Linux)**

```bash
git --version
java -version
javac -version
```

Set `JAVA_HOME` to the JDK root folder (not its `bin` folder). For a single JDK on Windows, set it once for your user:

**PowerShell**

```powershell
$javacPath = (Get-Command javac.exe -ErrorAction Stop).Source
$jdkHome = Split-Path (Split-Path $javacPath)
[Environment]::SetEnvironmentVariable("JAVA_HOME", $jdkHome, "User")
$env:JAVA_HOME = $jdkHome
```

Restart VS Code after setting the persistent user variable. For macOS/Linux persistence and project-specific Java setup, use the [Java health chapter guide](docs/chapters/phase-1-local-foundations/1.2-java-health/README.md).

### Create local environment configuration

From the repository root, copy `.env.example` only when `.env` does not already exist. This avoids overwriting local settings or keys.

**PowerShell**

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

**Bash (macOS/Linux)**

```bash
if [ ! -f .env ]; then
    cp .env.example .env
fi
```

Keep API keys blank until a chapter needs a model provider. `ACTIVE_PROVIDER` accepts `groq`, `google`, or `openrouter`. Never commit `.env`; Spring Boot does not automatically load this root `.env` file.

## Switching between GitHub Copilot and Kilo Code

Both tools should use the workspace instructions in `AGENTS.md`; GitHub Copilot also reads `.github/copilot-instructions.md`. Before switching tools, update the tracker above, save work on the active chapter branch, and ask the other tool to read this README and the current chapter guide. Keep progress and instructions in the repository rather than relying on chat history.

## Cost guardrails

Prefer local mocks and free tiers. Azure Container Apps Consumption can incur charges; check current pricing and tear down Azure resources after each lab.
