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

In `before_agent_start`, Palimpsest adds a `palimpsest` section to the system prompt. The section's text never changes, so Pi sends it once. In `context`, before each request, it writes the file. It never changes the request's messages. In `turn_end`, it diffs the file against what it wrote and returns the edit as `context_edit` drafts, with a status message after them when another request follows. In `session_shutdown`, it removes the file's directory.

A `context_edit` entry changes only what later requests carry. The entry it targets stays in the session file as it was, and the TUI, exports and `/tree` still show it. Navigating with `/tree` to a point before an edit brings the original back into the context.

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

Only a line's presence and its `content` count. Changes to other fields are ignored.

- To remove a message, delete its line. Content that is an empty string or an empty list also removes the message.
- To rewrite a message, change its `content`. A string stays a string for a user or custom message, and becomes one text block for an assistant message or a tool result.
- A block that is unchanged keeps the original block, with its signature or its image data.
- Text can change freely. A text block with empty text is dropped.
- A tool call can change only its `arguments`, which must be a JSON object. Shortening the arguments of a large `write` call is the main use.
- Thinking blocks, images and tool calls can be removed but not rewritten. A message with such a change stays as it was, and the status line says why.
- A message can hold only the blocks its role allows. User, custom and tool result messages take text and images. Assistant messages take text, thinking and tool calls.
- A line with no `id`, or with an `id` the file did not hold, is ignored. Palimpsest cannot add messages, and it cannot bring back a removed one, because the file holds only what the next request would carry.
- A line that is not a JSON object, or an `id` on two lines, applies nothing. The next request's file replaces the broken one.

Palimpsest compares content by its JSON with keys sorted, not by its text, so a tool that writes JSON with other spacing or escapes, such as Python's `json.dumps`, changes nothing by rewriting a line.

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

`before_agent_start` returns it as a custom message, so the model reads it as user text right after the request. The status line sits in a tool result, which the model reads as data, and on its own it seldom leads to an edit:

- In benchmark sessions of 14 requests on Sonnet 5.5, the agent never edited when the status line named these messages, and edited at 6 to 8 of the 13 later requests when this note did.
- In real sessions on Opus 5.5, it edited at 103 of the 149 requests with a note and at 6 of the 155 without one.

An edit is not free. The request after it writes the cache again from the first changed message on, and from the start of the conversation when the cache entry before that message has expired. Before 0.2.0, the note named any earlier message of 1,000 tokens or more. In 46 real sessions on Opus 5.5, the 105 requests that edited after it wrote $18.78 of cache again and saved $6.63 in reads. Most of the loss came from edits where the cache entry had expired, often because the user had been away longer than the cache lives. The request that made such an edit had already written the whole context once, and the edit made the next one write it again. The rule below keeps 59 of those 151 notes, and the edits after them wrote $2.79 against $2.88 saved. `bench/replay.ts` gives these numbers for any sessions.

So Palimpsest weighs each place an edit could start, which is each earlier message of 1,000 tokens or more:

- The saving is the three largest such messages from there on, in tokens, sized as an edit's report sizes them. The note names them, largest first.
- The rewrite is every token from there to the end, less the saving. When the cache entry there has expired, it is every token in the file, less the saving. The request that ended just before the message wrote that entry, and the request just after it read it and kept it alive. Palimpsest counts the entry as expired 5 minutes after that later request, or an hour after it when `PI_CACHE_RETENTION` is `long`.
- The edit pays when reading the saving from the cache on each of 30 later requests costs more than writing the rewrite instead of reading it once. Real edits had a median of 34 requests after them. The prices are the model's, and a model with no prices gets Anthropic's ratios. A model with no cache prices caches nothing, so an edit there always pays.

The note goes with the start that pays the most, and there is none when no start pays. The first request of a session gets none either.

## Undo when a request fails

A `context_edit` entry is permanent, so an edit that a provider rejects would fail every later request. Palimpsest keeps the drafts that undo the last applied edit until a request after the edit succeeds. When a request fails before then, Palimpsest appends the drafts at once, and the next prompt carries a note that quotes the error. It does not undo the edit when the failure's HTTP status is 408, 409, 429 or 500 and up, since a retry can get past those. It reads the status in `after_provider_response`. With no status, as when a stream breaks, it undoes the edit.

## Prompt caching

With no edit, the requests are exactly what Pi builds, so the provider's prompt cache works as before. The status messages go at the end of the context, after the cached prefix. An edit changes the context from the first changed message on, and the provider reprocesses everything after that point once. Fewer, larger edits therefore cost less than many small ones, and the prompt section tells the agent so.

On Anthropic's API, Pi marks the system prompt, the tools and the last message as cache breakpoints. A request reads an earlier entry only from a breakpoint at most 20 blocks after it, and an edit usually lies further back than that, so the request after an edit would write everything after the system prompt again. In that request only, Palimpsest adds a breakpoint on the last block before the first changed message where an earlier request ended. The request reads the cache up to there and writes only what follows. The API allows 4 breakpoints. With a subscription token Pi already uses 4, marking Claude Code's one-line identity before the system prompt, so Palimpsest moves that marker. It adds none when it cannot find the block or no breakpoint is free. In benchmark sessions of 14 requests on Sonnet 5.5, this cut the rewrite an edit caused by about 40%, and no edit rewrote more than 15,000 tokens it could have read.

## Compaction

Pi's compaction still runs when the context passes its threshold. Edits keep the context smaller, so compaction runs later or not at all. After a compaction, the file holds the messages that Pi kept, and the summary itself is not editable.

## Files

| File | Role |
|---|---|
| `src/index.ts` | The extension: the prompt section, the file, the status line and the undo |
| `src/lines.ts` | A message as its line shows it, and an edited line back to content Pi can carry |
| `src/edit.ts` | Parsing the file, the diff, and the pairing of tool calls and results |
| `src/note.ts` | Whether an edit at a new request pays for its cache rewrite, and the note that says so |
