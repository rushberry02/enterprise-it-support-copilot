# OneDrive and SharePoint: Sync, Permissions, and Recovery

| Field | Value |
|---|---|
| Document ID | KB-COL-0052 |
| Owner | Collaboration Services |
| Version | 1.0 |
| Last reviewed | 2026-11-27 |
| Classification | Internal - synthetic development content |
| Applies to | Corporate OneDrive and SharePoint libraries |

> Synthetic Meridian Logistics procedure. Personal cloud accounts are not an approved destination for corporate files under this sample policy.

## Files Are Not Syncing

For a OneDrive sync failure, inspect the sync icon and error details. Confirm the client is running, signed into the intended work account, and not paused. Check internet access, local free space, and cloud storage capacity. Compare the affected file with the corporate web library. If quota is exhausted, request a review rather than deleting business records without authorization.

## Preserve Unsynced Work

Before resetting, unlinking, or reinstalling a sync client, preserve unsynced changes in an approved corporate location and contact IT. A green status for another file does not establish that this file uploaded. Do not delete the sync folder to fix the error: a synchronized deletion can affect other users. Do not run bulk rename or cleanup scripts against a shared library.

## Conflicting Copies and Locked Files

For a conflicting copy, keep both versions and agree with the document owner which changes to merge. Do not overwrite another employee's version automatically. If a file appears locked, close your own editing sessions and ask the owner to check theirs. An analyst can investigate persistent locks after confirming that no unsaved work will be lost.

## Access Denied and External Sharing

For Access Denied, verify the work account and request access from the site or document owner through KB-IAM-0027. Syncing a library does not grant permissions. Do not create an anonymous link or move the file into a personal cloud account to work around a denial. External sharing follows POL-DATA-002 and requires the correct recipient scope.

## Deleted or Overwritten Files

Check the corporate web library's recycle bin or version history, if available to your account. Ask IT before restoring a shared folder or rolling back a library because other employees' work may be affected. Recovery depends on configured retention, permissions, and deletion history; no recovery period or successful restore is guaranteed by this document.

## Escalation and References

Provide the redacted error, sync status, timestamp, affected library, and whether the web copy is current through the Service Desk. Keep sensitive filenames out of public screenshots.

- [Microsoft: Fix OneDrive sync problems](https://support.microsoft.com/en-us/onedrive/fix-onedrive-sync-problems)
- Related policies: KB-IAM-0027, POL-DATA-002.
