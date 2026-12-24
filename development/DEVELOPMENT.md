# Development process

This file is the index for delivery. Product intent lives in `INTENT.md`. Architecture lives in `ARCHITECTURE.md`. The public overview is `README.md`.

Each story has its own file in `development/stories/`. Each bug has its own file in `development/bugs/`.

Implementation starts only after the current stage stories are agreed.

Optional Cursor roles for practice. Type `/` and select:

- `/story-writer` writes and updates stories
- `/developer` implements one confirmed story
- `/tester` checks test cases, definition of done, and records bugs

These roles do not work with each other. The user selects one with `/`.

## Working method

1. Discuss the stage.
2. Write or update story files with goal, todos, tasks, end goal, test cases, definition of done, created date, blocked by, and blocks.
3. Confirm the stories.
4. Implement one story at a time.
5. Verify the story against its test cases and definition of done.
6. Record bugs as files in `development/bugs/`.
7. Fix piled bugs before closing the stage, unless a bug is explicitly deferred.

## Folders

- Stories: `development/stories/`
- Bugs: `development/bugs/`
- Bug index: `development/bugs/INDEX.md`
- Mockups: `development/mockups/`

## Stages

### Stage 1 — Foundation

Get a generic local app running on Mac and Windows, with the agreed stack and an empty shell.

- [S1.1 Local project shell](stories/s1.1.md)
- [S1.2 App layout shell](stories/s1.2.md)
- [S1.3 Onboarding guide](stories/s1.3.md)

### Stage 2 — Slice 1 UI

Build the full UI. Mock any function that is not ready. Slice 1 is about the interface, not real model or knowledge work.

- [S2.1 Config page](stories/s2.1.md)
- [S2.2 Model setup tab](stories/s2.2.md)
- [S2.3 Knowledge base tab](stories/s2.3.md)
- [S2.4 Reply language tab](stories/s2.4.md)
- [S2.5 Email template tab](stories/s2.5.md)
- [S2.6 Conversation workspace](stories/s2.6.md)

### Stage 3 — Slice 2 knowledge

Make knowledge real: local storage, reader skills, website scan, update job, and search index.

- [S3.1 Local storage](stories/s3.1.md)
- [S3.2 Reader skills](stories/s3.2.md)
- [S3.3 Website scan skill](stories/s3.3.md)
- [S3.4 Update knowledge and search index](stories/s3.4.md)

### Stage 4 — Slice 2 assistant

Make replies real: OpenAI, LangGraph, SSE, clarifying chat, formatting, and reply-quality rules.

- [S4.1 OpenAI setup](stories/s4.1.md)
- [S4.2 Reply workflow](stories/s4.2.md)
- [S4.3 Image attachment skill](stories/s4.3.md)
- [S4.4 Reply language updates](stories/s4.4.md)
- [S4.5 Reply quality rules](stories/s4.5.md)

### Stage 5 — Stabilize

Collect remaining bugs, fix them, and confirm the product against intent.

- [S5.1 Bug pass](stories/s5.1.md)
- [S5.2 Bug fixing](stories/s5.2.md)

## Current status

Stage 1 is confirmed and closed. S1.1, S1.2, and S1.3 are done. Slice 1 UI stories remain proposed. Stage 2 has not started.
