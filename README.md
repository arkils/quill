# Quill

Quill is a local web app that helps a user draft email replies.

The user adds documents, public website URLs, and notes, sets the reply language, reply guardrails, and email structure, then pastes a query. Quill drafts a reply. The user reviews, edits, copies, and sends it.

The app runs on the user's machine. It does not send mail or read a mailbox.

The product is generic. Any user can run it and customize greeting, labels, reply language, reply guardrails, email structure, and model setup.

## Status

Slice 1 is complete. Slice 2 is complete: Stage 3 knowledge stories S3.1–S3.4 and Stage 4 assistant stories S4.1–S4.5 are done. Stage 5 is complete.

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
- Search: SQLite, sqlite-vec, and keyword matching for named lookups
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

1. One side panel: history in the top 40%, collapsible settings in the bottom 60%
2. Conversation, which stays visible while settings change

On smaller screens, the conversation is the default screen. One **Menu** button opens the same side panel as a drawer.

```mermaid
flowchart LR
  Side[Side panel] --> Conversation[Conversation]
```

### Desktop mockup

![Desktop layout with one side panel and conversation](development/mockups/app-layout-desktop.png)

### Smaller-screen mockup

![Smaller-screen layout with conversation and one menu button](development/mockups/app-layout-narrow.png)

The interactive mockup is [development/mockups/app-layout.html](development/mockups/app-layout.html). Open that file in a browser for the live layout. The images above show the same layout on GitHub.

Sample names and messages in the mockup are illustrative.

## Development

Delivery stages and stories are indexed in [development/DEVELOPMENT.md](development/DEVELOPMENT.md). Slice 1 is complete. Slice 2 is complete: Stage 3 knowledge stories S3.1–S3.4 and Stage 4 assistant stories S4.1–S4.5 are done. Stage 5 is complete.

## License

This project is licensed under the [MIT License](LICENSE).
