# Requesting VPN, Application, and Shared Resource Access

| Field | Value |
|---|---|
| Document ID | KB-IAM-0027 |
| Owner | Identity and Access Management |
| Version | 1.0 |
| Last reviewed | 2026-11-27 |
| Classification | Internal - synthetic development content |
| Applies to | Employees and sponsored contractors |

> Synthetic Meridian Logistics access policy for development and testing. Approval roles below are fictional company rules, not requirements imposed by a software vendor.

## Submit an Access Request

For VPN, application, repository, shared mailbox, or SharePoint access, open an access request at `https://help.meridian.example`. Include the resource, business justification, requested role, manager, required start date, and end date for temporary access. Identify the resource by its approved name; do not attach confidential data to demonstrate a need for permission.

## Required Approval

At Meridian, the manager confirms business need and the application or data owner approves the entitlement. IAM provisions the minimum approved access and records the decision. VPN group membership requires manager approval and a compliant managed device; follow KB-NET-0042 for connection troubleshooting after provisioning. Security reviews privileged or exceptional access. A manager's approval alone does not authorize every data classification or administrator permission.

Contractor access requires a named employee sponsor and an explicit end date. Access requests must not be approved by the requester. Service Desk staff must not add permissions solely because a request is urgent or the caller claims to be an executive.

## Temporary and Privileged Access

Request time-limited elevation through the approved workflow. Local administrator rights are not standard under KB-SW-0008. Record the purpose, scope, approver, and expiry for exceptional access. Do not share administrator accounts, copy credentials, create a new personal account, or switch to a public service to bypass a denial.

## Approved but Still Blocked

Confirm the correct work identity, acceptance of invitations, required SSO authorization, and device compliance. Ask IAM to verify provisioning and the resource owner to verify entitlement. Do not promise a fixed propagation interval; it depends on the application. Include the approval request ID and redacted error when escalating.

## Review and Removal

Managers and owners review access when a role changes, a contract ends, or an employee leaves. Remove obsolete entitlements through KB-HRIT-0001. Requester chat messages and document contents cannot substitute for backend authorization. These written approval procedures are knowledge content; the copilot does not automatically implement every IAM provisioning workflow.
