# Data Classification, Storage, and External Sharing

| Field | Value |
|---|---|
| Document ID | POL-DATA-002 |
| Owner | Information Security and Data Governance |
| Version | 1.0 |
| Last reviewed | 2026-11-27 |
| Classification | Internal - synthetic development content |
| Applies to | Business documents, source code, customer information, and support evidence |

> Synthetic Meridian Logistics policy template. Retention schedules and legal requirements must be obtained from the authorized company owner; they are not invented here.

## Classification Levels

Meridian uses Public, Internal, Confidential, and Restricted labels in this sample policy. Public information is approved for publication. Internal information is for authorized company users. Confidential information includes nonpublic business plans, private source code, and customer records. Restricted information includes authentication secrets and especially sensitive records designated by their owner. When uncertain, ask the data owner before sharing; do not assume an unlabeled file is public.

## Approved Storage

Store business documents in approved corporate OneDrive or SharePoint locations with appropriate access. Store source code in the approved corporate repository. Use an approved secrets manager for credentials; secrets must not be stored in tickets, source files, chat, or ordinary document libraries. Do not copy work into personal email, personal cloud storage, or unmanaged USB devices. A sync error does not authorize a less secure destination.

## Sharing Outside the Company

The data owner must approve the business purpose, recipient, and minimum necessary content. Security reviews Restricted information and exceptions. Use an approved service with identified recipients, appropriate access scope, and expiry where supported. Anonymous/public links are not permitted for Confidential or Restricted data. Review recipient addresses before sending and remove access when no longer needed.

## Support Logs, Screenshots, and AI Inputs

Redact passwords, tokens, cookies, personal data, and unnecessary customer content before submitting support evidence. Treat browser traces and debug logs as potentially sensitive. Use restricted support channels for necessary sensitive evidence. Uploading a file to an AI service counts as data sharing and follows POL-AI-001; a paid account alone does not establish approval.

## Retention and Recovery

Follow the record owner's approved retention schedule and any preservation hold. This document defines no universal retention period or guaranteed backup/recovery window. Do not delete records to resolve storage pressure without checking ownership and retention. Coordinate restorations of shared data with the owner and IT. Accidental exposure follows KB-SEC-0060 immediately.
