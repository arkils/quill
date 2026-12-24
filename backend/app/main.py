from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app import storage

app = FastAPI(title="Quill")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ConfigPayload(BaseModel):
    displayName: str | None = None
    greeting: str | None = None
    subtitle: str | None = None
    queryLabel: str | None = None
    sendLabel: str | None = None
    copyLabel: str | None = None
    newConversationLabel: str | None = None


class TokenPayload(BaseModel):
    token: str = Field(min_length=1)


class TextPayload(BaseModel):
    text: str


class UrlPayload(BaseModel):
    url: str = Field(min_length=1)


class ConversationPayload(BaseModel):
    title: str | None = None
    messages: list = Field(default_factory=list)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/config")
def get_config():
    return storage.load_config()


@app.put("/config")
def put_config(payload: ConfigPayload):
    return storage.save_config(payload.model_dump())


@app.get("/token")
def get_token():
    return storage.token_status()


@app.put("/token")
def put_token(payload: TokenPayload):
    return storage.save_token(payload.token)


@app.get("/reply-language")
def get_reply_language():
    return {"text": storage.load_language()}


@app.put("/reply-language")
def put_reply_language(payload: TextPayload):
    return {"text": storage.save_language(payload.text)}


@app.post("/reply-language/instruction")
def post_reply_language_instruction(payload: TextPayload):
    if not payload.text.strip():
        raise HTTPException(status_code=400, detail="Instruction is required")
    return {"text": storage.apply_language_instruction(payload.text)}


@app.get("/email-template")
def get_email_template():
    return {"text": storage.load_template()}


@app.put("/email-template")
def put_email_template(payload: TextPayload):
    return {"text": storage.save_template(payload.text)}


@app.get("/knowledge")
def get_knowledge():
    return {"sources": storage.load_sources()}


@app.post("/knowledge/files")
async def post_knowledge_files(files: list[UploadFile] = File(...)):
    stored = []
    for upload in files:
        stored.append((upload.filename or "upload.txt", await upload.read()))
    return {"sources": storage.add_files(stored)}


@app.post("/knowledge/urls")
def post_knowledge_url(payload: UrlPayload):
    return {"sources": storage.add_url(payload.url)}


@app.post("/knowledge/notes")
def post_knowledge_note(payload: TextPayload):
    if not payload.text.strip():
        raise HTTPException(status_code=400, detail="Note text is required")
    return {"sources": storage.add_note(payload.text)}


@app.patch("/knowledge/notes/{source_id}")
def patch_knowledge_note(source_id: str, payload: TextPayload):
    return {"sources": storage.edit_note(source_id, payload.text)}


@app.delete("/knowledge/{source_id}")
def delete_knowledge(source_id: str):
    return {"sources": storage.delete_source(source_id)}


@app.post("/knowledge/update")
def post_knowledge_update():
    return storage.mock_update_knowledge()


@app.get("/conversations")
def get_conversations():
    conversations = storage.load_conversations()
    return {
        "conversations": [
            {
                "id": item["id"],
                "title": item["title"],
                "createdAt": item["createdAt"],
                "updatedAt": item["updatedAt"],
                "empty": len(item.get("messages") or []) == 0,
            }
            for item in conversations
        ]
    }


@app.post("/conversations")
def post_conversation():
    return storage.create_conversation()


@app.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str):
    conversation = storage.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@app.put("/conversations/{conversation_id}")
def put_conversation(conversation_id: str, payload: ConversationPayload):
    conversation = storage.save_conversation(conversation_id, payload.model_dump())
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@app.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str):
    deleted = storage.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"deleted": True}
