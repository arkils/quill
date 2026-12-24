function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

export async function streamText(text, onChunk) {
  const parts = text.split(/(\s+)/)
  let current = ''
  for (const part of parts) {
    current += part
    onChunk(current)
    await delay(18)
  }
  return text
}

export function needsClarification(messages) {
  const userMessages = messages.filter((message) => message.role === 'user')
  if (userMessages.length !== 1) {
    return false
  }
  const text = userMessages[0].text || ''
  const words = text.trim().split(/\s+/).filter(Boolean)
  return words.length < 12 || !/\d/.test(text)
}

export function buildClarifyingQuestion() {
  return 'I need one more detail before I can draft the reply. Can you share the reference or the missing fact this question depends on?'
}

export function buildDraft({ greeting, template, query, followUp, imageName }) {
  const lines = template
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)

  const greetingLine = greeting?.trim() || 'Hello'
  const body = [
    `${greetingLine},`,
    '',
    'Thank you for your email.',
    query
      ? `You asked: ${query}`
      : 'You asked for a reply based on the current conversation.',
    followUp ? `Follow-up: ${followUp}` : null,
    imageName
      ? `An image was attached (${imageName}). Slice 1 does not read image contents yet.`
      : 'No image was attached.',
    'I could not confirm a record status, payment, or outcome from the information available. If a needed fact is missing, please send it so the reply can stay accurate.',
    '',
    'Kind regards',
  ]
    .filter((line) => line !== null)
    .join('\n')

  if (lines.length === 0) {
    return body
  }

  return body
}

export function draftToHtml(text) {
  return text
    .split('\n')
    .map((line) => (line ? `<p>${escapeHtml(line)}</p>` : '<p></p>'))
    .join('')
}

function escapeHtml(value) {
  return value
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
}
