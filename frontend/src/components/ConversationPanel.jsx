import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { Alert, Button, Label, Spinner, TextArea, TextField } from '@heroui/react'
import { saveConversation, streamReply } from '../api'
import { draftToHtml } from '../mockReply'
import Icon, { ActionLabel } from './Icon'

function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => {
      const result = String(reader.result || '')
      const comma = result.indexOf(',')
      resolve({
        base64: comma >= 0 ? result.slice(comma + 1) : result,
        type: file.type || 'image/png',
      })
    }
    reader.onerror = () => reject(reader.error)
    reader.readAsDataURL(file)
  })
}

function getSpeechRecognition() {
  return window.SpeechRecognition || window.webkitSpeechRecognition || null
}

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

function queryTextArea(node) {
  if (!node) {
    return null
  }
  if (node.tagName === 'TEXTAREA') {
    return node
  }
  return node.querySelector?.('textarea') || node
}

function scrollQueryToLatest(node) {
  const area = queryTextArea(node)
  if (!area) {
    return
  }
  area.style.height = 'auto'
  const nextHeight = Math.min(Math.max(area.scrollHeight, 76), 180)
  area.style.height = `${nextHeight}px`
  area.scrollTop = area.scrollHeight
}

function resetQueryArea(node) {
  const area = queryTextArea(node)
  if (!area) {
    return
  }
  area.style.height = ''
  area.scrollTop = 0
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
  const [listening, setListening] = useState(false)
  const [speechMessage, setSpeechMessage] = useState('')
  const [copiedId, setCopiedId] = useState(null)
  const conversationRef = useRef(conversation)
  const imageInputRef = useRef(null)
  const queryAreaRef = useRef(null)
  const restoreQueryFocus = useRef(false)
  const speechRef = useRef(null)
  const speechBaseRef = useRef('')
  const listeningRef = useRef(false)
  const threadRef = useRef(null)
  const pinnedToBottom = useRef(true)
  const [showJump, setShowJump] = useState(false)

  const messages = conversation?.messages || []
  const isEmpty = status === 'ready' && messages.length === 0

  const greeting = config?.greeting || 'Hello'
  const subtitle =
    config?.subtitle || 'Paste a query. Review the draft. Copy and send it yourself.'

  useEffect(() => {
    conversationRef.current = conversation
  }, [conversation])

  useEffect(() => {
    stopListening()
    setQuery('')
    setImage(null)
    setSpeechMessage('')
    setCopiedId(null)
    setShowJump(false)
    pinnedToBottom.current = true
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

  useEffect(() => {
    if (status !== 'ready' || busy || !restoreQueryFocus.current) {
      return
    }
    queryAreaRef.current?.focus()
    restoreQueryFocus.current = false
  }, [status, busy, isEmpty, messages.length])

  useEffect(() => {
    return () => stopListening()
  }, [])

  useLayoutEffect(() => {
    if (!listening) {
      if (!query) {
        resetQueryArea(queryAreaRef.current)
      }
      return
    }
    scrollQueryToLatest(queryAreaRef.current)
  }, [query, listening])

  function isNearBottom(node) {
    return node.scrollHeight - node.scrollTop - node.clientHeight < 80
  }

  function scrollThreadToBottom() {
    const node = threadRef.current
    if (!node) {
      return
    }
    pinnedToBottom.current = true
    node.scrollTop = node.scrollHeight
    setShowJump(false)
  }

  function handleThreadScroll() {
    const node = threadRef.current
    if (!node) {
      return
    }
    const nearBottom = isNearBottom(node)
    pinnedToBottom.current = nearBottom
    setShowJump(!nearBottom)
  }

  useLayoutEffect(() => {
    const node = threadRef.current
    if (!node || isEmpty) {
      return
    }
    if (pinnedToBottom.current) {
      node.scrollTop = node.scrollHeight
      setShowJump(false)
      return
    }
    setShowJump(node.scrollHeight - node.scrollTop - node.clientHeight > 80)
  }, [messages, busy, isEmpty, conversation?.id])

  function clearImage() {
    setImage(null)
    if (imageInputRef.current) {
      imageInputRef.current.value = ''
    }
  }

  function handlePaste(event) {
    const items = event.clipboardData?.items
    if (!items) {
      return
    }
    for (const item of items) {
      if (item.type.startsWith('image/')) {
        const file = item.getAsFile()
        if (file) {
          event.preventDefault()
          const named = new File([file], file.name || 'pasted-image.png', {
            type: file.type || 'image/png',
          })
          setImage(named)
        }
        return
      }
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

  function stopListening() {
    listeningRef.current = false
    setListening(false)
    const recognition = speechRef.current
    speechRef.current = null
    if (!recognition) {
      return
    }
    recognition.onresult = null
    recognition.onerror = null
    recognition.onend = null
    try {
      recognition.stop()
    } catch {
      // The browser may already have stopped recognition.
    }
  }

  function startListening() {
    const SpeechRecognition = getSpeechRecognition()
    if (!SpeechRecognition) {
      setSpeechMessage('Speech-to-text needs Chrome or Edge.')
      return
    }
    stopListening()
    const recognition = new SpeechRecognition()
    recognition.continuous = true
    recognition.interimResults = true
    recognition.lang = navigator.language || 'en-US'
    speechBaseRef.current = query.trim()
    speechRef.current = recognition
    listeningRef.current = true
    setListening(true)
    setSpeechMessage('Listening…')

    recognition.onresult = (event) => {
      let spoken = ''
      for (let index = 0; index < event.results.length; index += 1) {
        spoken += event.results[index][0].transcript
      }
      const prefix = speechBaseRef.current
      setQuery(prefix ? `${prefix} ${spoken.trim()}` : spoken.trim())
      requestAnimationFrame(() => scrollQueryToLatest(queryAreaRef.current))
    }
    recognition.onerror = (event) => {
      if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
        setSpeechMessage('Microphone permission is needed for speech-to-text.')
      } else if (event.error !== 'aborted' && event.error !== 'no-speech') {
        setSpeechMessage('Could not hear speech. Try again.')
      }
      stopListening()
    }
    recognition.onend = () => {
      if (listeningRef.current && speechRef.current === recognition) {
        try {
          recognition.start()
          return
        } catch {
          // Fall through and stop if the browser will not restart.
        }
      }
      if (speechRef.current === recognition) {
        stopListening()
      }
    }

    try {
      recognition.start()
    } catch {
      stopListening()
      setSpeechMessage('Could not start speech-to-text.')
    }
  }

  function toggleListening() {
    if (listeningRef.current) {
      stopListening()
      setSpeechMessage('')
      queryAreaRef.current?.focus()
      return
    }
    startListening()
  }

  async function sendQuery() {
    const current = conversationRef.current
    if (!current || (!query.trim() && !image) || busy) {
      return
    }
    stopListening()
    setSpeechMessage('')
    setBusy(true)
    pinnedToBottom.current = true
    const userMessage = {
      id: crypto.randomUUID(),
      role: 'user',
      text: query.trim(),
      imageName: image?.name || null,
    }
    const withUser = [...(current.messages || []), userMessage]
    const attached = image
    await persist(withUser)
    setQuery('')
    clearImage()

    const assistant = {
      id: crypto.randomUUID(),
      role: 'assistant',
      kind: 'draft',
      text: '',
    }
    let kind = 'draft'
    let text = ''
    onConversationChange({
      ...conversationRef.current,
      messages: [...withUser, assistant],
    })
    try {
      const imagePayload = attached ? await fileToBase64(attached) : null
      await streamReply(
        {
          conversationId: current.id,
          query: userMessage.text,
          imageName: userMessage.imageName,
          imageBase64: imagePayload?.base64 || null,
          imageType: imagePayload?.type || null,
        },
        (event, data) => {
          if (event === 'meta') {
            kind = data.kind === 'question' ? 'question' : 'draft'
            assistant.kind = kind
          }
          if (event === 'token') {
            text += data.text || ''
          }
          if (event === 'done') {
            kind = data.kind === 'question' ? 'question' : 'draft'
            text = data.text || text
          }
          if (event === 'error') {
            kind = 'question'
            text = data.message || 'Reply failed'
          }
          onConversationChange({
            ...conversationRef.current,
            messages: [...withUser, { ...assistant, kind, text }],
          })
        },
      )
    } catch {
      kind = 'question'
      text = 'Could not draft a reply. Check that the local API is running.'
    }
    await persist([...withUser, { ...assistant, kind, text }])
    setBusy(false)
    restoreQueryFocus.current = true
  }

  function handleQueryKeyDown(event) {
    if (event.key !== 'Enter' || event.shiftKey || event.nativeEvent.isComposing) {
      return
    }
    event.preventDefault()
    sendQuery()
  }

  const composer = (
    <form
      className={isEmpty ? 'quill-composer is-empty' : 'quill-composer'}
      onPaste={handlePaste}
      onSubmit={(event) => {
        event.preventDefault()
        sendQuery()
      }}
    >
      <TextField fullWidth value={query} onChange={setQuery}>
        <Label>{config?.queryLabel || 'Query'}</Label>
        <TextArea
          ref={queryAreaRef}
          rows={3}
          placeholder="Paste the email or question"
          onKeyDown={handleQueryKeyDown}
        />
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
        <Button
          type="button"
          variant={listening ? 'primary' : 'secondary'}
          aria-pressed={listening}
          onPress={toggleListening}
        >
          <ActionLabel icon="mic">{listening ? 'Stop' : 'Speak'}</ActionLabel>
        </Button>
        {speechMessage ? <p className="text-sm text-muted">{speechMessage}</p> : null}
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
    <section className="flex min-h-0 flex-1 flex-col" onPaste={handlePaste}>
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
          <div className="quill-thread-wrap">
          <div
            ref={threadRef}
            className="quill-thread flex min-h-0 flex-1 flex-col gap-4 overflow-auto p-5"
            onScroll={handleThreadScroll}
          >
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
          {showJump ? (
            <button
              type="button"
              className="quill-jump-bottom"
              aria-label="Jump to latest"
              onClick={scrollThreadToBottom}
            >
              <Icon name="down" />
            </button>
          ) : null}
          </div>
          {status === 'ready' ? composer : null}
        </>
      )}
    </section>
  )
}
