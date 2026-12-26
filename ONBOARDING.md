# Onboarding

This guide is for a new user who wants to run Quill on a Mac or Windows machine.

Quill is a local web app. It needs Node.js and Python 3. It does not need Docker or a database server.

## Requirements

Install both of these before the first start:

- Node.js, which includes `npm`
- Python 3
- Google Chrome or Microsoft Edge, used when a public website needs a normal browser to show its pages, and for speech-to-text in the query box

On Mac, the start script looks for `python3` and `npm`.

On Windows, the start script looks for `py -3` or `python`, and for `npm`.

## Mac

1. Open Terminal.
2. Go to the Quill folder.
3. Start the app:

```sh
./start.sh
```

`start.sh` creates a local Python environment in `backend/.venv` if needed, installs Python packages, installs frontend packages if `frontend/node_modules` is missing, then starts FastAPI and the React UI together.

## Windows

1. Open PowerShell.
2. Go to the Quill folder.
3. Start the app:

```powershell
.\start.ps1
```

`start.ps1` creates a local Python environment in `backend\.venv` if needed, installs Python packages, installs frontend packages if `frontend\node_modules` is missing, then starts FastAPI and the React UI together.

## Open the app

After the start script is running:

- UI: http://127.0.0.1:5173
- API health check: http://127.0.0.1:8000/health

Leave the start script running while you use Quill. Stop it with Ctrl+C.

## Local data

Quill keeps user data on the local machine, outside git:

- Mac: `~/Library/Application Support/Quill`
- Windows: `%APPDATA%\Quill`

That folder is for uploads, website copies, notes, reply-language Markdown, reply-guardrails Markdown, email-template Markdown, config, the OpenAI API token, SQLite, and the search index.

Do not commit that folder, tokens, uploads, or generated indexes to the repository.
