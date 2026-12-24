const API = 'http://127.0.0.1:8000'

async function request(path, options = {}) {
  const response = await fetch(`${API}${path}`, options)
  if (!response.ok) {
    throw new Error(`Request failed: ${path}`)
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
