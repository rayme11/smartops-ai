# SmartOps Java Core Service

This service is the Java Spring Boot entry point for SmartOps AI. Its source and tests live under this folder; the learning steps are in the [Chapter 1.2 guide](../../docs/chapters/phase-1-local-foundations/1.2-java-health/README.md) and the [Chapter 1.3 guide](../../docs/chapters/phase-1-local-foundations/1.3-fastapi-java/README.md).

## Runtime

- Java 25
- Spring Boot 4.0.10
- Maven Wrapper (`mvnw` / `mvnw.cmd`)
- Default local port: `8080`

`JAVA_HOME` must point to the JDK root directory (the parent of `bin`). See the chapter guide for persistent Windows, macOS, and Linux setup. The root `.env` file is not automatically loaded by this Spring Boot service.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Application health and service message |
| GET | `/actuator/health` | Spring Boot operational health |
| GET | `/api/python/health` | Relays Python's `GET /health` response; Python must be running on port `8000` |

### Java-to-Python health request flow

The caller connects to Java on port `8080`. Spring routes the request to `PythonHealthController`, which uses `PythonServiceClient` to call FastAPI on port `8000`. The returned JSON is mapped to `PythonServiceHealthResponse` and sent back to the caller.

```mermaid
sequenceDiagram
    actor User as PowerShell client
    participant Controller as Spring Boot :8080
    participant Client as PythonServiceClient
    participant Python as FastAPI :8000

    User->>Controller: GET /api/python/health
    Note over Controller: PythonHealthController.java
    Controller->>Client: getHealth()
    Client->>Python: GET /health
    Note over Python: services/python-agent/app/main.py
    Python-->>Client: {"status":"UP","service":"smartops-python-agent"}
    Note over Client: Deserialized as PythonServiceHealthResponse
    Client-->>Controller: Health response record
    Controller-->>User: JSON response
```

## Build and run

Run Maven from this service's project directory (`services/java-core`), where `pom.xml` is located. If your terminal is at the repository root, change into this folder first.

**PowerShell**

```powershell
Set-Location .\services\java-core
.\mvnw.cmd clean test
```

**Bash (macOS/Linux)**

```bash
cd services/java-core
./mvnw clean test
```

After tests pass, start the service in a terminal:

**PowerShell**

```powershell
Set-Location .\services\java-core
.\mvnw.cmd spring-boot:run
```

**Bash (macOS/Linux)**

```bash
cd services/java-core
./mvnw spring-boot:run
```

Keep the application running and probe it from another terminal.

**PowerShell**

```powershell
Invoke-RestMethod http://localhost:8080/api/health
Invoke-RestMethod http://localhost:8080/actuator/health
Invoke-RestMethod http://localhost:8080/api/python/health | ConvertTo-Json
```

**Bash (macOS/Linux)**

```bash
curl --fail http://localhost:8080/api/health
curl --fail http://localhost:8080/actuator/health
curl --fail http://localhost:8080/api/python/health
```

The `/api/python/health` relay requires the Python service to be running; see the [Python Agent service guide](../python-agent/README.md). Stop each service with `Ctrl+C`. Local execution uses no Azure resources.
