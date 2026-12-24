import { useEffect, useState } from 'react'
import { Button, Label, TextArea, TextField } from '@heroui/react'
import { getEmailTemplate, saveEmailTemplate } from '../api'

export default function EmailTemplateTab({ onChanged }) {
  const [draft, setDraft] = useState('')
  const [message, setMessage] = useState('')
  const [success, setSuccess] = useState(false)

  useEffect(() => {
    getEmailTemplate()
      .then((data) => setDraft(data.text))
      .catch(() => {
        setSuccess(false)
        setMessage('Could not load email template.')
      })
  }, [])

  return (
    <div className="flex flex-col gap-3">
      <TextField fullWidth value={draft} onChange={setDraft}>
        <Label>Email template</Label>
        <TextArea rows={8} />
      </TextField>
      <Button
        fullWidth
        onPress={async () => {
          const data = await saveEmailTemplate(draft)
          setDraft(data.text)
          setSuccess(true)
          setMessage('Template replaced.')
          onChanged?.()
        }}
      >
        Replace template
      </Button>
      {message ? (
        <p className={success ? 'quill-success' : 'text-sm text-muted'}>{message}</p>
      ) : null}
    </div>
  )
}
