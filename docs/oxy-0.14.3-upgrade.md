# Oxy Open WebUI 0.14.3 upgrade

The [official release](https://github.com/open-webui/open-webui/releases/tag/v0.14.3)
is pinned to `dd63cdd5ee1124ca10ac73bdea8fae7744dc5be5`. The fork parent is
`51a0799aa56d092318935c00f9ab31c0a01210b3`, based on [0.14.0](oxy-0.14.0-upgrade.md).
Every remaining fork change was compared with this release. Where the release covers
the purpose of a change, its own code is used unmodified.

## Retired in this release

| Fork change | Why it is no longer needed |
| --- | --- |
| Saved-chat size bounds and their repair tool | A save now writes only the changed rows, and the file tool that produced the oversized chats respects its limit. A synthetic chat of 100 million characters opened in 2.1 s and was usable in a browser after 8 s. Chats can grow again, so check their sizes after release. |
| Second copy of tool output, conversion patch in `5e7a2c9d4b13` | The conversion has run. Later saves keep the visible answer. |
| Separate stream time limit, timeout wording, resend after a gateway error page | The release never shows an empty error and takes its limits from settings (below). Error pages no longer cause resends in practice. |
| Row-locked saves of per-person tool settings | No tool or function in use has such settings. |
| Response-stream cleanup order, request deduplication | Covered by the runs API. |
| Run cleanup order | Not covered, and not needed so far. The release removes a finished run from Redis before it takes it off the process's own list. If Redis fails at that moment, the chat counts as busy until someone presses Stop or the process ends. |
| Pooled tool-server reads, cached OpenAPI lookup | Covered by the session pool and batched reads. |
| Timer claim, requeue, cancellation and recovery logic | The release checks for a running answer before it loads the chat and reclaims stranded timers. Only the per-worker cap remains. |
| Markdown splitter copy, most of the token splitter copy, narrow file status reads | The release has its own splitters without LangChain and reads file status narrowly. |
| Off-loop hashing of extracted text, narrow last updates of a file | Only texts of hundreds of megabytes notice (see Uploads). |
| Adoption of a newer session after sign-out in another tab, delayed warnings, pause after a failed reconnect | Browser sessions live in cookies and are announced between tabs. When a session is ended elsewhere, an open chat, note, list or workspace page asks for a new sign-in within about a second and opens at most four live connections (checked in dev, each page alone). |
| Wait for default tools before sending, second-send guard, stored type of compressed images | The release publishes models after their tools and clears the message box first. |
| Second check against scheduling from a scheduled turn, model Skills clean-up script, Cypress tests | The first check already removes the tool. The script did its one job. The tests relied on a browser-stored token. |

## Remaining fork behavior

* **Identity for companion services.** `GET /api/v1/auths/verify` resolves a tool caller. Its verification
  context now carries `sid`, so a delegated check stops when that sign-in is ended.
* **Managed memory.** The managed section of a system prompt survives stale tabs and settings saves.
* **Files kept as originals.** Spreadsheets, GIS, CAD and BI files are stored without text extraction.
  So is a ZIP that holds such files and no document (added after the release, December 25).
* **Retrieval.** All files attached to a question share one embedding of it, also when the service refuses it. A query
  too long for the embedding model is clipped. Token chunks omit `start_index`, which nothing reads and which is slow to
  compute with an overlap. pgvector uses the externally managed schema. The token splitter keeps its tokens in an array.
  As a Python list they take 40 bytes each, and a 480 MB text then needs 10.4 GB of memory instead of 4.9 GB.
* **Silent model requests.** A model call that loses its connection before an answer begins is sent once more. So is a
  streamed one that gets no response at all. The gateway may finish the first call too, so a resend can cost twice.
* **Connected machines.** The full text of a tool result over the size limit is not saved to a connected machine.
* **Scheduling.** Scheduled turns cannot manage automations. Sub-agents, timers and messages that such a turn starts
  still can, as before. One worker starts at most `TIMER_MAX_CONCURRENT` timers at once. The limit now covers starting a
  reply, no longer the whole reply. A pile of timers in one chat can delay the timers of other chats.
* **Models.** Administrator defaults for built-in tools merge per category, in the server and in the model editor.
  The editor does not offer Skills.
* **Interface.** The new-chat page waits for the model list, "Last, First" names are greeted by first name, and
  Escape does not clear the selected tools. A message goes out with a file whose text could not be read: the
  file is stored and tools can open it, and the warning stays (added after the release, December 25).
* **Build.** Corporate certificates.

## Settings that belong to this image

| Setting | Value | Reason |
| --- | --- | --- |
| `AIOHTTP_CLIENT_TIMEOUT` | 1800 | Total limit for a streamed answer. It replaces `AIOHTTP_CLIENT_STREAM_TOTAL_TIMEOUT`. |
| `AIOHTTP_CLIENT_STREAM_IDLE_TIMEOUT` | 600 | A silent model is asked again after ten minutes, then ends. |
| `AIOHTTP_CLIENT_TIMEOUT_TOOL_SERVER`, `AIOHTTP_CLIENT_TIMEOUT_EMBEDDING` | 600 | Both would follow the first value. |
| `ACCESS_TOKEN_MAX_AGE` | 4w | Tools and app pages use this token for as long as today. Ending the session stops it at once. |
| `ENABLE_CANVAS`, `ENABLE_ARTIFACTS`, `ENABLE_RUNTIMES` | false | New features start switched off. |
| `ENABLE_TETHER` | false | 0.14.0 offers it to everyone. The switch is new. |
| `ENABLE_REAUTHENTICATION` | false | Off until the identity provider is shown to return the sign-in time. |

`AIOHTTP_CLIENT_STREAM_TOTAL_TIMEOUT`, `OPENAI_API_NO_RESPONSE_RETRIES`, `ENABLE_ORJSON` and the `CHAT_*` bounds no
longer have an effect.

## If these change

* If a tool or function gets per-person settings (`UserValves`), restore the two row-locked saves in `models/tools.py`
  and `models/functions.py`. Without them, two saves at the same moment can lose one person's values.
* A saved code automation that calls `builtin.list_automations` or `builtin.manage_automation` is accepted when it is
  saved and fails when it runs. None exists today.
* The large-chat bounds can return if ordinary chats grow far beyond 100 million characters. Measure them a few weeks
  after release.

## Uploads compared with 0.14.0

Two servers of the same size took the same files, with 20 simulated people working beside the uploads. Six text files of
20 to 40 MB at once finish in 272 s (0.14.0: 265 s), and one file of 120 million characters in 247 s (245 s). A 480 MB
text takes 1,149 s (1,123 s) and 4.9 GB of memory (4.3 GB). While a file is read, the longest pauses are as long as
before or shorter. They come from the text clean-up (`ftfy`), which treats a line as one piece in both releases. The end
of the 480 MB text holds up all other work of the process for 6 s, against 2 s before. Processing uploads on the
ingestion service would keep that away from chats.

## Data and sessions

The six revisions from `3b7e1c9a5f20` to `a8c3e5f2d917` add tables and two columns, and drop `auth.active` and
`pinned_note`. Additions can run beside 0.14.0; the two removals wait until no 0.14.0 process is left. A session token
issued by 0.14.0 has no `sid`, so everyone signs in once. Sign-in no longer returns a token to page scripts; companion
pages must use the cookie or their own credential.

## Qualification

| Artifact | Value |
| --- | --- |
| Image source | `76735b3e2275bddd779ddb582130e55715ce630c`; later commits on this branch only change this record |
| Build arguments | `BUILD_HASH=<source>`, `BUILD_CHANNEL=main`; `USE_SLIM`, `USE_CUDA` and `USE_OLLAMA` false |
| Image | tag `v0.14.3-oxy1-76735b3e2`, `sha256:932875c0726a5992ad8ab1f22f76044add55e5e17b83497e409d21f59b52cf1a` |

* **Tests in the image:** 188 backend tests passed, six of them on PostgreSQL.
* **Schema:** the six revisions were applied while 0.14.0 served, undone, and applied again, without a failed request.
* **Dev:** a shared test environment was moved to this release, back to 0.14.0 and forward again while test traffic ran.
  No request failed and every replaced server exited cleanly. Browser checks for sign-in, chat, files, tools, companion
  pages, automations, timers and sign-out passed after each move, and an API comparison with 0.14.0 found no difference
  that a client of ours reads. Those moves used an earlier build. This image adds the shared query embedding, the second
  try for calls that are not streamed and the rule for connected machines, and passed the browser checks again.
* **Side by side:** a private copy ran both releases on one set of settings. 268 differently configured assistants sent
  the model the same instructions, parameters, file text and title requests. Only descriptions of built-in tools differ.
