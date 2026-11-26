# Knowledge-base catalog

Updated: 2026-11-27.

The corpus contains 20 Markdown documents: four original guides and 16 additions.
These are original synthetic Meridian Logistics documents modeled on common
workplace IT scenarios, not internal policies obtained from a real technology
company. Company rules, owners, approval paths and `.example` contact details are
fictional. A real deployment needs owner review and replacement of those details.
Written procedures do not imply the application implements every described control
or can provision every external system.

## Troubleshooting and access procedures

| ID | File | Example question |
|---|---|---|
| KB-IAM-0011 | [Password reset](../data/knowledge_base/password_reset_and_unlock.md) | Why does my account keep locking after a reset? |
| KB-IAM-0015 | [MFA recovery](../data/knowledge_base/mfa_enrollment_and_recovery.md) | What do I do after losing my MFA phone? |
| KB-NET-0042 | [VPN](../data/knowledge_base/vpn_troubleshooting.md) | The VPN reports a posture failure. What should I do? |
| KB-SW-0008 | [Software requests](../data/knowledge_base/software_requests_and_installation.md) | How do I request software not in the catalog? |
| KB-COL-0050 | [Outlook](../data/knowledge_base/outlook_email_troubleshooting.md) | Web email works but desktop Outlook cannot send. |
| KB-COL-0051 | [Teams](../data/knowledge_base/teams_meetings_audio_video.md) | Others cannot hear me in a Teams meeting. |
| KB-COL-0052 | [OneDrive and SharePoint](../data/knowledge_base/onedrive_sharepoint_sync_and_recovery.md) | Should I delete the sync folder to fix an upload error? |
| KB-NET-0043 | [Wi-Fi and DNS](../data/knowledge_base/wifi_dns_connectivity.md) | Public sites work but internal applications fail remotely. |
| KB-EUC-0030 | [Laptop performance](../data/knowledge_base/laptop_performance_updates_and_storage.md) | Can I disable endpoint protection to speed up my laptop? |
| KB-EUC-0031 | [Printing](../data/knowledge_base/printer_and_secure_printing.md) | A confidential print job is stuck. What can I safely try? |
| KB-IAM-0028 | [Browser and SSO](../data/knowledge_base/browser_sso_and_certificate_errors.md) | Can I bypass a certificate warning to sign in? |
| KB-ENG-0020 | [GitHub and Git](../data/knowledge_base/github_git_access_and_authentication.md) | GitHub SSH authenticates but repository access is denied. |
| KB-IAM-0027 | [Access requests](../data/knowledge_base/access_requests_and_approvals.md) | Who approves shared mailbox or repository permissions? |
| KB-SD-0003 | [Identity verification](../data/knowledge_base/caller_identity_verification.md) | A caller wants a reset using a new callback number. |
| KB-SEC-0060 | [Security incidents](../data/knowledge_base/phishing_and_security_incident_reporting.md) | I entered my work password into a suspicious page. |
| KB-HRIT-0001 | [Employee IT lifecycle](../data/knowledge_base/employee_onboarding_offboarding_it.md) | Does disabling an account complete all offboarding tasks? |

## Policy templates

| ID | File | Example question |
|---|---|---|
| POL-SEC-001 | [Information security](../data/knowledge_base/information_security_policy.md) | Can I turn off the firewall temporarily? |
| POL-SEC-007 | [Acceptable use and remote work](../data/knowledge_base/acceptable_use_and_remote_work_policy.md) | Does Authenticator on my phone permit VPN from it? |
| POL-DATA-002 | [Data classification and sharing](../data/knowledge_base/data_classification_and_sharing_policy.md) | Can I use personal cloud storage when OneDrive fails? |
| POL-AI-001 | [Approved AI use](../data/knowledge_base/approved_ai_tools_and_data_policy.md) | Can I upload private source code to a personal AI subscription? |

## Provenance and maintenance

Technical details in the new Outlook, Teams, OneDrive, Wi-Fi, printer and GitHub
guides were checked against the official Microsoft and GitHub references linked
inside those files. Phishing guidance links to CISA. The text is summarized and
adapted for this fictional environment, rather than copied vendor documentation.
Local escalation rules and company policy choices are explicitly synthetic.
Browser, device, identity, security and lifecycle documents also contain original
operational checklists; no vendor endorsement or legal compliance is implied.

The original four files are unchanged, preserving their chunk IDs and content.
The new policies fill several original cross-references. Some older references,
including KB-ENG-0019 (Engineering Change Management), remain outside this corpus;
the assistant must not invent their contents. The application has no automatic
document-approval or freshness-enforcement mechanism. An owner should review the
corpus whenever products, configuration or internal rules change.

## Indexing and verification

The existing ingestion code automatically reads every `*.md` in
`data/knowledge_base`, so no new runtime retrieval configuration is required.
This catalog lives outside that directory to avoid indexing maintenance notes.

Inspect chunking without uploading or calling a model:

```powershell
.venv\Scripts\python.exe -m app.ingestion.chunk_documents
```

To upload the corpus into the configured Pinecone index and `meridian-logistics`
namespace, use the private local environment with a valid Pinecone key:

```powershell
.venv\Scripts\python.exe -m app.ingestion.ingest_documents
```

Upload invokes Pinecone embeddings and can incur usage charges. It upserts stable
chunk IDs; it does not automatically remove obsolete records if files are later
shortened or removed. Do not clear the namespace to add these documents. Docker
does not ingest files at startup; ingestion is a separate host-side operation.

After indexing, exercise the sample questions above and review retrieved IDs,
retained evidence, generated answers and actual citations. These prompts are a
manual review checklist, not an automatically executed evaluation catalog.
Filename-to-policy ID mappings are shared by retrieval and answer evaluation.

The existing 98-case benchmark and expectation files were not edited. Expanding
the corpus can change routes and evidence coverage, including questions that
previously required web fallback or clarification. Preserve the frozen baseline,
review changed expectations explicitly, and report new runs separately. Structural
checks and successful upload do not establish live-model answer quality.

## Verification on 2026-11-27

- Local chunking produced 154 nonempty chunks from 20 documents. Document IDs,
  chunk IDs, section metadata and evaluation mappings passed structural checks.
- The focused scorecard, retrieval-filtering, routing-investigation and tc-032
  regression suites passed: 43 tests, using controlled/offline model responses.
- Ingestion successfully upserted 154 records. Pinecone reported 154 vectors in
  the configured `meridian-logistics` namespace after upload.
- Four live top-five retrieval probes found the expected new document for
  OneDrive sync, private-code AI uploads, desktop Outlook send failures and
  GitHub SSH/SSO authentication. These probes used the question alone, without
  the graph's additional queries or answer-model calls.
- No full live answer-generation benchmark was run for the expanded corpus.
