# Oxy Open WebUI 0.13.5 upgrade

This release integrates official Open WebUI 0.13.5 at `926f826eaef6179c092a936eede6c7363e425975` with the maintained fork at `49eea2f2d9912fb2054e1512954c16c11a85403d`. The previous official base was 0.13.3 at `b0e6098e940942281d9c83f3529ea117287a3a22`. The 0.13.4 changes are included. [Official release](https://github.com/open-webui/open-webui/releases/tag/v0.13.5) · [Previous overlay audit](oxy-0.13.3-upgrade.md)

## Fork decisions

| Behavior | Implementation |
| --- | --- |
| Skills and knowledge manifests | Retire the hand-port of official `445db6d0b`. Use native manifest ordering and memory deduplication after compaction. Reload previously shortened skills when needed. |
| Tool result size | Replace the old loop with native compact serialization and the persistent `tools.output_max_chars` setting. Use its effective value when bounding saved copies. Keep oversized corporate results off attached machines. |
| Bounded saved conversations | Move the fork's bounds onto normalized rows. Keep user text, assistant answers, approval state, protected branches and hidden context. Verify owner and contents before removing duplicate inline file text. Apply limits to imports, forks, reads and full-chat resaves. Preserve stable shortening across stale writes. The legacy dual-store repair refuses the new schema. |
| Structured tool history | On conversion, recover a nonempty legacy output when the row lacks it. Where both versions contain different outputs, retain both the visible transcript and the normalized analytics value. Partial saves preserve that distinction. |
| Timer backpressure | Preserve bounded dispatch, per-parent fairness, durable claims, atomic delivery and recovery using native message rows. Use the native machine identifier and retain the existing timer concurrency setting. |
| Embeddings and uploads | Retain query clipping, request-local embedding reuse, off-loop ingestion, efficient splitting, narrow status reads and original-only document handling. Keep native full-text flags and asynchronous batch indexing. |
| Managed tools and credentials | Preserve request-local tool lookup, credential-owner and delegated identity checks, request timeouts and scoped retry behavior. Use native machine/Tether interfaces. |
| Personal memory | Retain the owner-scoped managed prompt section and native-agent instructions. |
| Model settings and chat input | Preserve sparse category overrides, cached defaults before submit, duplicate-submit protection, Escape behavior, hidden model Skills picker and accurate compressed-image MIME. Keep native model categories and contributor-facing UI changes. |
| Signed-out tabs | A tab signed out from another tab opens the sign-in page instead of reconnecting its socket in a loop. After a server-side drop the page reconnects at once, then at most once every five seconds. A tab whose own session has run out takes over a newer session of the same user instead of signing it out. Official 0.13.5 and `dev` at `69d1a8890` have neither; retire when upstream covers them. |
| Corporate trust and runtime | Retain the fork's CA bundle, relevant build options and release regressions. Use the tagged upstream dependency lock and standard Dockerfile stages. |

## Database compatibility

The Alembic head changes from `9f6c2a8d1b43` through `c4e1a7d93b20`, `b7d4f1a2c960`, `d2f86c0b41ae` to `5e7a2c9d4b13`. Messages that used to live in a JSON chat body become authoritative message rows, with additional fields preserved in `chat_message.data`. A selected branch uses `chat.current_message_id`. Other revisions rename terminal grants, migrate resource tags and introduce note-folder and folder-view state.

Before switching either environment, rehearse upgrade and recovery on an isolated restore, including content, structured output, cursor, branch, grants and attachments. Review invalid Unicode and partial migrations. Update external owner-authorized chat readers, file-retention reference discovery, analytics model attribution and reader grants. Quiesce all old writers and run each migration once. After the new version accepts writes, preserve those writes and new-format fields through recovery.

## Configuration and validation

Set `TOOL_OUTPUT_MAX_CHARS=4000000` for the established cap. Inspect effective persistent settings for tool output, automations, subagent concurrency, RAG thresholds and user permissions. The direct-connections UI moves to authenticated devices. Sharing, webhooks, machine pairing, separate Users tool-category inheritance, and end-user folder access deserve explicit checks.

Frontend validation includes the production build, encryption bundle and fork tests. Backend checks cover normalized writes, history recovery, durable timer delivery, memory and tool identity, large-file behavior and model inheritance. Validate real serving and ingestion with the same image, test authentication, chat/tool results, model defaults and retrieval, then verify reader and scheduled-job behavior before promotion. Keep environment-specific measurement, immutable deployment pins and monitoring evidence with the deployment.
