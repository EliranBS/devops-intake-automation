# Trace a synthetic request

Run the examples from the repository root in Windows PowerShell with Python
3.11 or later. They use the bundled [fixtures](../tests/fixtures) and the
Python standard library. No mailbox, Jira account or cloud resources are needed.

## Replay a delivery

Run `python -m src.intake.vm_replay`. The first process saves a VM request
and exits. A fresh process receives it again. Look for `["create", "duplicate"]`
and one record. The [replay check](../src/intake/vm_replay.py) also verifies
that the duplicate points back to the original record. This covers sequential
delivery. Each invocation uses a fresh temporary database.

To verify isolation, run the two [replay tests](../tests/unit/test_vm_replay.py).

```powershell
python -m unittest discover -s tests/unit -p "test_vm_replay.py" -v
```

Expect `Ran 2 tests` and `OK`. One test confirms that the configured file
stays unchanged. The other deliberately supplies a wrong record ID and
checks that replay fails and cleans up.

## Follow the decision

The [correlation rules](../src/correlation/strategy.py) choose a local action.

```mermaid
flowchart TD
    A[Classified message] --> B{Jira key in subject or body?}
    B -->|Yes| C[update]
    B -->|No| D{Stored match in this mailbox?}
    D -->|Yes| E[duplicate]
    D -->|No| F[create]
```

In a fresh store, deliver the same “Build failed” message twice. The second
delivery is a duplicate. A reply titled “Re: OPS-123 Build failed” selects
`update` because the explicit key takes precedence. No Jira request is sent.

## Predict the category

Keep the body fixed at `CI type: GitHub Actions`. Which [rule](../src/classifier/rules.py)
wins when you change only the subject?

| Subject | First matching category |
| --- | --- |
| New project onboarding | New Project Request |
| Build failed | CI Failure |
| Maintenance window newsletter | Organizational Mail |

The rules check organizational mail and project onboarding before CI failure.

## Inspect a build notification

Count links and attachments without printing message content.

```powershell
@'
import json
from pathlib import Path
from src.outlook.normalizer import normalize_outlook_message

payload = json.loads(Path("tests/fixtures/ci_failure.json").read_text(encoding="utf-8"))
mail = normalize_outlook_message(payload, "demo")
print(len(mail.links), len(mail.attachments), mail.conversation_id)
'@ | python -
```

Expect `1 0 c1` for one distinct link, zero attachments and conversation
`c1`. The fixture identifies Jenkins, repository `org/payments` and branch
`main`. The [CI adapters](../src/ci/enrichment.py) are stubs. A Jenkins
enrichment request returns `not_implemented` without fetching a build log.

## Ask for missing VM details

In an in-memory copy of [vm_request.json](../tests/fixtures/vm_request.json),
remove just the CPU and RAM lines from `body.content`. After normalization
and classification, `missing_fields` is `['cpu', 'ram']`. The
[missing information template](../src/responders/templates.py) asks only
for those details. A complete response could be as short as

```text
CPU: 4
RAM: 16GB
```

## Separate the requester’s project from the Jira queue

For [license_request.json](../tests/fixtures/license_request.json), set the
Jira project key to `OPS`, map `License Request` to `Service Request`, and
map `project` to the example field `customfield_1`. The local
[payload builder](../src/jira/payloads.py) keeps the two projects distinct.

| Payload field | Expected value |
| --- | --- |
| `fields.project.key` | `OPS` |
| `fields.issuetype.name` | `Service Request` |
| `fields.priority.name` | `Medium` |
| `fields.customfield_1` | `core` |

## Report an unexpected result

Check one [redaction pattern](../src/intake/security.py) using invented data.

```powershell
python -c "from src.intake.security import redact_secrets; print(redact_secrets('Build 17 token=demo-only'))"
```

Expect `Build 17 token=[REDACTED]`. Other sensitive values may remain.
Use a synthetic fixture and omit email contents, identifiers, local paths,
database files and screenshots of private data.

- Which command, Python version and fixture did you use?
- Was this a fresh store or a repeat? The [pipeline](../src/intake/pipeline.py)
  reuses its SQLite store across runs.
- Which category and action did you expect, and what did you observe?
- Which step was unclear?
