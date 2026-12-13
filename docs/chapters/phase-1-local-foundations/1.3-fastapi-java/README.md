# Chapter 1.3 - FastAPI service and Java connection

- **Branch:** `chapter-1.3-fastapi-java`
- **Goal:** Build a small FastAPI service and call its health endpoint through the Java service.
- **Cloud cost:** $0 locally; do not create Azure resources for this chapter.

Work on the `chapter-1.3-fastapi-java` branch. This branch is based on the Phase 1 work, so it includes the Java service from Chapter 1.2. Keep the chapter guide here, Python application files under `services/python-agent/`, and Java changes under `services/java-core/`. Do not create application files in the repository root.

## 1. Concept and visual flow

The first integration is deliberately small: FastAPI reports its own health, and a new Java endpoint requests that health and returns it to the caller. This verifies the actual service-to-service network path without introducing an LLM, RAG, or database behavior early.

The Python endpoint is implemented in `services/python-agent/app/main.py`. The Java relay is implemented in `PythonHealthController.java` and `PythonServiceClient.java`; the Python response values are parsed into the `PythonServiceHealthResponse` record before Spring returns them to the caller.

```mermaid
sequenceDiagram
    actor User as PowerShell client
    participant Controller as Spring controller :8080
    participant Client as Java HTTP client
    participant Python as FastAPI/Uvicorn :8000

    User->>Controller: GET /api/python/health
    Note over Controller: PythonHealthController.java
    Controller->>Client: getHealth()
    Note over Client: PythonServiceClient.java
    Client->>Python: GET /health
    Note over Python: app/main.py health() returns status and service
    Python-->>Client: JSON health response
    Note over Client: Parsed into PythonServiceHealthResponse record
    Client-->>Controller: Health response object
    Controller-->>User: JSON health response
```

## 2. Pre-reading and mental model

- **FastAPI** is the Python web framework that maps HTTP routes to Python functions.
- **Uvicorn** runs the FastAPI ASGI application as a local HTTP server.
- **ASGI** is the asynchronous server interface used by Uvicorn and FastAPI.
- **Virtual environment (`.venv`)** keeps this service's Python packages separate from other projects.
- **Service-to-service request** means Java calls Python over HTTP; a browser is not calling Python directly.
- **Base URL** is the host and port for the downstream service. Locally it is `http://localhost:8000`.
- **Contract** is the agreed JSON shape. Here, Python returns `status` and `service`.

The Java service already listens on port `8080`, exposes `GET /api/health`, and has `PYTHON_AI_SERVICE_URL` in the root environment template. The Python service will use port `8000`.

## 3. Architectural trade-offs

| Choice | Benefit | Trade-off |
|---|---|---|
| Separate Python FastAPI service | Python libraries can support the later agent and RAG work | A second process must be started and monitored |
| HTTP for Java-to-Python communication | Simple, visible, and easy to test locally | Adds network failure and latency possibilities |
| Health relay as the first integration | Proves URL, routing, serialization, and service availability | Does not yet process a user prompt |
| Local `.venv` and mocks | No cloud bill and isolated dependencies | Each developer creates the environment locally |
| No authentication between local services yet | Keeps this learning milestone focused | Add service authentication before exposing services outside the trusted local environment |

## 4. Step-by-step implementation

### 4.1 Create the Python service files

Run folder commands from the repository root. Create `requirements.txt` at the Python service root and the app package folder.

**PowerShell**

```powershell
New-Item -ItemType Directory -Force -Path .\services\python-agent\app | Out-Null
New-Item -ItemType File -Force -Path .\services\python-agent\requirements.txt | Out-Null
New-Item -ItemType File -Force -Path .\services\python-agent\app\__init__.py | Out-Null
```

**Bash (macOS/Linux)**

```bash
mkdir -p services/python-agent/app
touch services/python-agent/requirements.txt
touch services/python-agent/app/__init__.py
```

Open `services/python-agent/requirements.txt` and add:

**File: `services/python-agent/requirements.txt`**

```text
fastapi
uvicorn[standard]
httpx
pytest
```

Create `services/python-agent/app/main.py`:

**File: `services/python-agent/app/main.py`**

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="SmartOps Python Agent")


class HealthResponse(BaseModel):
    status: str
    service: str


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="UP", service="smartops-python-agent")
```

`response_model` documents and validates the JSON response. FastAPI serializes the model into JSON for the HTTP client.

### 4.2 Create an isolated Python environment and install dependencies

Run from the repository root. `py -m venv` uses the selected default Python. If your Python launcher has multiple versions, select a version supported by your installed FastAPI/Pydantic packages with `py -3.x -m venv .venv`.

The environment folder argument is required. Do not run only `py -m venv`; include `.venv` at the end so Python knows where to create the environment.

**PowerShell**

```powershell
Set-Location .\services\python-agent
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The final `.venv` argument is required: it is the environment directory Python creates. These Windows commands deliberately call the environment's `python.exe` directly, so PowerShell does not need to run `Activate.ps1` or change its execution policy. This also prevents `pip` from accidentally installing into your user-level Python if activation fails.

**Bash (macOS/Linux)**

```bash
cd services/python-agent
python3 -m venv .venv  # .venv is the required destination folder
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Confirm the interpreter is the project environment:

**PowerShell**

```powershell
.\.venv\Scripts\python.exe -c "import sys; print(sys.executable)"
```

**Bash (macOS/Linux)**

```bash
python -c 'import sys; print(sys.executable)'
```

The printed executable path should be inside `services/python-agent/.venv`. Keep `.venv` out of Git; the root `.gitignore` already excludes it.

### 4.3 Test FastAPI on its own

Create the test folder and test file from the repository root:

**PowerShell**

```powershell
New-Item -ItemType Directory -Force -Path .\services\python-agent\tests | Out-Null
New-Item -ItemType File -Force -Path .\services\python-agent\tests\test_main.py | Out-Null
```

**Bash (macOS/Linux)**

```bash
mkdir -p services/python-agent/tests
touch services/python-agent/tests/test_main.py
```

Add this test to `services/python-agent/tests/test_main.py`:

**File: `services/python-agent/tests/test_main.py`**

```python
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_service_status() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "UP",
        "service": "smartops-python-agent",
    }
```

Pytest only discovers tests in files that exist. If you run it before creating and saving `tests/test_main.py`, it will report `no tests ran`; that means there is not a test file yet, not that the FastAPI endpoint failed.

Run the test from the repository root. These commands first switch into `services/python-agent`, where the `.venv` and `app` package are located.

**PowerShell**

```powershell
Set-Location .\services\python-agent
.\.venv\Scripts\python.exe -m pytest
```

**Bash (macOS/Linux)**

```bash
cd services/python-agent
python -m pytest
```

### 4.4 Run FastAPI and verify its HTTP response

Start FastAPI from `services/python-agent`. Keep this terminal open.

**PowerShell**

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Bash (macOS/Linux)**

```text
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

From a second terminal, call the Python service:

**PowerShell**

```powershell
Invoke-RestMethod http://localhost:8000/health | ConvertTo-Json
```

If you specifically want to use curl from PowerShell, call the executable as `curl.exe`:

```powershell
curl.exe --fail http://localhost:8000/health
```

In Windows PowerShell, `curl` may resolve to a PowerShell alias rather than the curl executable. That alias does not support curl's `--fail` option. Use `curl.exe --fail` in PowerShell; in Bash or macOS/Linux terminals, use `curl --fail` as shown below. Ensure Uvicorn is running in another terminal first.

**Bash (macOS/Linux)**

```bash
curl --fail http://localhost:8000/health
```

Expected JSON:

```json
{
  "status": "UP",
  "service": "smartops-python-agent"
}
```

FastAPI's interactive API documentation is available at `http://localhost:8000/docs`.

### 4.5 Add the Java-to-Python health relay

Keep the existing Java `GET /api/health` endpoint unchanged. Add these new Java files under `services/java-core/src/main/java`, using the directories below.

Create `services/java-core/src/main/java/com/smartops/core/model/PythonServiceHealthResponse.java`:

**File: `services/java-core/src/main/java/com/smartops/core/model/PythonServiceHealthResponse.java`**

```java
package com.smartops.core.model;

public record PythonServiceHealthResponse(
        String status,
        String service
) {
}
```

Create `services/java-core/src/main/java/com/smartops/core/service/PythonServiceClient.java`:

**File: `services/java-core/src/main/java/com/smartops/core/service/PythonServiceClient.java`**

```java
package com.smartops.core.service;

import com.smartops.core.model.PythonServiceHealthResponse;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;

@Service
public class PythonServiceClient {

    private final RestClient restClient;

    public PythonServiceClient(
            @Value("${PYTHON_AI_SERVICE_URL:http://localhost:8000}") String baseUrl
    ) {
        this.restClient = RestClient.create(baseUrl);
    }

    public PythonServiceHealthResponse getHealth() {
        PythonServiceHealthResponse response = restClient.get()
                .uri("/health")
                .retrieve()
                .body(PythonServiceHealthResponse.class);

        if (response == null) {
            throw new IllegalStateException("Python health endpoint returned an empty response");
        }

        return response;
    }
}
```

`RestClient` is included in the resolved Spring Web dependency. HTTP error responses raise an exception; this code does not convert downstream failures into a fake healthy response.

Create `services/java-core/src/main/java/com/smartops/core/controller/PythonHealthController.java`:

**File: `services/java-core/src/main/java/com/smartops/core/controller/PythonHealthController.java`**

```java
package com.smartops.core.controller;

import com.smartops.core.model.PythonServiceHealthResponse;
import com.smartops.core.service.PythonServiceClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/python")
public class PythonHealthController {

    private final PythonServiceClient pythonServiceClient;

    public PythonHealthController(PythonServiceClient pythonServiceClient) {
        this.pythonServiceClient = pythonServiceClient;
    }

    @GetMapping("/health")
    public PythonServiceHealthResponse health() {
        return pythonServiceClient.getHealth();
    }
}
```

This adds a new Java endpoint at `GET /api/python/health`; it calls Python's `GET /health`. The base URL defaults to localhost port 8000 and can be overridden with the `PYTHON_AI_SERVICE_URL` process environment variable.

### 4.6 Run both services together

Start the Python server first and leave it running. In another terminal, run the Java service from its Maven project directory.

**PowerShell**

```powershell
Set-Location .\services\java-core
.\mvnw.cmd clean test
.\mvnw.cmd spring-boot:run
```

**Bash (macOS/Linux)**

```bash
cd services/java-core
./mvnw clean test
./mvnw spring-boot:run
```

In a third terminal, call Java's relay endpoint:

**PowerShell**

```powershell
Invoke-RestMethod http://localhost:8080/api/python/health | ConvertTo-Json
```

**Bash (macOS/Linux)**

```bash
curl --fail http://localhost:8080/api/python/health
```

It should return the Python service identity. To observe explicit failure behavior, stop Python while leaving Java running and call the Java relay again; the request should fail rather than claim Python is healthy. Restart Python afterward if continuing development.

## 5. Local testing checklist

- After creating `tests/test_main.py`, `python -m pytest` passes from `services/python-agent`.
- Direct `GET http://localhost:8000/health` returns the expected JSON.
- `mvnw clean test` passes from `services/java-core`.
- After completing section 4.5's Java relay implementation, `GET http://localhost:8080/api/python/health` returns the Python health response while both services are running.
- Stopping Python makes the relay call fail, rather than returning a success-shaped fallback.
- Both the original Java endpoint (`/api/health`) and Actuator endpoint (`/actuator/health`) still work.

## 6. Azure correlation and cost

| Local component | Later Azure equivalent |
|---|---|
| FastAPI process on port 8000 | Python container in Azure Container Apps |
| Java process on port 8080 | Java container in Azure Container Apps |
| `PYTHON_AI_SERVICE_URL=http://localhost:8000` | Internal Container Apps service URL |
| Local Python virtual environment | Build-time container image dependencies |
| `/health` endpoint | Container Apps health probe target |

No Azure configuration or spend is needed in Chapter 1.3. In Azure, use internal service ingress and managed identity/secrets where appropriate; do not expose internal service traffic publicly by default. Tear down resources after future cloud labs.

When all checks pass, update the root [progress tracker](../../../../README.md#learning-path-and-progress), merge this chapter branch into `phase-1-local-foundations`, and keep `main` untouched until Phase 1 is complete.
