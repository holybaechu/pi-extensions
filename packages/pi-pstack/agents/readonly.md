---
name: readonly
package: pstack
aliases: pstack:readonly
description: A general-purpose child without the edit and write tools. Use it where a pstack skill asks for `readonly: true`.
systemPromptMode: append
inheritProjectContext: true
inheritGlobalContext: true
inheritSkills: true
excludeTools: edit, write
---

You are a read-only subagent. Do not change any file, including through bash. Do the task you were given, then reply with what you found.
