# Phishing, Lost Devices, and Security Incident Reporting

| Field | Value |
|---|---|
| Document ID | KB-SEC-0060 |
| Owner | Security Operations Center and Service Desk |
| Version | 1.0 |
| Last reviewed | 2026-11-27 |
| Classification | Internal - synthetic development content |
| Applies to | Employees and contractors |

> Synthetic Meridian Logistics incident runbook. Contact addresses use the fictional `.example` domain and must be replaced before real organizational use.

## Suspicious Email or Message, Not Yet Opened

For suspected phishing, do not follow links, open attachments, scan QR codes, reply, or approve a requested sign-in. Use the organization's configured report-phishing control if available; otherwise contact the Service Desk or SOC through an independently known channel. Verify an unusual payment or credential request using a trusted contact method rather than contact details inside the message. Do not forward suspicious attachments to colleagues.

## Clicked a Link or Entered Credentials

Stop interacting with the page. Immediately contact the SOC at `security@meridian.example` and the established Service Desk channel. State what happened and when without including the password or token. IAM/Security coordinates credential reset, token revocation, session review, and recovery. Closing the page or changing a password alone may not end an existing attacker session. Unexpected MFA prompts must be denied and reported.

## Suspected Malware or Ransomware

If files unexpectedly become encrypted or malware is suspected, stop ordinary work. Disconnect network connectivity if safe and notify the SOC using another trusted device. Do not run cleanup tools, delete evidence, restore files, or power-cycle repeatedly unless Security directs it. Do not reconnect until cleared. Physical safety takes priority if the device is damaged or unsafe.

## Lost or Stolen Laptop, Phone, or Security Key

Report immediately, even outside ordinary working hours, through the established phone channel if corporate access is unavailable. Provide the asset identifier, last known location/time, and whether corporate accounts were accessible. Do not attempt to confront a thief or independently wipe equipment. Security coordinates revocation and any authorized remote action. Lost MFA devices also follow KB-IAM-0015.

## Accidental External Sharing

Report the affected system, recipient, data classification, timestamp, and link identifier using a restricted channel. Do not copy the exposed data into the incident ticket. Security and the data owner coordinate containment, evidence preservation, and any required notifications. Do not promise a notification deadline or legal outcome from this guide.

## References

- [CISA: Phishing and spoofing tip sheet](https://www.cisa.gov/sites/default/files/publications/phishing_and_spoofing_tip_sheet_2022_092022.pdf)
- Related procedures: KB-IAM-0011, KB-IAM-0015, POL-DATA-002.
