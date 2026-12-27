# tactician

A turn-based, top-down tactics game set in real battles from many cultures and eras. You play the
battle first; the debrief then shows what the real commander decided and how the battle was won. Orders
take time to reach units, depending on how they are sent (a general in the front line, a messenger,
horns, flags, the telegraph, radio).

**Status: design only.** No code yet. The tutorial battle is Stirling Bridge (1297).

## Documentation

| file | what it's for |
|---|---|
| [`CLAUDE.md`](CLAUDE.md) | decisions so far, and how code is written, tested and organised here |
| `docs/SPEC.md` | the game rules and the battle data format (not written yet) |
| `docs/ROADMAP.md` | the campaign list, build order, open questions (not written yet) |
| `docs/adr/` | records of decisions that took investigation (none yet) |

## Platform

An offline TypeScript game: an Android app first (Capacitor), then a desktop app (Tauri). During
development it runs in a local browser. Node.js is not installed yet; when it is, it and
`node_modules/` will live on `/media/dahrs/My_passport`, symlinked into the project.
