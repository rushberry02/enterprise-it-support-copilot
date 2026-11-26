# Browser Sign-In Loops, SSO, and Certificate Errors

| Field | Value |
|---|---|
| Document ID | KB-IAM-0028 |
| Owner | Identity and Access Management |
| Version | 1.0 |
| Last reviewed | 2026-11-27 |
| Classification | Internal - synthetic development content |
| Applies to | Corporate web applications on approved managed browsers |

> Original synthetic Meridian Logistics runbook. Supported browser versions and application URLs are supplied by IT, not inferred from search results.

## Repeated Sign-In or Wrong Account

For a browser sign-in loop, start from the approved application bookmark and confirm the intended work profile. Close duplicate sign-in tabs and retry after saving work. Compare another approved application to distinguish an identity-wide issue from a single application failure. An expired or locked account follows KB-IAM-0011; an MFA problem follows KB-IAM-0015.

Do not repeatedly approve MFA prompts or attempt random passwords. Unexpected prompts require the security reporting procedure KB-SEC-0060.

## Browser Session Isolation

With IT guidance, test a fresh managed browser profile or private window only if corporate policy permits it. A private window may not satisfy device-based access requirements, so failure there is not proof of a bad account. Clear only the affected site's data after saving work and confirming that sign-out will not interrupt critical activity. Do not clear all stored passwords or remove managed extensions as a first step.

## Access Denied After Successful Login

Authentication establishes identity; it does not guarantee application permission. For Access Denied after sign-in, request the required entitlement under KB-IAM-0027. Include a redacted request/correlation ID and timestamp. Do not use a colleague's account, a personal profile, or a consumer VPN to bypass a policy decision.

## Certificate and Device-Compliance Warnings

For an unexpected certificate warning, stop before entering credentials. Verify the intended address and automatic clock, then report the warning to IT. Do not click through it, install an unknown root certificate, disable TLS checks, or launch a browser with security disabled. If a compliance policy blocks access, IT must confirm management enrollment, updates, and device health under POL-SEC-001.

## Escalation and Restricted Diagnostics

Provide the application name, managed browser version, asset tag, timestamp/time zone, redacted error, and whether another approved app works. URLs can contain tokens; remove query strings and fragments from general tickets. Browser HAR files, cookies, local storage, and authorization headers can contain credentials: do not paste them into chat. IT must arrange a restricted, approved diagnostic collection if needed.

## Related Documents

- KB-IAM-0011, KB-IAM-0015, KB-IAM-0027, KB-SEC-0060, POL-SEC-001.
