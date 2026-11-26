# Managed Laptop: Performance, Storage, and Update Problems

| Field | Value |
|---|---|
| Document ID | KB-EUC-0030 |
| Owner | End User Computing |
| Version | 1.0 |
| Last reviewed | 2026-11-27 |
| Classification | Internal - synthetic development content |
| Applies to | Corporate-managed Windows and macOS laptops |

> Original synthetic Meridian Logistics support runbook. Device-specific repairs and update deadlines are determined by IT; this guide does not authorize administrator changes.

## Slow or Unresponsive Laptop

For a slow laptop, save work and note when the issue started. Close unused applications and restart when it is safe. Use Task Manager on Windows or Activity Monitor on macOS to identify high CPU, memory, or disk usage without terminating unfamiliar system processes. Record the application name, duration, and whether the problem occurs on battery, on power, or after connecting a dock.

Do not disable endpoint protection, encryption, management agents, or scheduled security scans to improve performance. If a security agent is consuming resources for a prolonged period, IT must investigate it.

## Low Disk Space

For low storage, review personal downloads and temporary files using approved operating-system cleanup features. Confirm important work is saved and synced to an approved corporate location before removing a local copy. Do not delete system directories, unknown application folders, mail archives, shared records, or files subject to a retention hold. Ask the data owner before deleting team files. Request a storage review if normal cleanup is insufficient.

## Pending Updates or Repeated Restart Requests

Connect the approved power supply and a reliable network, save work, then follow the managed update prompt. Capture the exact error and update identifier if installation fails. Do not download firmware or operating-system images from unofficial sites, modify update policy, or permanently postpone required security updates. IT decides whether a device needs a repair, managed retry, or approved exception.

## Crashes, Heat, and Hardware Faults

Record the stop/error code and whether the issue followed an update or peripheral change. Disconnect nonessential peripherals only after saving work. If a battery is swollen, the device smells burnt, or liquid damage is suspected, stop using it and contact IT; do not attempt repair or continue charging. Physical damage requires the hardware support process.

## Escalation

Send the asset tag, OS version, error code, start time, reproducible steps, and a redacted resource-usage screenshot through `https://help.meridian.example`. IT checks device health and compliance before recommending reinstallation. A reset or reimage requires an approved backup and confirmation of recovery arrangements.

## Related Documents

- KB-SW-0008: approved installation channels.
- POL-SEC-001: managed-device controls.
- POL-DATA-002: storage and retention rules.
