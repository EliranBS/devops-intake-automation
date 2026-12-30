# Configuration

The local examples use Windows PowerShell and synthetic messages.
They need no Outlook or Jira credentials.

## Recommended Windows setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## Local commands

| Command | Mailbox used for correlation | SQLite database |
| --- | --- | --- |
| `python -m src.intake.pipeline` or `.\scripts\run-local-demo.ps1` | The sample mailbox in [run_fixture_demo](../src/intake/pipeline.py) | `INTAKE_CORRELATION_DB_PATH` if set to a nonempty path, otherwise `.data\correlation.sqlite3` from the repository root |
| `python -m src.intake.vm_replay` | The fixture name without its extension, `vm_request` | A temporary database for each run |

Neither command calls `load_config()`. Changing the variables below or copying
`config.example.json` has no effect on these commands.

## Configuration loader

Code that calls [load_config](../src/config/settings.py) starts with built-in
defaults. Passing a path to an existing JSON file loads the settings in that file.
The following environment variables take precedence over matching values.

```powershell
$env:JIRA_BASE_URL = "https://your-domain.atlassian.net"
$env:JIRA_PROJECT_KEY = "OPS"
$env:OUTLOOK_SOURCE_MAILBOX = "devops-intake@example.com"
```

## Secrets

Do not put tokens in JSON files. Use managed identity, Key Vault, CI secret stores, or platform environment secrets. Never log tokens or full sensitive email bodies.
