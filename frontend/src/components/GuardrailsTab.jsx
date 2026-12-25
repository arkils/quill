import { useEffect, useState } from 'react'
import { Button, Label, TextArea, TextField } from '@heroui/react'
import { getReplyGuardrails, saveReplyGuardrails } from '../api'

export default function GuardrailsTab({ onChanged }) {
  const [draft, setDraft] = useState('')
  const [message, setMessage] = useState('')
  const [success, setSuccess] = useState(false)

  useEffect(() => {
    let cancelled = false

    async function load() {
      for (let attempt = 0; attempt < 4; attempt += 1) {
        try {
          const data = await getReplyGuardrails()
          if (cancelled) {
            return
          }
          setDraft(data.text || '')
          setSuccess(false)
          setMessage('')
          return
        } catch (error) {
          if (cancelled) {
            return
          }
          if (attempt === 3) {
            setSuccess(false)
            setMessage(error.message || 'Could not load reply guardrails.')
            return
          }
          await new Promise((resolve) => setTimeout(resolve, 400))
        }
      }
    }

    load()
    return () => {
      cancelled = true
    }
  }, [])

  return (
    <div className="flex flex-col gap-3">
      <TextField fullWidth value={draft} onChange={setDraft}>
        <Label>Reply guardrails</Label>
        <TextArea rows={8} />
      </TextField>
      <Button
        fullWidth
        onPress={async () => {
          try {
            const data = await saveReplyGuardrails(draft)
            setDraft(data.text)
            setSuccess(true)
            setMessage('Reply guardrails saved.')
            onChanged?.()
          } catch (error) {
            setSuccess(false)
            setMessage(error.message || 'Could not save reply guardrails.')
          }
        }}
      >
        Save guardrails
      </Button>
      {message ? (
        <p className={success ? 'quill-success' : 'text-sm text-muted'}>{message}</p>
      ) : null}
    </div>
  )
}
