# SmartOps Java Core Service

This service is the Java Spring Boot entry point for SmartOps AI. Its source and tests live under this folder; the learning steps for building it are in the [Chapter 1.2 guide](../../docs/chapters/phase-1-local-foundations/1.2-java-health/README.md).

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
```

**Bash (macOS/Linux)**

```bash
curl --fail http://localhost:8080/api/health
curl --fail http://localhost:8080/actuator/health
```

Stop the service with `Ctrl+C`. Local execution uses no Azure resources.
