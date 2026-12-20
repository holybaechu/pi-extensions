<h1 align="center">pi-palimpsest</h1>

<p align="center">Let the Pi agent prune and rewrite its own context. The session keeps every original.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/@holybaechu/pi-palimpsest"><img alt="npm version" src="https://img.shields.io/npm/v/@holybaechu/pi-palimpsest"></a>
  <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/LICENSE"><img alt="License: GPL-3.0-only" src="https://img.shields.io/badge/license-GPL--3.0--only-blue"></a>
  <a href="https://pi.dev"><img alt="Pi 1.7.0 or later" src="https://img.shields.io/badge/pi-1.7.0%2B-6f42c1"></a>
</p>

The agent removes the messages it no longer needs and shortens the ones it keeps. Before each request, Palimpsest writes the messages the agent can edit to a JSON Lines file. The agent edits that file with the tools it already has, such as bash, Python or Pi's `edit`. When the turn ends, Palimpsest turns the edit into Pi `context_edit` entries, so the next request carries the shorter context. Nothing is lost. The session file keeps every original message, and `/tree` to a point before an edit shows the original again.

Palimpsest adds no tool and sets no context limit. After each turn that runs tools, the last tool result ends with a status line giving the agent's context size and the file's path. When a new request arrives and an edit would pay for the cache it rewrites, a note after it names the largest earlier messages and asks the agent to remove what the request does not need. The agent decides what to cut.

## Try it

```bash
pi -e npm:@holybaechu/pi-palimpsest        # this session only
pi install npm:@holybaechu/pi-palimpsest   # every session
```

You need Pi 1.7.0 or later.

## Documentation

- [How it works](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/docs/how-it-works.md)
- [Contributing](https://github.com/holybaechu/pi-extensions/blob/main/CONTRIBUTING.md)

## License

[GPL-3.0-only](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/LICENSE)

## See also

- [Freehand: The Bitter Lesson Comes to Agent Harnesses](https://arxiv.org/abs/2612.02442), Microsoft Research and others, 2026.
- [The Freehand harness](https://github.com/microsoft/FreeHand).

Freehand has the model edit its transcript as a file. Palimpsest brings that to Pi through `context_edit` entries, so the originals stay in the session.
