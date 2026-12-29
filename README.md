# tactician

A turn-based, top-down tactics game set in real battles from many cultures and eras. You play the
battle first; the debrief then shows what the real commander decided and how the battle was won. Orders
take time to reach units, depending on how they are sent (a general in the front line, a messenger,
horns, flags, the telegraph, radio).

**Status: design only.** No code yet. The tutorial battle is Stirling Bridge (1297). Now: playing the paper
prototype of the command delay (`spikes/01_command_delay/`, roadmap Phase 0). Everything is in English for now.

## Documentation

| file | what it's for |
|---|---|
| [`CLAUDE.md`](CLAUDE.md) | decisions so far, and how code is written, tested and organised here |
| [`docs/SPEC.md`](docs/SPEC.md) | the game rules and the battle data format (tutorial only so far) |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | the build order, the draft campaign list, open questions |
| [`docs/adr/`](docs/adr/README.md) | records of decisions that took investigation |
| [`spikes/01_command_delay/`](spikes/01_command_delay/README.md) | the printable paper prototype and its balance simulator (Phase 0) |

## Platform

An offline TypeScript game: an Android app first (Capacitor), then a desktop app (Tauri). During
development it runs in a local browser. Node.js is not installed yet; when it is, it and
`node_modules/` will live on `/media/dahrs/My_passport`, symlinked into the project.
