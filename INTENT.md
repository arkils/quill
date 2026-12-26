# Product intent

This file is the source of truth for the product. Architecture lives in `ARCHITECTURE.md`.

## Purpose

A local web app that helps a user draft email replies.

The usual starting point is pasting a query into a general chat assistant and asking it to draft a reply. This product replaces that chat window with a dedicated assistant that uses the user's documents, writing style, and reply structure.

The user stays in control. The app suggests a reply. The user reviews, edits, copies, and sends it.

This is a personal productivity tool. It supports the user's work. It does not send mail, read a mailbox, or replace the user's judgment.

The product is generic. Any user can run it, add their own knowledge, and customize greeting, labels, reply language, email structure, and model setup.

## Who uses it

Any person who drafts repeated email replies and wants a local assistant that follows their own documents and writing preferences.

One motivating use case is admissions or student-support work, such as:

- Answering emails from students, education consultants, teachers, and counsellors
- Questions about application stages, assessments, payments, offers, and escalations
- Checking uploaded documents, public website knowledge, and curated notes
- Using screenshots when a reply depends on a specific record’s current status

That use case informs the first feature set. It does not limit who can use the product.

The public repository stays generic. Source code, committed examples, and this file do not hardcode a person's name, organization, domain, or personal details.

## Product principles

- The user reviews every suggested reply before anything is sent.
- The app drafts. The user decides.
- Answers use the user's knowledge, current reply language, current email structure, and current reply guardrails.
- The app does not invent record status, payment confirmation, assessment outcomes, or policy.
- If a needed fact is missing from the query, attachments, or knowledge base, the draft says that the information is missing.
- If an indexed source contains the named fact, the draft uses that fact.
- Facts from the pasted query or attachments stay distinct from facts from the knowledge base.
- Setup stays light enough to run on a personal Mac or Windows machine.
- Each user customizes the assistant with their own local files and settings.

## Confirmed decisions

### Platform and deployment

- The product is a web interface.
- It runs on Mac and Windows.
- All app services run locally on the user’s machine.
- The app itself is not cloud-hosted.
- Inference uses LLM API endpoints.
- Setup stays light: no Docker, no SQL Server, and no other heavy installs.
- Prefer local file storage and lightweight embedded stores.
- Run as a native local web app on Mac and Windows.

### Current scope

In scope:

- Knowledge base sources: uploaded documents, public website URLs, and plain-text notes
- Knowledge update before new sources are used for answers
- Reply language preferences stored in a Markdown file
- Reply guardrails stored in a Markdown file
- Email template / reply structure stored in a Markdown file
- Chat-style query workspace
- Optional image attached to a query
- A config page for name, greeting, and labels
- A UI tab to save the OpenAI API token
- An onboarding guide for local setup on Mac and Windows

Out of scope for now:

- Reading a mailbox inside the app
- SMTP / IMAP / Microsoft Graph mailbox connection
- Sending email from the app
- Contacting an organization's IT team for app approval
- Multi-agent orchestration
- Fine-tuning a model
- Cloud databases or hosted vector databases

Mailbox access was considered and dropped for the first version. Users will paste queries into the app.

### UI

Keep the UI simple.

The app has a dark mode toggle. The choice stays on the local machine.

One left side panel, split into two sections on a full-screen view:

- The top 40% is conversation history. If there are more chats, that section keeps its own scroll.
- The bottom 60% is settings. Knowledge base, My reply language, Reply guardrails, Email template, Model setup, and Config are collapsible headings. Opening a heading shows that full settings view. Several headings can stay open at once. The settings section grows vertically and scrolls on its own.
- On a first visit, every settings section starts collapsed. After that, refresh restores the sections that were last left open or closed.
- The desktop side panel starts wide enough for history and settings. The user can drag it wider. The chosen width stays on the local machine.

Settings sections:

1. Knowledge base
   - The user can add knowledge in three ways:
     - Upload documents, including several files of different types at the same time
     - Add the URL of a publicly available website. The user may enter a full URL or a bare domain. A bare domain is treated as `https://`. Knowledge from that website comes from all publicly available pages on that website’s domain. Login pages are skipped.
     - Add plain text, including frequent updates and new notes from the team
   - Supported document types: PDF, Excel (`.xlsx`, `.xls`), Word (`.docx`, `.doc`), and plain text
   - Each plain-text paste is saved as a new dated note
   - A saved plain-text note can be edited
   - Document upload is a visible action in the Knowledge base section
   - Knowledge base actions use one consistent button placement
   - Show the current knowledge sources
   - Every added source stays in the list until the user deletes it
   - The user can delete an older knowledge source
   - An **Update knowledge** button makes the current sources available for answers
   - On update, the app re-reads all publicly available pages on each saved website’s domain, skipping login pages
   - The app keeps a local copy of the knowledge extracted from each website
   - If a website cannot be re-read, the app keeps using the older knowledge for that website
   - If some pages of a website can be read and others cannot, the app keeps the fresh knowledge for the pages it could read and keeps the older knowledge for the failed pages
   - If a website or any of its pages cannot be re-read, the knowledge list shows an error message in front of that URL saying it failed to read
   - If a website blocks automated reading, the knowledge list says that the site blocked automated reading
   - If a new website has no older copy and the scan fails, mark the website scan as failed and show that in the Knowledge base section
   - A failed or blocked website stays unused for answers until a later update succeeds
   - Newly added sources are unused for answers until knowledge is updated
   - If an older source is kept and a newer version is added, the newer source is the source of truth when the two disagree
   - Recency uses date added, date edited, and date last successfully read

2. My reply language
   - Starts with a basic Markdown file
   - The user can type a natural-language instruction such as “from now on keep the language more polite”
   - The app updates the same Markdown file
   - This is continuous preference learning stored as text
   - Later replies follow the current Markdown file

3. Reply guardrails
   - Starts with a basic Markdown file
   - The user can view and save the same guardrail settings in the app
   - Later replies follow the saved Markdown file
   - Built-in defaults include: a pasted or attached image is extra lookup context, and the reply does not mention the screenshot, image, or attachment
   - Built-in defaults also include: knowledge from documents, notes, or websites is internal drafting context, and the reply does not tell the recipient that a fact came from a named source

4. Email template
   - A well-defined Markdown file describing reply structure, such as greeting, body, and closing
   - Creating that Markdown file from sample emails will be done separately
   - In the app, this section is for viewing and replacing the Markdown file

5. Model setup
   - The user can enter and save the OpenAI API token
   - Model names stay as built-in OpenAI defaults
   - The token stays local and out of git

6. Config
   - A page for display name, greeting, field labels, and other visible text
   - These values stay local and out of git

Center workspace:

- Chat-style layout
- Two-way communication in the chat
- The user posts queries and expects draft replies
- The user is not using the assistant as a fact-lookup chatbot
- Conversation history list, like ChatGPT
- **New conversation** is a button. Past conversations are a clickable list, not buttons
- If the current conversation is empty, **New conversation** keeps that empty conversation
- The user can delete a conversation from the history list
- Opening or restarting the app starts a new conversation
- Previous conversations stay in the history list
- Starting a new conversation, opening another conversation, or deleting the open conversation clears the query box and any attached image
- Conversation area for the query, clarifying questions, follow-up messages, and suggested reply
- On an empty conversation, the query box starts in the middle of the workspace, like ChatGPT
- After the first message, the query box moves to the bottom
- Ability to attach an image to the query
- Ability to speak a query with simple speech-to-text in the query box
- Generate / send action sits with the query box
- The suggested reply can be edited in the app before the user copies it
- An edited suggested reply stays edited when the conversation is reopened
- The suggested reply grows with its content. The conversation thread can scroll. The reply box does not keep a separate vertical scrollbar
- Copy places a formatted email on the clipboard
- Setup incomplete appears only after the token check finds that no token is saved. Page load does not flash that message while the check is still running

Images are optional. Most queries will be text only. Document attachments on a query are later work.

### Query handling

Use one simple backend workflow. The workspace is a two-way conversation.

The user posts a query and expects a draft reply. The user does not use the chat to ask the assistant for standalone facts.

For each query:

1. Read the pasted text and any attached image.
2. If an image is present, extract relevant facts with a vision-capable model.
3. If no image is present, skip image understanding entirely.
4. Search the knowledge base for relevant passages. Named lookups, such as an institution, document, or other proper name, must be able to find the matching passage.
5. Apply the reply-language Markdown, reply-guardrails Markdown, and email-template Markdown.
6. If the assistant needs something from the user before it can draft, it asks in the chat.
7. If a needed fact is still missing, the draft says that the information is missing.
8. When it can answer, it drafts a suggested reply for the user to review, edit, and copy as a formatted email.
9. The user can send follow-up messages in the same conversation.
10. A follow-up search uses the latest user instruction. If the user asks the assistant to check a named indexed source, the reply uses a fact that source contains.

Image reading, knowledge search, clarifying questions, and reply writing are capabilities used by one assistant. Architecture details live in `ARCHITECTURE.md`.

### Knowledge and storage

RAG needs a search index. The index is a search copy used when drafting a reply. It is not the knowledge base itself. Search uses both meaning and keyword matching, so a named fact in a table or list can still be found when similar rows look alike.

Knowledge can come from uploaded documents, public websites, and plain-text notes. A website source uses all publicly available pages on that website’s domain. Login pages are skipped.

Keep the user's sources locally because:

- The knowledge list has to show what the user added
- The user can delete a source
- **Update knowledge** refreshes answers from the sources that remain
- A damaged or outdated search copy can be rebuilt without asking the user to add everything again

Use:

- Original uploaded files stored locally
- Saved public website URLs
- A local copy of the knowledge extracted from each website
- Saved plain-text notes, each paste kept as its own dated note that can later be edited
- SQLite for local metadata and conversation history
- sqlite-vec for the vector part of the search copy
- Local records for source metadata, such as name, type, date added, date edited, date last successfully read, and whether the source is included in the current knowledge

Do not introduce an external database server.

The user can delete an older knowledge source.

When the user clicks **Update knowledge**, the app refreshes answers from every current source:

1. Save new documents, website URLs, and plain-text notes locally
2. Re-read all publicly available pages on each saved website’s domain, skipping login pages. If a page read succeeds, replace that page’s local copy with the knowledge extracted from the fresh read.
3. If a website or some of its pages cannot be re-read, keep the older knowledge for the failed pages and show an error message in front of that URL in the knowledge list.
4. If a new website has no older copy and the scan fails, mark the website scan as failed and show that in the Knowledge base section.
5. Read the current documents, website copies, and notes
6. Replace the search copy with a fresh build from those sources

On **Update knowledge**, the app always tries to re-read each website. Older knowledge is kept only for pages that fail to re-read.

A full refresh is the chosen approach. Deleted sources stop being used, and leftover stale material is avoided.

If an older source is kept and a newer version is also present, both can be used. When they disagree, the newer source is the source of truth. Recency uses date added, date edited, and date last successfully read.

### Public repo and config

The repository will be public. Keep the product generic.

A config page lets the user edit local settings:

- Display name
- Greeting
- Field labels and other visible text

Those settings are stored locally, outside git.

Ship starter files for:

- Reply language Markdown
- Reply guardrails Markdown
- Email template Markdown
- Config example

Keep real names, uploaded documents, API keys, generated indexes, and local config out of git. Provide example files that are safe to commit.

### Reply quality rules

- Do not invent record status, payment confirmation, assessment outcomes, or policy.
- If screenshots or knowledge sources do not contain a needed fact, say that the information is missing.
- Distinguish facts from uploaded query material versus facts from the knowledge base.
- Follow the current reply-language Markdown, reply-guardrails Markdown, and email-template Markdown.
- If an indexed source contains the named fact, use that fact in the draft.
- If the user asks the assistant to check an indexed source, search again with that instruction and use a fact the source contains.
- If a website scan failed or was blocked, do not pretend that website was checked.
- If two knowledge sources disagree, prefer the newer source, using date added, date edited, and date last successfully read.
- The user always reviews the reply before sending.

### Models and providers

The product needs model capabilities:

- Draft a reply from query text, retrieved knowledge, reply language, and email structure
- Update the reply-language Markdown from a natural-language instruction
- Read images when a query includes screenshots
- Create embeddings for the local RAG index

Confirmed for the first version:

- The first version speaks to OpenAI.
- The product stays structured around model capabilities, so a later provider can be added without rewriting the reply workflow.
- OpenAI is the preferred default.
- The user saves the OpenAI API token in the Model setup section.
- For the first version, model names stay as built-in OpenAI defaults. The user does not choose model names in the UI.
- Built-in defaults cover reply writing, screenshot reading, reply-language updates, and knowledge-search embeddings.
- The token stays local and out of git.
- If the token is missing, the app remains runnable and reports that setup is incomplete.
- Setup incomplete appears only after the token check finishes and finds no saved token.

## Working agreements

- Follow intent-driven development.
- Discuss and confirm intent before implementation.
- Store confirmed intent in this file.
- Keep product intent in this file and architecture in `ARCHITECTURE.md`.
- Keep interaction and layout contracts in `INTENT.md` and `ARCHITECTURE.md` before a UI story is confirmed.
- Classify each reported issue as a defect, a missing detail, or a design change.
- When a confirmed product change lands, update intent, architecture, and the related story in the same pass.
- Keep the public overview, architecture diagram, and mockup images visible in `README.md`.
- Keep the development index in `development/DEVELOPMENT.md`.
- Keep each story in its own file under `development/stories/`.
- Keep each bug in its own file under `development/bugs/`.
- Optional Cursor agents for practice: `/story-writer`, `/developer`, and `/tester`.
- Prefer a small working product over a platform.
- Do not add features that are out of scope.
- Keep the public repo generic.
- Refer to the user in generic terms. Do not treat one person as the only user.

## Delivery slices

Confirmed: build in two slices.

### Slice 1

UI first. If a function is not available yet, mock it.

- Local web app
- One side panel: history in the top 40%, collapsible settings in the bottom 60%
- Center chat bar for text plus optional image
- Conversation history list
- Two-way conversation area that can show follow-up messages, clarifying questions, and an editable suggested reply
- Knowledge sources: document upload, public website URL, plain-text notes, source list, edit note, delete, URL read errors, and **Update knowledge** as UI actions
- Reply language Markdown that can be viewed and updated from a text instruction
- Reply guardrails Markdown that can be viewed and replaced
- Email template Markdown that can be viewed and replaced
- Model setup section for the OpenAI API token
- Config page for greeting and labels
- Suggested reply area that can show a mock response
- Copy as a formatted email
- Onboarding guide with Mac and Windows local run steps

### Slice 2

Working model, knowledge extraction, and search.

- Real OpenAI calls when a token is present
- If the token is missing, report that setup is incomplete
- Read uploaded documents, all publicly available pages on saved website domains, and plain-text notes
- Local knowledge search
- Text-only queries skip image processing
- Queries with images use image understanding
- Clarifying questions when the exact answer is not known
- Follow-up questions in the same conversation
- Reply drafting that follows knowledge, reply language, reply guardrails, email template, and reply-quality rules
- Editable suggested reply

## Knowledge rethink

The knowledge base is not only uploaded files. The user adds:

- Documents, several at a time and of mixed types
- URLs of publicly available websites
- Plain text, often, because details change and the team shares new updates

Confirmed:

- A website source uses all publicly available pages on that website’s domain
- The user may enter a full URL or a bare domain. A bare domain is treated as `https://`
- Login pages are skipped
- If a website blocks automated reading, the Knowledge base section says that the site blocked automated reading
- If a new website scan fails and there is no older copy, mark the scan as failed in the Knowledge base section
- Recency uses date added, date edited, and date last successfully read
- The chat is two-way: the user posts queries and expects draft replies
- The app keeps a conversation history list like ChatGPT
- **New conversation** is a button. Past conversations are a clickable list
- If the current conversation is empty, **New conversation** keeps that empty conversation
- The user can delete a conversation from the history list
- Opening or restarting the app starts a new conversation
- Previous conversations stay in the history list
- On an empty conversation, the query box starts in the middle of the workspace
- After the first message, the query box moves to the bottom
- The query box can be filled by speaking, then edited before send
- Generate / send sits with the query box
- **Update knowledge** always re-reads each saved public website
- The app keeps a local copy of the knowledge extracted from that fresh read
- If a website cannot be re-read, the app keeps using the older knowledge for that website
- If some pages of a website can be read and others cannot, keep fresh knowledge for the pages that were read and older knowledge for the failed pages
- If a website or any of its pages cannot be re-read, the knowledge list shows an error message in front of that URL saying it failed to read
- Each plain-text paste is saved as a new dated note
- A saved plain-text note can be edited
- Every added source stays until the user deletes it
- If two sources disagree, the newer one wins
- The workspace supports follow-up questions
- If the assistant does not know the exact answer, it asks the user before giving the final reply
- The user can edit the suggested reply in the app before copying it
- An edited suggested reply stays edited when the conversation is reopened
- Starting a new conversation clears the query box and any attached image
- Copy places a formatted email on the clipboard
- Reply guardrails are edited in the app as a Markdown file
- If an indexed source contains the named fact, the draft uses that fact
- Query attachments start with images only
- Config is edited on a config page
- Setup includes an onboarding guide for Mac and Windows

## Open questions

No product questions are open right now.

## Deferred

Technology and architecture live in `ARCHITECTURE.md`. Query attachments beyond images will be revisited there as later skills.

## Status

Product intent is confirmed. Architecture is confirmed in `ARCHITECTURE.md`. Slice 1, Slice 2, and Stage 5 stabilize are implemented.

