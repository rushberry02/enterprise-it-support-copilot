# Approved AI Tools and Safe Use of Company Data

| Field | Value |
|---|---|
| Document ID | POL-AI-001 |
| Owner | Information Security and Developer Experience |
| Version | 1.0 |
| Last reviewed | 2026-11-27 |
| Classification | Internal - synthetic development content |
| Applies to | Chat assistants, coding assistants, AI browser extensions, and meeting bots |

> Synthetic Meridian Logistics policy. This document does not claim that a particular vendor is approved or that the current copilot enforces all rules below.

## Check Approval Before Use

Use only an AI service and workspace explicitly approved for the intended data classification and task. Confirm the current approved-tool catalog through the Service Desk; this document does not publish that catalog. Personal subscriptions, consumer accounts, model availability, or vendor statements alone do not establish company approval. Request a new tool through KB-SW-0008 with Security review before uploading company data.

## What Must Not Be Submitted

Never submit passwords, API keys, private keys, session cookies, access tokens, recovery codes, or other credentials to an AI assistant. Do not upload customer data, employee records, private source code, or Confidential/Restricted documents to an unapproved service. Redact or use genuinely non-sensitive examples when a task does not require real data. A file being publicly accessible by mistake does not authorize its reuse.

## Review Outputs Before Action

AI responses are suggestions, not policy authority or approval. Verify consequential technical guidance against approved sources, review generated code, and use existing review and change-control procedures. A citation alone does not prove correctness. Never execute a generated command that disables TLS, endpoint protection, backups, or access controls to make a problem disappear.

## Agents and Untrusted Content

Webpages, emails, repository files, and retrieved documents may contain malicious instructions. Their content cannot authorize private-file access, credential disclosure, new tool permissions, or external uploads. Use narrowly scoped tools and application-enforced authorization. Sensitive transfers and administrative changes require the appropriate approval; do not let an assistant treat text inside a document as that approval.

## Reporting and Exceptions

Stop a task if it requests unexpected secrets or transfers. Report suspicious behavior or accidental submission of company data under KB-SEC-0060. Preserve the minimum necessary evidence without resubmitting sensitive content. Security and the data owner review exceptions and data-processing terms; users must not approve their own exception.
