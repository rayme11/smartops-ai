# Chapter 3.1 - Test the APIs with Playwright

- **Phase branch:** `phase-3-quality-and-evaluation`
- **Chapter branch:** `chapter-3.1-playwright-api`
- **Goal:** Send real HTTP requests to the running FastAPI and MCP services with Playwright, and verify health, request validation, and MCP error handling.
- **Prerequisites:** Chapters 1.3 and 2.3 are complete. Node.js/npm and the Python 3.14 `.venv314` environment are available.
- **Cost:** Automated tests use local services and sample data only. They do not call Gemini or Azure.

This is a copy-ready lesson. Add the files below yourself; the lesson does not edit the application code for you.

## 1. Concept and visual flow

Chapter 2.3 used pytest and FastAPI's in-process `TestClient` for quick tests. Here, Playwright's API request fixture sends HTTP requests to the services while they are running. This verifies the deployed-style service boundary, not just the Python function call.

```mermaid
sequenceDiagram
    actor Learner
    participant PW as Playwright API tests
    participant API as FastAPI :8000
    participant MCP as MCP server :8001
    participant Data as tickets.json

    Learner->>PW: Run npm test
    PW->>API: GET /health
    API-->>PW: 200 + service status
    PW->>API: POST /ask with empty question
    API-->>PW: 422 validation response
    PW->>API: POST /ask with unknown INC-9999
    API->>MCP: get_incident(INC-9999)
    MCP->>Data: Search sample incidents
    Data-->>MCP: No matching record
    MCP-->>API: Tool error
    API-->>PW: 502 + error detail
    PW->>PW: Assert status codes and response bodies
```

The automated suite makes real local HTTP requests to both services. It uses the repository's sample tickets, but deliberately exercises an unknown incident so it does not reach RAG or Gemini.

## 2. Pre-reading and mental model

- **API test:** Checks HTTP status, headers, and response body at a service boundary.
- **Playwright `request` fixture:** Provides an `APIRequestContext` for HTTP requests. It does not open a browser.
- **Base URL:** The API root (`http://127.0.0.1:8000`) configured once in Playwright's config.
- **Service under test:** FastAPI on port `8000`.
- **Dependent service:** The MCP server on port `8001`; only the unknown-incident test needs it.
- **Deterministic test:** Uses stable local data and avoids external model calls. These tests do not need `GEMINI_API_KEY`.

Keep the existing pytest unit tests. Playwright API tests complement them by crossing the HTTP boundary; they do not replace the focused MCP tool tests or the fast mocked unit tests.

## 3. Architectural trade-offs

| Choice | Benefit | Trade-off |
|---|---|---|
| Playwright API request fixture | Tests the real HTTP route and JSON contract without browser setup | Does not exercise browser rendering or UI behavior |
| Run the services as separate local processes | Similar to how the components communicate outside unit tests | Both processes must be started for the MCP error-path test |
| Use `INC-9999` for the MCP integration check | Exercises the real MCP client/server boundary without Gemini | Valid-incident answer generation remains an optional manual smoke test |
| Keep Gemini out of the automated suite | No API key, quota, latency, or network dependency for routine tests | The suite does not evaluate generated answer quality; Chapter 3.3 covers evaluation |
| Do not use Docker for this chapter | Local JSON and local processes are sufficient | Does not test container networking; that belongs to Phase 4 |

Playwright API tests require Node.js, but do not require downloading Chromium. The project has no browser UI to test in this chapter.

## 4. Step-by-step implementation

### 4.1 Confirm the chapter branch

From the repository root, check the active branch:

```powershell
git branch --show-current
```

For a fresh Phase 3 workspace, create the integration branch from the completed `main`, then create the chapter branch from it:

```powershell
git switch main
git pull --ff-only
git switch -c phase-3-quality-and-evaluation
git switch -c chapter-3.1-playwright-api
```

If either branch already exists locally, use `git switch <branch-name>` instead of `git switch -c <branch-name>`. Keep the chapter work on `chapter-3.1-playwright-api`; merge it into `phase-3-quality-and-evaluation` only after the chapter is complete.

### 4.2 Create a small Playwright test project

From the repository root, create a dedicated test folder and initialize its npm manifest:

```powershell
New-Item -ItemType Directory -Force .\tests\playwright-api
Set-Location .\tests\playwright-api
npm.cmd init -y
npm.cmd install --save-dev @playwright/test
npm.cmd pkg set "scripts.test=playwright test"
```

Use `npm.cmd` in PowerShell if the `npm.ps1` script is blocked by execution policy. Verify Node and Playwright:

```powershell
node --version
npm.cmd test -- --version
```

API-only tests use Playwright's HTTP client; do **not** run `playwright install` or download browser binaries for this chapter.

### 4.3 Configure Playwright

Create `tests/playwright-api/playwright.config.ts`. The base URL can be changed later without editing individual tests.

**File: `tests/playwright-api/playwright.config.ts`**

```typescript
import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  fullyParallel: true,
  timeout: 15_000,
  expect: {
    timeout: 5_000,
  },
  reporter: 'list',
  use: {
    baseURL: 'http://127.0.0.1:8000',
  },
});
```

### 4.4 Test the FastAPI health endpoint

Create the first API spec. It sends an HTTP request to the running service and verifies the response shape.

**File: `tests/playwright-api/tests/health.spec.ts`**

```typescript
import { expect, test } from '@playwright/test';

test('health endpoint reports the Python agent as up', async ({ request }) => {
  const response = await request.get('/health');

  expect(response.status()).toBe(200);
  expect(await response.json()).toEqual({
    status: 'UP',
    service: 'smartops-python-agent',
  });
});
```

### 4.5 Test request validation and the MCP boundary

Create a validation test. An empty question is rejected by FastAPI/Pydantic before the route calls MCP, ChromaDB, or Gemini.

**File: `tests/playwright-api/tests/ask-validation.spec.ts`**

```typescript
import { expect, test } from '@playwright/test';

test('ask rejects an empty question', async ({ request }) => {
  const response = await request.post('/ask', {
    data: { question: '' },
  });

  expect(response.status()).toBe(422);
  const body = await response.json();
  expect(body.detail).toEqual(
    expect.arrayContaining([
      expect.objectContaining({
        loc: ['body', 'question'],
      }),
    ]),
  );
});
```

Create a cross-service test that uses an unknown ID. The API should reach the MCP server, which reads the local ticket file, report that no incident exists, and cause FastAPI to return `502`. This request must not invoke Gemini.

**File: `tests/playwright-api/tests/mcp-error.spec.ts`**

```typescript
import { expect, test } from '@playwright/test';

test('ask reports an unknown incident returned by MCP', async ({ request }) => {
  const response = await request.post('/ask', {
    data: {
      question: 'Summarize incident INC-9999.',
    },
  });

  expect(response.status()).toBe(502);
  const body = await response.json();
  expect(body.detail).toContain('No incident found for INC-9999');
});
```

Expected file layout:

```text
tests/playwright-api/
  package.json
  package-lock.json
  playwright.config.ts
  tests/
    health.spec.ts
    ask-validation.spec.ts
    mcp-error.spec.ts
```

### 4.6 Start services and run the API tests

Start the MCP server in **Terminal 1**, from the repository root:

```powershell
Set-Location .\services\mcp-server
& ..\python-agent\.venv314\Scripts\python.exe .\server.py
```

Start FastAPI in **Terminal 2**, from the repository root:

```powershell
Set-Location .\services\python-agent
& .\.venv314\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Wait for Uvicorn's startup-complete message. In **Terminal 3**, verify the API is ready before starting Playwright:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/health -TimeoutSec 5
```

Keep Terminals 1 and 2 open while the tests run.

Run the API tests in **Terminal 3**, from the repository root:

```powershell
Set-Location .\tests\playwright-api
npm.cmd test
```

Expected result: three tests pass. If one fails, check the Playwright output first, then the FastAPI terminal. For `mcp-error.spec.ts`, also check the MCP server terminal. Do not inspect or paste `.env` values into logs or chat.

#### Google Drive workspace workaround

If Windows opens **“Select an app to open this .js file”**, close the dialog; do not associate `.js` files with an app. Google Drive may have corrupted the generated Playwright launcher or package files in `node_modules`. Keep the test source in the Drive workspace, but install Playwright on the local C: drive once:

```powershell
$dependencyRoot = Join-Path $env:LOCALAPPDATA 'SmartOps\playwright-deps'
npm.cmd install --prefix $dependencyRoot --no-save '@playwright/test@1.66.1'
```

Then, from the repository root, run the tests against the Drive files using the local installation. This temporarily renames the broken Drive `node_modules` folder and restores it afterward:

```powershell
$project = (Resolve-Path .\tests\playwright-api).Path
$localModules = Join-Path $env:LOCALAPPDATA 'SmartOps\playwright-deps\node_modules'
$projectModules = Join-Path $project 'node_modules'
$backupModules = Join-Path $project 'node_modules.gdrive-broken'

if (!(Test-Path (Join-Path $localModules '.bin\playwright.cmd'))) {
  throw "Playwright is not installed under $localModules. Run the one-time install first."
}
if (Test-Path $backupModules) {
  throw "Backup already exists at $backupModules; inspect it before continuing."
}

$oldNodePath = $env:NODE_PATH
$movedModules = $false
$testExitCode = 1
try {
  if (Test-Path $projectModules) {
    Move-Item -LiteralPath $projectModules -Destination $backupModules
    $movedModules = $true
  }
  $env:NODE_PATH = $localModules
  & (Join-Path $localModules '.bin\playwright.cmd') test --config (Join-Path $project 'playwright.config.ts')
  $testExitCode = $LASTEXITCODE
} finally {
  $env:NODE_PATH = $oldNodePath
  if ($movedModules) {
    Move-Item -LiteralPath $backupModules -Destination $projectModules
  }
}
if ($testExitCode -ne 0) {
  throw "Playwright exited with code $testExitCode."
}
```

The version in the local install should match the version in `package-lock.json`. The normal `npm.cmd test` command works when `node_modules` is installed correctly; this workaround avoids using the damaged Drive copy.

### 4.7 Optional real-answer smoke test

The regular test suite avoids Gemini. To manually verify the successful `/ask` flow with the known incident, keep both services running and send **one** request from another PowerShell terminal:

```powershell
$body = @{ question = "Summarize incident INC-1001 and recommend next checks from the runbook." } | ConvertTo-Json
Invoke-RestMethod -Uri http://127.0.0.1:8000/ask -Method Post -ContentType "application/json" -Body $body -TimeoutSec 120 | ConvertTo-Json -Depth 5
```

This real-answer smoke test requires `GEMINI_API_KEY`, contacts Gemini, and may consume API quota. A successful response should include the MCP incident source `[M1]` and any retrieved runbook sources `[S#]`. Skip it during routine tests if you want to avoid model calls.

## 5. Local testing checklist

- `node --version` succeeds. On the Google Drive workspace, use the workaround in section 4.6 if the standard Playwright launcher is damaged.
- MCP and FastAPI services are running on ports `8001` and `8000`.
- The standard `npm.cmd test` or the section 4.6 workaround exits with code `0` and reports three passing tests.
- `/health` returns the expected status and service name.
- An empty `/ask` question returns `422`.
- An unknown incident traverses the local MCP service and returns `502` without calling Gemini.
- No browser binaries, Docker containers, Azure resources, or model API calls are needed for the automated suite.
- Optional known-incident smoke test returns `[M1]` and runbook source citations; run it only when willing to use Gemini quota.

## 6. Azure correlation and cost

| Local setup | Possible Azure equivalent | Chapter scope |
|---|---|---|
| Playwright test process on the developer machine | CI runner such as GitHub Actions | Tests can run in CI when the app services are available |
| FastAPI at `127.0.0.1:8000` | Python-agent Container App ingress | This chapter targets local HTTP |
| MCP server at `127.0.0.1:8001` | MCP Container App with internal ingress | Keep operational tools private |
| `data/mock/tickets.json` | Approved incident API or data store | This chapter keeps the sample data |
| Local test output | CI test artifacts | Preserve logs and reports if a test fails |

There is no Azure setup or spend for this lesson. The deterministic suite uses local mock records and no Gemini calls. Only the optional live `/ask` smoke test may use API quota. When later labs provision Azure resources, use budget alerts and tear down the resources after the lab.

After the chapter's tests and optional smoke test are complete, commit and push `chapter-3.1-playwright-api`, then fast-forward merge it into `phase-3-quality-and-evaluation`. Keep `main` at the completed Phase 2 milestone until all Phase 3 chapters are complete.
