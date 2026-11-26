# Wi-Fi, DNS, and Office Network Troubleshooting

| Field | Value |
|---|---|
| Document ID | KB-NET-0043 |
| Owner | Network Operations |
| Version | 1.0 |
| Last reviewed | 2026-11-27 |
| Classification | Internal - synthetic development content |
| Applies to | Corporate-managed laptops on office or remote networks |

> Synthetic Meridian Logistics procedure. Corporate network names, DNS addresses, and configuration values must come from IT, not this guide.

## Connected to Wi-Fi but No Internet

For Wi-Fi with no internet, check airplane mode, wireless status, signal strength, and whether another device on the same network works. Reconnect to a known network, then try an approved wired connection or mobile hotspot. Restart a home router only if you control it; employees must not restart shared office network equipment. On Windows, the built-in Network and Internet troubleshooter can help identify the failing connection.

## Distinguish Network, VPN, and Application Problems

Test a public website and a second approved application. If all public access fails, investigate the local connection first. If public websites work but private applications fail remotely, follow KB-NET-0042 for the corporate VPN. If one application alone fails, record its error and ask its owner or the Service Desk to check availability and access.

## Corporate Wi-Fi Certificate or Sign-In Failure

Check automatic date and time, then record the certificate or authentication error. Stop if the network presents an unexpected certificate warning. Do not accept an unknown certificate, remove managed profiles, or share a colleague's sign-in. IT verifies the managed wireless profile, device certificate, enrollment, and account state.

## DNS Errors and Safe Diagnostics

For a DNS error, note the affected hostname and compare another approved network. At IT's request, Windows users can run `ipconfig /all` and `nslookup <approved-hostname>` for read-only diagnostics. Results contain internal network details: share only through the restricted support ticket. A failed ping does not prove a service is down because ICMP may be blocked. Do not change corporate DNS to a public resolver, edit the hosts file, or disable firewall rules as a workaround.

## Escalation

Report the asset tag, office/site or remote network, timestamp, redacted error, public-versus-private reachability, and affected user count. Report several affected employees as a possible shared outage. Never include Wi-Fi passwords. Contact `https://help.meridian.example`; use the established phone channel if the portal is unreachable.

## References

- [Microsoft: Fix Wi-Fi connection issues in Windows](https://support.microsoft.com/en-us/windows/experience/connectivity-networking/fix-wi-fi-connection-issues-in-windows)
- Related procedures: KB-NET-0042, POL-SEC-001.
