# Threat model

## Scope
Single-user deployment with a trusted operator and configured Google account. The operator controls the server, provider endpoint and credentials.

| Threat | Scenario | Mitigation | Remaining limitation |
| --- | --- | --- | --- |
| Prompt injection | A cell or email instructs the model to send secrets. | Retrieved content is marked untrusted, tools are allowlisted, schemas reject unknown tools, and writes require approval. | Models can still suggest misleading content. Review exact parameters. |
| Unauthorized tools | Model emits a delete or send operation. | Literal tool names and strict parameter validation reject it. | A compromised server can call Google directly. |
| Approval bypass | Client submits a fabricated or reused token. | Random tokens are hashed in SQLite, bound to the stored action ID, expire after five minutes, and are consumed atomically before execution. Editing resets approval. | An authenticated client can approve actions. Protect its API key and browser. |
| Exfiltration | Malicious data asks the model to place secrets in a draft. | Credentials stay server-side. Google reads use limited scopes. Gmail returns selected headers and bounded plain text. Only bounded observations go to the configured model. | Sheet cells and snippets may contain sensitive data. Use a trusted provider and inspect recipients. |
| Unsafe writes | An unwanted event or draft is proposed. | Action-specific approval, validated parameters and no destructive tools. | Calendar attendees and content still require human judgment. |
| Credential theft | Tokens are committed or exposed in logs. | Secret files ignored, OAuth handled server-side, no raw exception text in API responses. | Protect filesystem permissions, backups and hosting secrets. |
| Replay and races | Two requests execute one approval. | SQLite immediate transaction consumes token before external call. | A crash after Google accepts a request leaves uncertain status. Reconcile manually before retrying. |
| Access control | An outsider calls the API. | Live mode requires a bearer key. Serve behind TLS and restrict network access. | This is a single-user shared-key design, not multi-tenant identity or an interactive Google login service. |
| Data retention | Checkpoints contain workspace data. | Local SQLite files are ignored by Git. | Encrypt storage and implement retention and deletion for production. |

No email sending or destructive tools are exposed. Calendar creation suppresses notification emails.