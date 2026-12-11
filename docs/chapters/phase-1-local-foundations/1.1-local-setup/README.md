# Chapter 1.1 - Local setup and starter data

- **Branch:** `chapter-1.1-local-foundations`
- **Goal:** Inspect the mock incidents and runbook, then create a safe local `.env` file.
- **Cloud cost:** $0; this chapter creates no Azure resources.

Run commands from the repository root. Create this chapter branch from `main` as described in the [root branch workflow](../../../../README.md#chapter-branch-workflow). If you already created it, switch to it with `git switch chapter-1.1-local-foundations`.

## 1. Inspect the starter data

The sample incidents are in [tickets.json](../../../../data/mock/tickets.json); operational guidance is in [database-timeout.md](../../../../data/runbooks/database-timeout.md).

Validate that the tickets file is valid JSON:

**PowerShell**

```powershell
Get-Content .\data\mock\tickets.json -Raw | ConvertFrom-Json
```

**Bash (macOS/Linux)**

```bash
python3 -m json.tool data/mock/tickets.json
```

Read the runbook:

**PowerShell**

```powershell
Get-Content .\data\runbooks\database-timeout.md
```

**Bash (macOS/Linux)**

```bash
cat data/runbooks/database-timeout.md
```

The mock tickets provide repeatable incident examples. The runbook gives operational context that later chapters will make searchable.

## 2. Create local environment configuration

Copy the template only if `.env` does not already exist. This protects any local values you may have configured.

**PowerShell**

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
code .env
```

**Bash (macOS/Linux)**

```bash
if [ ! -f .env ]; then
    cp .env.example .env
fi
code .env
```

Leave provider keys blank until a later chapter needs a model call. `ACTIVE_PROVIDER` supports `groq`, `google`, and `openrouter`. Never commit `.env` or paste a key into source code.

Verify Git ignores the file:

```text
git check-ignore -v .env
```

Both PowerShell and Bash can run that Git command from the repository root.

## 3. Completion check

- The ticket JSON command completes without a parse error.
- You have read the runbook.
- `.env` exists locally and is ignored by Git.
- No application source files or Azure resources were added for this chapter.

When these checks are complete, mark 1.1 as done in the [root progress tracker](../../../../README.md#learning-path-and-progress). The tracker remains the shared source of truth when switching between GitHub Copilot and Kilo Code.
