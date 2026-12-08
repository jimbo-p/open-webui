# Oxy Open WebUI 0.14.0 upgrade

The [official release](https://github.com/open-webui/open-webui/releases/tag/v0.14.0)
is pinned to `f8e9e6cef585b4bb83029d717ac4bef47ddb2a28`. The fork parent is
`bf80d8fa4ea7e465091e167cf167da2d08467eeb`, based on [0.13.5](oxy-0.13.5-upgrade.md).
The review includes the changes after that integration. Older retired backports stay retired.

## What upstream now covers

| Report or change | Release decision |
| --- | --- |
| Firefox input focus [35647](https://github.com/open-webui/open-webui/issues/35647) | Use upstream PR 35660 in full. Remove the alternate chat visibility rule. |
| Cross-tab logout [35648](https://github.com/open-webui/open-webui/issues/35648) | Use upstream PR 35661 for token removal. Retain bounded reconnects, delayed warnings and adoption of a newer session for the same user. |
| Busy timer parents [35645](https://github.com/open-webui/open-webui/issues/35645) | Use the native active-run check and requeue order. Keep one claim per parent per pass and hold capacity through the reply. |
| Stranded timers [35646](https://github.com/open-webui/open-webui/issues/35646) | Adopt the one-minute reclaim deadline from PR 35799. Keep locked claim checks, cancellation, retry handling and atomic publication. |
| OpenAPI lookup | Use the upstream registry and batched permission and valve reads from PR 35899. |
| Large files | Use upstream Markdown paragraph aggregation and projected polling. Keep bounded line and token processing, narrow initial reads and writes, error fallback, off-loop work and original-only uploads. Clear invalid citation offsets when shortening stored excerpts. |
| Build | Keep corporate trust and context exclusions. Use native dependencies and the upstream Node memory argument. |

## Remaining fork behavior

* Preserve bounded normalized chat history, user text, approvals, visible and analytics outputs, original attachments and protected branches. Read the effective tool limit on cold workers and preserve shortened copies across stale writes.
* Keep scoped tool identity, owner validation, revocation, timeouts, request retries and response cleanup on the runs API. Reject unsupported delegated credential types.
* Preserve owner-managed memory, settings locking, embedding reuse and clipping, bounded scheduling and the restriction on scheduling from scheduled turns.
* Keep sparse model defaults, hidden model Skills selection, duplicate-submit protection, Escape behavior and image MIME handling. Use the release's separate todos and project task categories.
* For externally managed pgvector schemas, check usable collection and metadata indexes by definition. Provision missing indexes before starting the release.

## Qualification

The frontend built with Node 22, all 15 frontend tests passed and the encryption
artifact verified. Exercise the retained backend and database regressions,
then repeat relevant checks in the exact candidate image. Verify typed readiness,
version, browser focus and reconnects, identity, model defaults, automation,
uploads, citations and retrieval in both deployment roles before promotion.

Run the nine revisions from `5e7a2c9d4b13` to `3b7e1c9a5f20` once on a connected
database with old writers stopped and automatic migrations disabled. Preserve a
tested recovery point. API key hashing is irreversible. Replace integrations that
read plaintext keys, review renamed tools and run APIs, and compare effective
settings and access grants before opening traffic. A previous image alone cannot
undo the data changes.
