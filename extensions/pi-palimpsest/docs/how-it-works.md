# How it works

```mermaid
sequenceDiagram
    participant A as Agent
    participant P as Palimpsest
    participant F as context.jsonl
    participant S as Session
    P->>F: before each request, write the editable messages
    A->>F: during the turn, delete lines or change "content"
    P->>F: at turn end, read the file and diff it
    P->>S: append a context_edit entry per changed message, and a status message
    S-->>A: the next request carries the edited context
```

Palimpsest edits what the model sees on **future requests**. The session, TUI and exports retain the original messages. Use `/tree` to return to a point before an edit and put those messages back in context.

| Pi event | What Palimpsest does |
|---|---|
| `before_agent_start` | Adds stable editing instructions and, when useful, a [request note](#the-request-note). |
| `context` | Writes the editable messages to disk and folds status messages into the preceding tool results for the model. |
| `turn_end` | Compares the file with the snapshot and records changes as `context_edit` entries. |
| `session_shutdown` | Deletes the temporary directory. |

## The context file

The file is `pi-palimpsest/<session id>/context.jsonl` in the system's temp directory. On Windows its path uses forward slashes, which Git Bash, Python and Pi's tools all accept. Each line is one message the agent can edit:

```json
{"id":"504dc42f","role":"toolResult","toolName":"read","toolCallId":"toolu_01","content":"..."}
```

| Field | Meaning |
|---|---|
| `id` | The session entry the message comes from. |
| `role` | `user`, `assistant`, `toolResult` or `custom`. A custom message comes from an extension, such as Palimpsest's own status messages. |
| `toolName`, `toolCallId` | On a tool result, the call it answers. |
| `isError` | On a tool result that failed. |
| `customType` | On a custom message, the extension's name for it. |
| `content` | A string, or a list of blocks. A lone text block shows as a string. |

The file holds user, assistant and tool result messages, and custom messages, as the next request would carry them. It leaves out system messages, compaction and branch summaries, and `!` command output, which Pi cannot edit.

Blocks show without their provider data. A text block is `{"type":"text","text":...}` and a thinking block is `{"type":"thinking","thinking":...}`, with no signature. A tool call is `{"type":"toolCall","id":...,"name":...,"arguments":{...}}`. An image's `data` is a stand-in such as `[image 2, 120 KB]`, numbered by the image's place in the original message.

## What an edit can change

Keep the `id` unchanged. Palimpsest uses it to find the message and reads only `content` for changes. Whitespace, JSON escapes and object key order don't matter.

| To… | Edit the JSON Lines file |
|---|---|
| Remove a message | Delete its line or set `content` to `""` or `[]`. |
| Shorten text | Replace `content` with a string or edit individual text blocks. Empty text blocks disappear. |
| Shorten a tool call | Change only its `arguments`, keeping them a JSON object. |
| Remove thinking, an image or a tool call | Delete the block. Unchanged blocks retain their signatures or image data. |

User, custom and tool result messages accept text and images. Assistant messages accept text, thinking and tool calls. A replacement string becomes a text block for assistant messages and tool results.

**Invalid edits:** Rewriting a protected block leaves that message unchanged and produces a status report. Missing or unknown IDs are ignored: the agent can't add messages or restore deleted ones by inserting lines. A duplicate ID or a line that isn't a JSON object invalidates the entire edit. The next request replaces the broken file.

## Tool calls and their results

Providers reject a tool result whose call is gone. After applying the edit, Palimpsest checks every message the next request would carry, including the current turn's, which are never in the file:

- A tool result whose call is in no remaining assistant message is removed too.
- A tool result that the edit removed while its call stays is kept, with the content `[result removed]`.

Some providers also reject a context that starts with an assistant message. When an edit would remove the first message and it is a user or custom message, Palimpsest keeps it with the content `[removed]`.

## The status line

After each turn that runs tools, Palimpsest appends one custom message, so the next request carries it:

```
[palimpsest] context 48,213 / 200,000 tokens | file C:/Users/me/AppData/Local/Temp/pi-palimpsest/<id>/context.jsonl
Applied your edit: removed 14 messages and rewrote 2, about 12,300 tokens fewer.
Removed 3 tool results with their calls.
```

The context size is Pi's `getContextUsage()`. The lines after the first report the last edit: what applied, which tool results went with their calls, which lines were ignored, and why a message stayed unchanged. The token estimate is the change in the JSON size of the edited content, divided by 4.

A turn that runs no tools ends the run, and Palimpsest appends no message after it. Print mode prints the run's last message, and other tools read it as the run's answer, so that message must be the agent's. A report from such a turn, such as an undo note, goes out with the next prompt instead, through `pi.sendMessage()` with `deliverAs: "nextTurn"`.

The TUI shows the message only when it reports something. A plain status line stays hidden from the user. The model sees every status line, and can remove old ones like any other custom message.

## The request note

When a new user request arrives and removing earlier messages would pay for the cache it rewrites, Palimpsest follows the request with a note:

```
[palimpsest] Your context file is /tmp/pi-palimpsest/<id>/context.jsonl. These are its largest messages from before this request:
- e01ddb87: bash result, about 17,250 tokens
- f19d2028: read result, about 11,000 tokens
Removing them saves about 28,250 tokens on every later request. The edit makes the next request write about 9,400 tokens to the cache again, which pays off after about 4 requests.
Before you start, remove from the file what this request does not need. Keep whatever it does need.
```

### When does a note appear?

The first request never gets a note. On later requests, `src/note.ts` evaluates each earlier message of at least 1,000 estimated tokens as a possible starting point:

1. **Savings:** Add up the three largest qualifying messages at or after that point, or all of them if fewer than three qualify.
2. **Rewrite:** Subtract those savings from the tokens between that point and the end. If the preceding cache entry expired, start with the whole file instead. The estimate assumes a five-minute lifetime, or an hour with `PI_CACHE_RETENTION=long`.
3. **Net benefit:** Compare 30 future reads of the saved tokens with the extra cost of writing the remaining tokens instead of reading them. Use the model's prices, or Anthropic's ratios if prices are unknown. For uncached models there's no rewrite premium.

Palimpsest chooses the largest positive net benefit. If none qualifies, it sends no note. The 30-request estimate comes from a median of 34 requests after an edit in observed sessions.

### Why a separate note?

The model receives the note as user text immediately after the request. In 14-request Sonnet 5.5 sessions, the agent never edited when suggestions appeared only in tool results. With a separate note, it edited on 6–8 of the 13 follow-up requests. In Opus 5.5 sessions, it edited on 103 of 149 requests with a note and 6 of 155 without one.

More edits didn't always save money. In 46 Opus 5.5 sessions, the old rule suggested any message over the size threshold, even after the cache expired. Replaying those sessions with `bench/replay.ts` shows which historical edits the cost check would have encouraged:

| Rule | Notes | Extra cache writes | Cache reads saved |
|---|---:|---:|---:|
| Size alone | 151 | $18.78 | $6.63 |
| Size and estimated savings | 59 | $2.79 | $2.88 |

This replay filters recorded edits. It can't predict what the agent would have done with different suggestions.

## Undo when a request fails

Palimpsest keeps an inverse edit until the next successful request. If the request fails, it appends the inverse and quotes the error in the next prompt. HTTP 408, 409, 429 and 5xx responses are exceptions: Pi can retry without undoing the edit. A failure with no HTTP status triggers undo.

## Prompt caching

An edit invalidates the cached prefix from the first changed message onward. Batching edits avoids repeated rewrites. Status messages append to the end and leave the earlier prefix intact.

Anthropic searches back up to 20 blocks from a cache breakpoint. On the request after an edit, Palimpsest marks the last eligible request boundary before the edit so the provider can reuse the earlier prefix. With a subscription token, Pi already uses all four breakpoints, so Palimpsest moves the marker from Claude Code's identity line. It skips the optimization if no eligible block or marker is available.

In 14-request Sonnet 5.5 benchmark sessions, the extra breakpoint reduced cache rewrites after edits by about 40%.

## Compaction

Pi's compaction still runs when the context passes its threshold. Edits keep the context smaller, so compaction runs later or not at all. After a compaction, the file holds the messages that Pi kept, and the summary itself is not editable.

## Files

| File | Role |
|---|---|
| `src/index.ts` | The extension: the prompt section, the file, the status line and the undo |
| `src/lines.ts` | A message as its line shows it, and an edited line back to content Pi can carry |
| `src/edit.ts` | Parsing the file, the diff, and the pairing of tool calls and results |
| `src/note.ts` | Estimate cache costs and select messages for the request note |
| `src/cache.ts` | Place the Anthropic cache breakpoint |
