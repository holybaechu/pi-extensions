# Changelog

## [0.2.0]

- The request note comes only when an edit would pay for itself: what removing the named messages saves over the next 30 requests must outweigh the cache the edit makes the next request write again, at the model's prices. That write starts at the edited message while the cache entry there lives, and at the start of the conversation once it has expired. Before, any earlier message of 1,000 tokens or more brought the note, and in real sessions on Opus 5.5 the edits it prompted wrote $18.78 of cache again to save $6.63 in reads.
- The note says how many tokens the edit saves on each later request, how many the next request writes to the cache again, and after how many requests the edit pays off.

## [0.1.1]

- The peer dependency on Pi is `>=1.2.0`, the oldest Pi the tests pass on, instead of any version. npm warns when you install it into an older Pi.

## [0.1.0]

First release.

- Before each request, the messages the agent can edit go to a JSON Lines file in the temp directory. The agent edits the file with its own tools, and at the end of the turn Palimpsest applies the edit as `context_edit` entries. The session keeps the originals.
- An edit can remove a message, rewrite its text, remove thinking, images and tool calls, and shorten a tool call's arguments.
- Removing a tool call removes its result. A removed result whose call stays reads `[result removed]`.
- After each turn that runs tools, a status line gives the context size and the file's path, and reports what the last edit changed.
- When a new request arrives, a note after it names the largest earlier messages and asks the agent to remove what the request does not need.
- On Anthropic's API, the request after an edit carries a cache breakpoint before the first changed message, so it reads the cache up to there.
- When the request after an edit fails with an error that a retry cannot fix, Palimpsest undoes the edit.
