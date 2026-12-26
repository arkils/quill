# Architecture

This file is the source of truth for technology and architecture. Product behavior lives in `INTENT.md`. The public overview, diagrams, and mockup images are also shown in `README.md` so they appear on GitHub.

## Confirmed decisions

### Application shape

- This is an agentic application.
- Use a strong current architecture and framework, even if parts of it are more than a tiny app strictly needs.
- Keep the system modular.
- Run one assistant. Do not run multiple agents.
- The assistant calls skills.

### Skills

- Each knowledge reader is a skill.
- Initial skill kinds include PDF, Word, Excel, image, and URL.
- More skills can be added later without rewriting the whole app.
- Query attachments beyond images can become later skills.

### UI

- The UI is React.
- Component library: HeroUI, formerly NextUI.
- Package: `@heroui/react`
- Examples: https://www.heroui.com/docs/components/button
- Buttons, fields, accordion, and dialogs come from HeroUI so the screens stay consistent.

### Screen layout

Desktop, left to right:

1. Side panel: one column, split into two sections.
   - Top 40%: **New conversation** and a clickable list of past chats. If the current conversation is empty, **New conversation** keeps that empty conversation. Each past chat can be deleted. Opening the app starts a new conversation. Older chats stay in the list. If there are more chats, this section keeps its own scroll.
   - Bottom 60%: collapsible headings for Knowledge base, My reply language, Reply guardrails, Email template, Model setup, and Config. Opening a heading shows that full settings view. Several headings can stay open at once. This section grows vertically and scrolls on its own.
2. Conversation: the wide area. It shows the greeting, the query, any clarifying question, the editable suggested reply, **Copy email**, an image attachment, and the message box. On an empty conversation, the query box starts in the middle of the workspace. After the first message, it moves to the bottom. **Generate reply** sits with the query box.

The conversation stays visible while the user changes knowledge, language, guardrails, template, token, or config.

On smaller screens, the conversation is the default screen. One **Menu** button opens the same side panel as a drawer.

A dark mode toggle is visible in the layout. HeroUI applies the light or dark theme. The choice is stored locally in the browser.

### Design contract

These layout rules are part of architecture. A UI story is not done until the live screen matches them.

- **New conversation** is the only primary button in the history column. Past conversations are clickable list rows, with **Delete** on the row.
- Knowledge base actions use one consistent full-width placement: **Update knowledge**, **Upload documents**, **Add URL**, and **Save note**.
- **Upload documents** is a visible HeroUI button. The native file picker stays hidden behind it.
- A knowledge row stacks the error, URL, and status on the left. **Delete** stays on the right and does not overlap a long URL.
- Knowledge base may show the source count on its heading. The other settings headings show only the section name and icon.
- History and settings scroll on their own. Scrollbars stay hidden.
- The desktop side panel starts at 384px. The user can drag it wider, up to half the window and 640px. It cannot shrink below 384px. The chosen width is stored in the browser.
- On a first visit, every settings section starts collapsed. Later visits restore the last expanded sections from the browser.
- The suggested reply grows with its content. The conversation thread scrolls. The reply box does not keep its own vertical scrollbar.
- Review the live shell against the mockup and a real task before a layout story is closed.

```mermaid
flowchart LR
  Side[Side panel] --> Conversation[Conversation]
```

Stored mockup: `development/mockups/app-layout.html`

Desktop mockup:

![Desktop layout with one side panel and conversation](development/mockups/app-layout-desktop.png)

Smaller-screen mockup:

![Smaller-screen layout with conversation and one menu button](development/mockups/app-layout-narrow.png)

### Stack

- UI: React and HeroUI (`@heroui/react`)
- Local API: FastAPI
- Backend language: Python
- Assistant workflow: LangGraph
- Shape: one assistant that calls skills
- Extra LangGraph structure is acceptable

### Local run

- React and FastAPI run as two local processes.
- Start both together with scripts: `sh` for Mac and `ps1` for Windows.
- Local setup needs Node and Python.
- Provide an onboarding guide for Mac and Windows.

### UI and service communication

- REST for files, settings, knowledge sources, and other request/response actions.
- Streaming for the assistant conversation.

### Local storage

- Keep user data in one local data folder, outside git.
- Mac: `~/Library/Application Support/Quill`
- Windows: `%APPDATA%\Quill`
- That folder holds uploads, website copies, notes, reply-language Markdown, reply-guardrails Markdown, email-template Markdown, config, token, SQLite, and the search index.
- The OpenAI token is stored in that local data folder and never committed to git.

### Skill loading

- Start with a skill registry: each skill is a Python module with a common shape, registered for the assistant to call.
- Grow toward folder-based skill packages later if the skill set expands.

### LangGraph workflows

- Use two graphs that share skills:
  - Update graph: re-read websites, run reader skills, rebuild the search index.
  - Reply graph: read the query, call the image skill when needed, search knowledge, ask a clarifying question if needed, and draft the reply.

### Knowledge update

- **Update knowledge** starts a local job.
- The UI shows progress and per-URL errors.

### Search and metadata

- SQLite holds source metadata, conversation history, and related local records.
- sqlite-vec holds the vector part of the search copy: embeddings and searchable passages.
- Search is hybrid. Keyword matching runs for named lookups, then vector hits fill the remaining slots up to the reply limit.
- A named lookup, such as an institution, document title, or other proper name, must be able to retrieve the matching passage even when similar table rows rank close in vector search.
- Follow-up search uses the latest user instruction, including a request to check a named indexed source.
- Passages should keep a named fact with the entity it belongs to, so a table row stays retrievable.
- **Update knowledge** rebuilds the search copy.
- If the knowledge base later becomes very large, LanceDB is the upgrade path.

### Website reading

- The user may enter a full URL or a bare domain. A bare domain is stored and scanned as `https://`.
- Read all publicly available pages on the saved website’s domain.
- Skip login pages.
- Try a normal HTTP read first. If that read fails, retry with the local Chrome or Edge browser when one is available.
- Detect challenge pages, including a “Just a moment...” interstitial, and do not store that page as website knowledge.
- If a site blocks automated reading, show **This site blocked automated reading.** in the Knowledge base section.
- If a re-read fails and older knowledge exists, keep the older knowledge and show an error in the Knowledge base section.
- If a new website scan fails and there is no older copy, mark the scan as failed in the Knowledge base section and leave that source unused.

### UI state

- Token status has three states: loading, saved, and missing. **Setup incomplete** appears only after the check finds no saved token.
- Composer state belongs to the current conversation. New conversation, opening another conversation, and deleting the open conversation clear the query box and any attached image.
- An edited suggested reply is saved with the conversation and is still there when the conversation is reopened.
- Panel width and expanded settings sections are stored in the browser.

### Recency

- When sources disagree, prefer the newer source.
- Recency uses date added, date edited, and date last successfully read.

### Slices

- Slice 1 is UI first. If a function is not available yet, mock it.
- Slice 2 adds real website and document reading, search, and OpenAI.
- If the OpenAI token is missing in Slice 2, report that setup is incomplete.

### Conversations

- The chat is two-way.
- The user posts queries and expects draft replies.
- The user is not using the assistant as a fact-lookup chatbot.
- Keep a conversation history list like ChatGPT.
- **New conversation** is a button. Past conversations are a clickable list.
- If the current conversation is empty, **New conversation** keeps that empty conversation.
- The user can delete a conversation from the history list.
- Opening or restarting the app starts a new conversation.
- Previous conversations remain in the history list.
- On an empty conversation, the query box starts in the middle of the workspace.
- After the first message, the query box moves to the bottom.
- **Generate reply** sits with the query box.
- Starting a new conversation, opening another conversation, or deleting the open conversation clears the query box and any attached image.
- An edited suggested reply stays edited when the conversation is reopened.
- The suggested reply grows with its content.

### Config

- Config is edited on a config page in the UI.
- Config stays in the local data folder, outside git.

### OpenAI defaults

- Reply writing, clarifying questions, follow-ups, and reply-language updates: `gpt-6.2-sol`
- Image reading: `gpt-6.2-sol`
- Knowledge-search embeddings: `text-embedding-3-small`
- The UI still asks only for the API token. Model names stay built-in defaults.

### Streaming and reply formatting

- Stream assistant output to the React UI with Server-Sent Events.
- Generated replies follow the email-template Markdown, reply-language Markdown, and reply-guardrails Markdown.
- The UI renders the reply with formatting while it streams and after it finishes.
- The user can edit the formatted reply before copying it.
- Copy places a formatted email on the clipboard.

## Diagram

GitHub renders this diagram in the Markdown view of this file and in `README.md`.

```mermaid
flowchart LR
  User[User] --> React[React UI]
  React -->|REST| API[FastAPI]
  React -->|SSE replies| API
  API --> UpdateGraph[LangGraph update workflow]
  API --> ReplyGraph[LangGraph reply workflow]
  UpdateGraph --> Skills[Skill registry]
  ReplyGraph --> Skills
  Skills --> PDF[PDF skill]
  Skills --> Word[Word skill]
  Skills --> Excel[Excel skill]
  Skills --> Text[Text and notes skill]
  Skills --> URL[URL skill]
  Skills --> Image[Image skill]
  UpdateGraph --> Store[Local data folder]
  ReplyGraph --> Store
  Store --> SQLite[SQLite metadata and history]
  Store --> Vec[sqlite-vec search copy]
  ReplyGraph --> OpenAI[OpenAI]
  UpdateGraph --> OpenAI
```

## Open questions

No architecture or layout questions are open right now.

## Status

Architecture, the architecture diagram, the UI library, the screen layout, and the design contract are saved. Slice 1, Slice 2, and Stage 5 stabilize are implemented.

