import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { Alert, Button, Label, Spinner, TextArea, TextField } from '@heroui/react'
import { getEmailTemplate, saveConversation } from '../api'
import {
  buildClarifyingQuestion,
  buildDraft,
  draftToHtml,
  needsClarification,
  streamText,
} from '../mockReply'
import Icon, { ActionLabel } from './Icon'

function titleFromMessages(messages) {
  const first = messages.find((message) => message.role === 'user')
  if (!first?.text) {
    return 'New conversation'
  }
  return first.text.slice(0, 48)
}

function fitDraftArea(node) {
  if (!node) {
    return
  }
  node.style.height = 'auto'
  node.style.height = `${node.scrollHeight}px`
}

function DraftTextArea({ value, onChange, onBlur }) {
  const areaRef = useRef(null)

  useLayoutEffect(() => {
    fitDraftArea(areaRef.current)
  }, [value])

  return (
    <TextArea
      ref={areaRef}
      fullWidth
      rows={1}
      value={value}
      onChange={(event) => {
        const node = event?.target
        if (node) {
          fitDraftArea(node)
        }
        onChange(event)
      }}
      onBlur={onBlur}
    />
  )
}

function cardClass(message) {
  if (message.role === 'user') {
    return 'quill-card quill-card-query rounded-xl border px-4 py-3'
  }
  if (message.kind === 'draft') {
    return 'quill-card quill-card-draft rounded-xl border px-4 py-3'
  }
  return 'quill-card quill-card-question rounded-xl border px-4 py-3'
}

export default function ConversationPanel({
  status,
  showThemeToggle,
  themeToggle,
  config,
  conversation,
  composerReset,
  setupIncomplete,
  onConversationChange,
}) {
  const [query, setQuery] = useState('')
  const [image, setImage] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [busy, setBusy] = useState(false)
  const [copiedId, setCopiedId] = useState(null)
  const conversationRef = useRef(conversation)
  const imageInputRef = useRef(null)

  const messages = conversation?.messages || []
  const isEmpty = status === 'ready' && messages.length === 0

  const greeting = config?.greeting || 'Hello'
  const subtitle =
    config?.subtitle || 'Paste a query. Review the draft. Copy and send it yourself.'

  useEffect(() => {
    conversationRef.current = conversation
  }, [conversation])

  useEffect(() => {
    setQuery('')
    setImage(null)
    setCopiedId(null)
    if (imageInputRef.current) {
      imageInputRef.current.value = ''
    }
  }, [conversation?.id, composerReset])

  useEffect(() => {
    if (!image) {
      setPreviewUrl(null)
      return undefined
    }
    const url = URL.createObjectURL(image)
    setPreviewUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [image])

  function clearImage() {
    setImage(null)
    if (imageInputRef.current) {
      imageInputRef.current.value = ''
    }
  }

  async function persist(nextMessages) {
    const current = conversationRef.current
    const next = {
      ...current,
      title: titleFromMessages(nextMessages),
      messages: nextMessages,
    }
    conversationRef.current = next
    onConversationChange(next)
    await saveConversation(current.id, {
      title: next.title,
      messages: nextMessages,
    })
  }

  async function saveDraftEdits() {
    const current = conversationRef.current
    if (!current) {
      return
    }
    await saveConversation(current.id, {
      title: titleFromMessages(current.messages),
      messages: current.messages,
    })
  }

  async function sendQuery() {
    const current = conversationRef.current
    if (!current || (!query.trim() && !image) || busy) {
      return
    }
    setBusy(true)
    const userMessage = {
      id: crypto.randomUUID(),
      role: 'user',
      text: query.trim(),
      imageName: image?.name || null,
    }
    const withUser = [...(current.messages || []), userMessage]
    await persist(withUser)
    setQuery('')
    clearImage()

    if (needsClarification(withUser)) {
      const question = {
        id: crypto.randomUUID(),
        role: 'assistant',
        kind: 'question',
        text: '',
      }
      onConversationChange({ ...conversationRef.current, messages: [...withUser, question] })
      await streamText(buildClarifyingQuestion(), (text) => {
        onConversationChange({
          ...conversationRef.current,
          messages: [...withUser, { ...question, text }],
        })
      })
      await persist([...withUser, { ...question, text: buildClarifyingQuestion() }])
      setBusy(false)
      return
    }

    const firstQuery = withUser.find((message) => message.role === 'user')
    const followUps = withUser.filter((message) => message.role === 'user').slice(1)
    const template = await getEmailTemplate()
    const draftText = buildDraft({
      greeting,
      template: template.text || '',
      query: firstQuery?.text || '',
      followUp: followUps.map((message) => message.text).join(' '),
      imageName: withUser.find((message) => message.imageName)?.imageName,
    })
    const draft = {
      id: crypto.randomUUID(),
      role: 'assistant',
      kind: 'draft',
      text: '',
    }
    onConversationChange({
      ...conversationRef.current,
      messages: [...withUser, draft],
    })
    await streamText(draftText, (text) => {
      onConversationChange({
        ...conversationRef.current,
        messages: [...withUser, { ...draft, text }],
      })
    })
    await persist([...withUser, { ...draft, text: draftText }])
    setBusy(false)
  }

  const composer = (
    <form
      className={isEmpty ? 'quill-composer is-empty' : 'quill-composer'}
      onSubmit={(event) => {
        event.preventDefault()
        sendQuery()
      }}
    >
      <TextField fullWidth value={query} onChange={setQuery}>
        <Label>{config?.queryLabel || 'Query'}</Label>
        <TextArea rows={3} placeholder="Paste the email or question" />
      </TextField>
      <div className="quill-composer-actions">
        <input
          ref={imageInputRef}
          className="hidden"
          type="file"
          accept="image/*"
          onChange={(event) => setImage(event.target.files?.[0] || null)}
        />
        <Button
          type="button"
          variant="secondary"
          onPress={() => imageInputRef.current?.click()}
        >
          <ActionLabel icon="image">Attach image</ActionLabel>
        </Button>
        {image ? (
          <div className="quill-image-preview">
            {previewUrl ? <img src={previewUrl} alt="" /> : null}
            <p className="text-sm text-muted">{image.name}</p>
            <Button
              type="button"
              size="sm"
              variant="secondary"
              aria-label="Remove image"
              onPress={clearImage}
            >
              <Icon name="close" />
            </Button>
          </div>
        ) : null}
        <Button type="submit">
          <ActionLabel icon="send">{config?.sendLabel || 'Generate reply'}</ActionLabel>
        </Button>
      </div>
    </form>
  )

  return (
    <section className="flex min-h-0 flex-1 flex-col">
      <header className="flex items-start justify-between gap-4 border-b border-border px-5 py-4">
        <div>
          <h1 className="text-2xl font-semibold">{greeting}</h1>
          <p className="text-sm text-muted">{subtitle}</p>
        </div>
        <div className="flex items-center gap-3">
          {setupIncomplete ? (
            <p className="text-sm text-warning">Setup incomplete</p>
          ) : null}
          {showThemeToggle ? themeToggle : null}
        </div>
      </header>
      {isEmpty ? (
        <div className="flex min-h-0 flex-1 items-center justify-center p-5">
          <div className="w-full max-w-2xl">{composer}</div>
        </div>
      ) : (
        <>
          <div className="quill-thread flex min-h-0 flex-1 flex-col gap-4 overflow-auto p-5">
            {status === 'loading' ? (
              <div className="flex items-center gap-3 rounded-xl border border-border px-4 py-6">
                <Spinner />
                <p>Loading the workspace…</p>
              </div>
            ) : null}
            {status === 'error' ? (
              <Alert status="danger">
                <Alert.Indicator />
                <Alert.Content>
                  <Alert.Title>Could not reach the local API</Alert.Title>
                  <Alert.Description>
                    Start Quill with the local start script, then refresh this page.
                  </Alert.Description>
                </Alert.Content>
              </Alert>
            ) : null}
            {messages.map((message) => (
              <article key={message.id} className={cardClass(message)}>
                <p className="text-xs text-muted">
                  {message.role === 'user'
                    ? config?.queryLabel || 'Query'
                    : message.kind === 'draft'
                      ? 'Suggested reply'
                      : 'Assistant'}
                </p>
                {message.kind === 'draft' ? (
                  <DraftTextArea
                    value={message.text}
                    onChange={async (event) => {
                      const value =
                        typeof event === 'string' ? event : event.target.value
                      const current = conversationRef.current
                      const nextMessages = (current.messages || []).map((item) =>
                        item.id === message.id ? { ...item, text: value } : item,
                      )
                      const next = { ...current, messages: nextMessages }
                      conversationRef.current = next
                      onConversationChange(next)
                      await saveConversation(current.id, {
                        title: titleFromMessages(nextMessages),
                        messages: nextMessages,
                      })
                    }}
                    onBlur={saveDraftEdits}
                  />
                ) : (
                  <p className="mt-1 whitespace-pre-wrap">{message.text}</p>
                )}
                {message.imageName ? (
                  <p className="mt-1 text-sm text-muted">Attached: {message.imageName}</p>
                ) : null}
                {message.kind === 'draft' ? (
                  <div className="mt-3 flex items-center gap-3">
                    <Button
                      onPress={async () => {
                        await saveDraftEdits()
                        const html = draftToHtml(message.text)
                        try {
                          await navigator.clipboard.write([
                            new ClipboardItem({
                              'text/html': new Blob([html], { type: 'text/html' }),
                              'text/plain': new Blob([message.text], {
                                type: 'text/plain',
                              }),
                            }),
                          ])
                        } catch {
                          await navigator.clipboard.writeText(message.text)
                        }
                        setCopiedId(message.id)
                        window.setTimeout(() => {
                          setCopiedId((current) =>
                            current === message.id ? null : current,
                          )
                        }, 2000)
                      }}
                    >
                      <ActionLabel icon="copy">
                        {config?.copyLabel || 'Copy email'}
                      </ActionLabel>
                    </Button>
                    {copiedId === message.id ? (
                      <p className="quill-success">Copied</p>
                    ) : null}
                  </div>
                ) : null}
              </article>
            ))}
            {busy ? <p className="text-sm text-muted">Drafting…</p> : null}
          </div>
          {status === 'ready' ? composer : null}
        </>
      )}
    </section>
  )
}
