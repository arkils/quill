const API = 'http://127.0.0.1:8000'

async function request(path, options = {}) {
  const response = await fetch(`${API}${path}`, options)
  if (!response.ok) {
    let detail = `Request failed: ${path}`
    try {
      const body = await response.json()
      if (body?.detail) {
        detail = typeof body.detail === 'string' ? body.detail : detail
      }
    } catch {
      // Keep the generic request error.
    }
    throw new Error(detail)
  }
  return response.json()
}

export function getHealth() {
  return request('/health')
}

export function getConfig() {
  return request('/config')
}

export function saveConfig(config) {
  return request('/config', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(config),
  })
}

export function getTokenStatus() {
  return request('/token')
}

export function saveToken(token) {
  return request('/token', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ token }),
  })
}

export function getReplyLanguage() {
  return request('/reply-language')
}

export function applyLanguageInstruction(text) {
  return request('/reply-language/instruction', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  })
}

export function getReplyGuardrails() {
  return request('/reply-guardrails')
}

export function saveReplyGuardrails(text) {
  return request('/reply-guardrails', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  })
}

export function getEmailTemplate() {
  return request('/email-template')
}

export function saveEmailTemplate(text) {
  return request('/email-template', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  })
}

export function getKnowledge() {
  return request('/knowledge')
}

export function uploadKnowledgeFiles(fileList) {
  const body = new FormData()
  Array.from(fileList).forEach((file) => body.append('files', file))
  return request('/knowledge/files', { method: 'POST', body })
}

export function addKnowledgeUrl(url) {
  return request('/knowledge/urls', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url }),
  })
}

export function addKnowledgeNote(text) {
  return request('/knowledge/notes', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  })
}

export function editKnowledgeNote(id, text) {
  return request(`/knowledge/notes/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  })
}

export function deleteKnowledgeSource(id) {
  return request(`/knowledge/${id}`, { method: 'DELETE' })
}

export function updateKnowledge() {
  return request('/knowledge/update', { method: 'POST' })
}

export function getKnowledgeUpdate() {
  return request('/knowledge/update')
}

export function listConversations() {
  return request('/conversations')
}

export function createConversation() {
  return request('/conversations', { method: 'POST' })
}

export function getConversation(id) {
  return request(`/conversations/${id}`)
}

export function saveConversation(id, payload) {
  return request(`/conversations/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function deleteConversation(id) {
  return request(`/conversations/${id}`, { method: 'DELETE' })
}

export async function streamReply(payload, onEvent) {
  const response = await fetch(`${API}/reply`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!response.ok || !response.body) {
    throw new Error('Request failed: /reply')
  }
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  while (true) {
    const { value, done } = await reader.read()
    if (done) {
      break
    }
    buffer += decoder.decode(value, { stream: true })
    const parts = buffer.split('\n\n')
    buffer = parts.pop() || ''
    for (const part of parts) {
      let event = 'message'
      let data = ''
      for (const line of part.split('\n')) {
        if (line.startsWith('event:')) {
          event = line.slice(6).trim()
        }
        if (line.startsWith('data:')) {
          data += line.slice(5).trim()
        }
      }
      if (data) {
        onEvent(event, JSON.parse(data))
      }
    }
  }
}
