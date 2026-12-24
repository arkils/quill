# Quill

Quill is a local web app that helps a user draft email replies.

The user adds documents, public website URLs, and notes, sets the reply language and email structure, then pastes a query. Quill drafts a reply. The user reviews, edits, copies, and sends it.

The app runs on the user's machine. It does not send mail or read a mailbox.

The product is generic. Any user can run it and customize greeting, labels, reply language, email structure, and model setup.

## Status

Stage 1 is confirmed and closed. Slice 1 UI stories are still proposed. Stage 2 has not started.

## Local run

Quill needs Node.js and Python 3. Full setup steps are in the [onboarding guide](ONBOARDING.md).

On Mac:

```sh
./start.sh
```

On Windows:

```powershell
.\start.ps1
```

Then open http://127.0.0.1:5173. The API health check is http://127.0.0.1:8000/health.

The start scripts create a local Python environment, install dependencies if needed, and start the React UI and FastAPI together.

## Documentation

These files are the source of truth. GitHub renders the Markdown, the Mermaid diagrams, and the mockup images on the web.

- [Product intent](INTENT.md)
- [Architecture](ARCHITECTURE.md)
- [Onboarding guide](ONBOARDING.md)
- [Screen layout mockup](development/mockups/app-layout.html)
- [Mockup notes](development/mockups/README.md)
- [Development index](development/DEVELOPMENT.md)

## Architecture

The full architecture lives in [ARCHITECTURE.md](ARCHITECTURE.md).

- UI: React and HeroUI
- Local API: FastAPI
- Assistant workflow: LangGraph
- Shape: one assistant that calls skills
- Search: SQLite and sqlite-vec
- Model: OpenAI, with the token stored locally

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

## Screen layout

Desktop, left to right:

1. History
2. Side panel with Knowledge base, My reply language, Email template, Model setup, and Config
3. Conversation, which stays visible while settings change

On smaller screens, the conversation is the default screen. History and the side panel open as drawers.

```mermaid
flowchart LR
  History[History] --> Side[Side panel]
  Side --> Conversation[Conversation]
```

### Desktop mockup

![Desktop layout with history, side panel, and conversation](development/mockups/app-layout-desktop.png)

### Smaller-screen mockup

![Smaller-screen layout with conversation and drawer buttons](development/mockups/app-layout-narrow.png)

The interactive mockup is [development/mockups/app-layout.html](development/mockups/app-layout.html). Open that file in a browser for the live layout. The images above show the same layout on GitHub.

Sample names and messages in the mockup are illustrative.

## Development

Delivery stages and stories are indexed in [development/DEVELOPMENT.md](development/DEVELOPMENT.md). Stage 1 is confirmed and closed. Slice 1 UI stories remain proposed. Stage 2 has not started.

## License

This project is licensed under the [MIT License](LICENSE).
