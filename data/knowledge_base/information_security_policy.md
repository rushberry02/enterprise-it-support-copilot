# Information Security and Managed Device Policy

| Field | Value |
|---|---|
| Document ID | POL-SEC-001 |
| Owner | Information Security |
| Version | 1.0 |
| Last reviewed | 2026-11-27 |
| Classification | Internal - synthetic development content |
| Applies to | Employees, contractors, and corporate-managed systems |

> Synthetic Meridian Logistics policy template. It is not a compliance certification or evidence that the application technically enforces each control.

## Managed Device Requirements

Corporate systems must use approved device enrollment, supported software, security updates, disk encryption, and endpoint protection as assigned by IT. Users must not disable antivirus, endpoint detection, firewall, encryption, logging, or device management, even to troubleshoot slowness or VPN connectivity. Device noncompliance requires IT remediation, not bypassing the access check.

## Account and Privileged Access

Use individual corporate identities and the approved MFA methods in KB-IAM-0015. Never share passwords, tokens, keys, or one-time codes. Follow KB-IAM-0011 for password requirements rather than inferring a different password policy from this document. Privileged access requires an approved, limited scope under KB-IAM-0027; employees do not receive standing local administrator rights by default.

## Software and Network Controls

Install software only through KB-SW-0008. Corporate remote access uses the managed VPN in KB-NET-0042. Personal VPN applications, unknown browser extensions, unapproved remote-control tools, certificate-check bypasses, and unauthorized security-control changes are prohibited. Developers must not disable TLS verification to make Git, package managers, or internal clients connect.

## Loss, Compromise, and Reporting

Report lost or stolen devices, suspected malware, credential exposure, unexpected MFA prompts, or accidental data sharing immediately through KB-SEC-0060. Do not investigate an attacker, erase the device, or delete evidence independently. Security coordinates containment, session revocation, and recovery; the Service Desk records only necessary, nonsecret details.

## Exceptions

An exception requires a documented business need, Security approval, an accountable owner, compensating controls, and an expiry/review date before the exception is used. An email asking for urgency, an AI-generated recommendation, or an application error is not approval. This policy does not define universal patch deadlines, retention periods, or guaranteed response times beyond explicitly published procedures.

## Related Documents

- POL-SEC-007: Acceptable Use.
- POL-DATA-002: Data Classification and Sharing.
- POL-AI-001: Approved AI Tools.
- KB-SEC-0060: Phishing and Security Incident Reporting.
