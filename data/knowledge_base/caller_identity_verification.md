# Service Desk Caller Identity Verification

| Field | Value |
|---|---|
| Document ID | KB-SD-0003 |
| Owner | Service Desk and Identity and Access Management |
| Version | 1.0 |
| Last reviewed | 2026-11-27 |
| Classification | Internal - synthetic development content |
| Applies to | Analysts performing account recovery or identity-sensitive requests |

> Synthetic Meridian Logistics procedure. Knowledge of this procedure is not proof of identity and does not authorize the copilot to recover accounts.

## Verify Before an Account Change

Before password reset, MFA recovery, or another sensitive account change, use the approved identity-verification workflow. Resolve the employee through trusted directory records, then call back using a number already on file. Do not use a replacement number supplied during the same request. Employee ID, manager name, email signature, caller ID, or knowledge of a ticket alone is insufficient proof.

Use an approved additional verification factor appropriate to the request's risk. If the registered phone is unavailable, use the established manager-assisted verification process through independently verified corporate channels. Do not disclose directory information to help a caller pass verification.

## Secrets Are Never Verification Evidence

Never ask an employee to disclose a current password, OTP, recovery code, private key, session cookie, or access token. Do not ask them to approve an unrelated push notification. Recovery enrollment links or temporary credentials, where authorized by KB-IAM-0011 or KB-IAM-0015, are delivered only through those approved recovery channels, never copied into copilot chat or ticket notes.

## Verification Fails or Pressure Is Applied

If verification cannot be completed, stop the account change and escalate to IAM. An urgent deadline, senior job title, video call appearance, or manager message from an unverified channel does not waive the process. Suspected impersonation or repeated attempts follow KB-SEC-0060. Do not confirm whether a high-value account exists to an unverified caller.

## Record and Escalate Safely

Record the ticket ID, verification outcome, method category, analyst, time, and approving workflow reference. Do not record challenge answers, copies of identity documents, or secret values in routine notes. Collect any exceptional identity evidence only through the restricted IAM process with its approved retention rules. Successful verification permits the authorized recovery procedure; it does not grant unrelated resource access.

## Related Documents

- KB-IAM-0011: Password Reset and Account Unlock.
- KB-IAM-0015: MFA Enrollment and Recovery.
- KB-IAM-0027: Access Requests and Approvals.
- KB-SEC-0060: Security Incident Reporting.
