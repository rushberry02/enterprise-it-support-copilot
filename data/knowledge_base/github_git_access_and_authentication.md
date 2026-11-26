# GitHub and Git: Repository Access and Authentication

| Field | Value |
|---|---|
| Document ID | KB-ENG-0020 |
| Owner | Developer Experience and IAM |
| Version | 1.0 |
| Last reviewed | 2026-11-27 |
| Classification | Internal - synthetic development content |
| Applies to | Approved corporate GitHub organizations and managed developer workstations |

> Synthetic Meridian Logistics procedure. Organization membership, repository permissions, and credential policy must be approved internally; GitHub product references do not establish company authorization.

## Repository Not Found or Access Denied

Confirm the repository URL with its owner and check that the browser uses the approved work account. Verify the organization invitation and any required SSO session. Request repository or team membership through KB-IAM-0027. A private repository can appear unavailable when permission is missing; do not assume it was deleted. Public documentation cannot grant access to a private repository.

## SSH Permission Denied (publickey)

For `Permission denied (publickey)`, verify the selected SSH identity and whether the approved public key is registered with the correct GitHub account. On GitHub.com, `ssh -T git@github.com` can test authentication; company-hosted endpoints require their actual approved host. Verify any first-use host fingerprint through official trusted information before accepting it. If authentication succeeds but repository operations fail, investigate repository authorization separately.

For an organization using SSO, an SSH key may also need organization authorization after signing in through the identity provider. Follow the GitHub SSO reference below. Do not use a personal account or another employee's key to bypass access controls.

## HTTPS Authentication and Credential Errors

Use the approved credential manager and company-approved authentication flow. Do not embed tokens in clone URLs, shell history, scripts, or tickets. An expired or revoked credential requires the approved renewal process; this guide does not authorize broad token scopes. Never paste a private SSH key, token, or recovery code into the copilot.

## Protect Work and Escalate

Do not delete the repository, run destructive reset commands, or disable TLS verification to fix authentication. Preserve uncommitted work. Send a redacted error, timestamp, Git version, authentication method, and repository identifier through the restricted Service Desk ticket. Verbose logs and remote URLs must be checked for secrets before sharing. Suspected exposed credentials follow KB-SEC-0060.

## References

- [GitHub: Permission denied (publickey)](https://docs.github.com/en/authentication/troubleshooting-ssh/error-permission-denied-publickey)
- [GitHub: Authorizing an SSH key for SSO](https://docs.github.com/en/enterprise-cloud@latest/authentication/authenticating-with-single-sign-on/authorizing-an-ssh-key-for-use-with-single-sign-on)
