# Outlook and Corporate Email Troubleshooting

| Field | Value |
|---|---|
| Document ID | KB-COL-0050 |
| Owner | Collaboration Services |
| Version | 1.0 |
| Last reviewed | 2026-11-27 |
| Classification | Internal - synthetic development content |
| Applies to | Employees using managed Microsoft 365 email |

> Synthetic Meridian Logistics procedure, not a real company's policy. Product guidance was checked against the official reference below; interface labels vary by Outlook version.

## Cannot Send or Receive Email

For Outlook send/receive failures, confirm internet access, then compare desktop Outlook with Outlook on the web using the corporate Microsoft 365 account. Check whether the issue affects one user, one recipient, or several colleagues. If only the desktop app fails, save drafts, restart Outlook, and install updates offered by the managed software channel. In classic Outlook, check that Work Offline is not enabled. Do not assume that option exists in every Outlook version.

If web email also fails, capture the displayed error and ask the Service Desk to check account access, licensing, mailbox capacity, and service health. Do not repeatedly reset a password that works in other corporate applications.

## Stuck Message or Rejected Attachment

For a stuck message, preserve its draft before removing it from the Outbox. Test with a short message without an attachment. If an attachment triggers a policy rejection, request an approved sharing method from the data owner. Do not rename an executable or use personal email to bypass a security control. This document defines no universal attachment-size limit.

## Missing Email and Unexpected Rules

Check Junk, Deleted Items, search filters, and any inbox rules you recognize. Unexpected forwarding or rules you did not create are potential security incidents: preserve the details and follow KB-SEC-0060. Do not forward suspicious messages to colleagues to ask whether they are safe.

## Shared Mailbox Access

Use KB-IAM-0027 to request shared mailbox permissions from the mailbox owner. Knowing the address does not grant access. Never sign in using another employee's credentials. Ask IT to verify permissions if access was approved but the mailbox remains unavailable.

## Escalation and Safe Evidence

Open a ticket at `https://help.meridian.example` with the timestamp and time zone, Outlook version, redacted error, web-versus-desktop result, and number of affected users. Exclude email bodies and attachments unless the restricted support channel and data owner permit them. IT checks service health and permissions before rebuilding a profile; employees must not delete local mail archives or profiles as a first step.

## References

- [Microsoft: Issues sending and receiving email](https://support.microsoft.com/en-us/outlook/issues-sending-and-receiving-email)
- Related internal procedures: KB-IAM-0027, KB-SEC-0060, POL-DATA-002.
