# Chapter 1.2 - Java health endpoint

- **Branch:** `chapter-1.2-java-health`
- **Goal:** Build the Spring Boot service, expose a custom health endpoint, and verify it with a focused MVC test.
- **Cloud cost:** $0 locally; do not create Azure resources for this chapter.

Run commands from the repository root unless a step says to change into `services/java-core`. Create this branch from updated `main` after 1.1 is merged. If the branch already exists, switch to it without `-c`:

**PowerShell**

```powershell
git switch main
git pull --ff-only
git switch -c chapter-1.2-java-health
```

**Bash (macOS/Linux)**

```bash
git switch main
git pull --ff-only
git switch -c chapter-1.2-java-health
```

## 1. Prerequisites and Java selection

The service uses JDK 25, Spring Boot 4.0.10, and the Maven Wrapper. A separate Maven installation is not needed. The Spring Boot parent version in [pom.xml](../../../../services/java-core/pom.xml) is `4.0.10` without a `.RELEASE` suffix.

`JAVA_HOME` must point to the JDK root, not its `bin` folder. Set it before invoking Maven. For a single Windows JDK, persist it for your user:

**PowerShell**

```powershell
$javacPath = (Get-Command javac.exe -ErrorAction Stop).Source
$jdkHome = Split-Path (Split-Path $javacPath)
[Environment]::SetEnvironmentVariable("JAVA_HOME", $jdkHome, "User")
$env:JAVA_HOME = $jdkHome
```

Close and reopen VS Code after setting the persistent value. For a project-specific current PowerShell session, set `$env:JAVA_HOME` to the required JDK root before running Maven.

**Bash on macOS**

```bash
export JAVA_HOME=$(/usr/libexec/java_home -v 25)
export PATH="$JAVA_HOME/bin:$PATH"
```

For persistence on macOS, add those exports to `~/.zshrc` (or your active shell's startup file).

**Bash on Linux**

```bash
export JAVA_HOME="$(dirname "$(dirname "$(readlink -f "$(command -v javac)")")")"
export PATH="$JAVA_HOME/bin:$PATH"
```

Verify `javac -version` reports Java 25 before building.

## 2. Source and package locations

The Maven project root is `services/java-core`. Java packages begin below `src/main/java`; do not include `main.java` in a `package` declaration.

### Health response model

Create or replace `HealthResponse.java` at:

`services/java-core/src/main/java/com/smartops/core/model/HealthResponse.java`

```java
package com.smartops.core.model;

public record HealthResponse(String status, String message) {
}
```

### Health controller

Create or replace `HealthController.java` at:

`services/java-core/src/main/java/com/smartops/core/controller/HealthController.java`

```java
package com.smartops.core.controller;

import com.smartops.core.model.HealthResponse;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/health")
public class HealthController {

    @GetMapping
    public HealthResponse healthCheck() {
        return new HealthResponse("UP", "Smart Ops Java Service is running");
    }
}
```

## 3. Add the controller test

The test package mirrors the controller package. Create `HealthControllerTest.java` at:

`services/java-core/src/test/java/com/smartops/core/controller/HealthControllerTest.java`

```java
package com.smartops.core.controller;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.test.web.servlet.MockMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(HealthController.class)
class HealthControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @Test
    void testHealthCheck() throws Exception {
        mockMvc.perform(get("/api/health"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("UP"))
                .andExpect(jsonPath("$.message").value("Smart Ops Java Service is running"));
    }
}
```

Spring Boot 4 places `WebMvcTest` in `org.springframework.boot.webmvc.test.autoconfigure`; keep the import and capitalization exactly as shown.

## 4. Test and run

Maven looks for the project POM in the current directory. Change into `services/java-core` before invoking the wrapper; calling the wrapper by its path from the repository root is not enough.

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

The test should report two tests with no failures or errors. Start the service:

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

With the service running, check both endpoints in a second terminal:

**PowerShell**

```powershell
Invoke-RestMethod http://localhost:8080/api/health | ConvertTo-Json
Invoke-RestMethod http://localhost:8080/actuator/health | ConvertTo-Json
```

**Bash (macOS/Linux)**

```bash
curl --fail http://localhost:8080/api/health
curl --fail http://localhost:8080/actuator/health
```

The custom endpoint returns `status: UP` and `message: Smart Ops Java Service is running`. Stop the service with `Ctrl+C`.

## 5. Azure mapping and completion

| Local component | Later Azure equivalent |
|---|---|
| Spring Boot process on port 8080 | Java container in Azure Container Apps |
| `/actuator/health` | Container Apps health probe |
| Maven Wrapper test/build | CI build before pushing a container image |

No Azure configuration or spend is needed yet. Mark 1.2 complete in the [root tracker](../../../../README.md#learning-path-and-progress) only after the clean tests and both local endpoint checks pass. Commit this chapter's guide and Java service changes on the chapter branch, then open a PR to `main`.
