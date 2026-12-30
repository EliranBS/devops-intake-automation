# DevOps Intake Automation

MVP backend logic for converting Outlook/Microsoft Graph email payloads into structured Jira intake decisions. The default supported local development and operation environment is **Windows with Windows PowerShell**. The Python modules use cross-platform standard library code, but project instructions and scripts are Windows-first.

## Replay one request after a restart

Can a repeated notification create two intake records? Run this check from
the repository root in Windows PowerShell with Python 3.11 or later.

```powershell
python -m src.intake.vm_replay
```

Expected output with the bundled synthetic request

```json
{"fixture": "vm_request.json", "actions": ["create", "duplicate"], "records": 1, "intake_id": "6d9b3db4344f"}
```

The first worker classifies the VM request and saves one record. After that
worker exits, a fresh Python process receives the same request. The command
fails if the replay does not point to the first record or if the record
count changes.

Each invocation uses a temporary SQLite database and leaves both the
default and configured correlation stores untouched. The actions describe
local decisions only. The command requires no credentials, network access,
or administrator privileges. It creates no Jira tickets or virtual machines.
This checks sequential replay. Concurrent delivery is outside its scope.

[Trace a synthetic request](docs/fixture-guide.md) to see how the classifier
chooses a category, why a message becomes an update or a duplicate, and how
to verify that replay leaves your configured database alone.

## What is included

- Outlook payload normalization with attachment metadata, recipients, message IDs, conversation IDs, and URL extraction.
- Deterministic rules for CI failures, VM requests, access requests, license requests, new-project requests, incidents, organizational mail, general support, and manual triage.
- Jira key detection using `\b[A-Z][A-Z0-9]+-\d+\b`.
- Duplicate correlation by mailbox/message ID, conversation ID, and normalized fingerprints, backed by local SQLite durability by default.
- Config-driven Jira issue payload generation.
- Required-field and missing-information logic.
- Auto-reply templates for common lifecycle events.
- Jenkins, GitHub Actions, GitLab CI, and Azure DevOps enrichment extension points.
- Structured logging helpers plus secret redaction for common password/token/header patterns.

## Outlook normalization

Missing, non-string or unparseable `receivedDateTime` values produce
`received_datetime=None`. Classification can still use the rest of the message.
The parser keeps the UTC offset of a valid ISO timestamp.

In prose such as `See ((https://example.invalid/build/17))…`, the extractor
removes adjacent pairs of outer parentheses and trailing sentence punctuation
(`.,!?:;…`). It preserves balanced parentheses within the link. Bare URLs
keep trailing punctuation because it can be part of the path or query.

## Windows quick start

Run these commands from Windows PowerShell at the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m pytest
python -m src.intake.pipeline
.\scripts\validate.ps1
.\scripts\run-local-demo.ps1
```

If your PowerShell execution policy blocks local scripts, run this for the current process only and retry:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Windows CI

GitHub Actions validation is Windows-only and runs on `windows-latest`. The workflow installs development dependencies, runs the Python test suite, executes the fixture pipeline, and then runs the supported PowerShell validation and local demo scripts. No Linux or Bash workflow is required for supported development.

## Optional non-Windows helpers

Bash scripts are retained only as optional convenience wrappers for non-Windows environments. They are not required for normal development or operation. Use the `.ps1` scripts above for the supported workflow.

## Configuration

You can run the fixture demo and VM replay without configuring Outlook or Jira.
The demo uses a sample mailbox for correlation. Setting `OUTLOOK_SOURCE_MAILBOX`
does not switch mailboxes in either command.

The [configuration loader](src/config/settings.py) accepts a JSON file path
and reads the following environment overrides. See [Configuration](docs/configuration.md)
for how the local commands choose their mailbox and database.

```powershell
$env:JIRA_BASE_URL = "https://your-domain.atlassian.net"
$env:JIRA_PROJECT_KEY = "OPS"
$env:OUTLOOK_SOURCE_MAILBOX = "devops-intake@example.com"
```

Do not store API tokens, mailbox credentials, or CI credentials in source. Future API adapters should load secrets from the deployment platform or a secret manager.

### SQLite correlation store

The default local correlation store is SQLite. It allows duplicate detection to survive process restarts during Windows-first local development. By default, the database is created at `.data\correlation.sqlite3` when commands are run from the repository root. Override the path with `INTAKE_CORRELATION_DB_PATH`:

```powershell
$env:INTAKE_CORRELATION_DB_PATH = "C:\\dev\\devops-intake\\correlation.sqlite3"
python -m src.intake.pipeline
```

To reset local duplicate-tracking state, remove the database and SQLite sidecar files:

```powershell
Remove-Item .\.data\correlation.sqlite3* -ErrorAction SilentlyContinue
```

See `docs/durable-correlation-store.md` for the stored fields, locking behavior, and limitations.

## Limitations and assumptions

- This MVP does not call Microsoft Graph, Jira, Jenkins, Terraform, or other external APIs directly.
- Correlation uses a SQLite store for the local pipeline demo. The in-memory store remains only for focused tests. The SQLite store is suitable for the single-process MVP workflow, not a hosted multi-worker production deployment.
- Classification is deterministic and rules-based; low-confidence messages route to manual triage.
- VM provisioning, Terraform execution, and destructive actions are intentionally out of scope.
