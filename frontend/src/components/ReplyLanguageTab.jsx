import { useEffect, useState } from 'react'
import { Button, Label, TextArea, TextField } from '@heroui/react'
import { applyLanguageInstruction, getReplyLanguage } from '../api'

export default function ReplyLanguageTab({ onChanged }) {
  const [text, setText] = useState('')
  const [instruction, setInstruction] = useState('')
  const [message, setMessage] = useState('')
  const [success, setSuccess] = useState(false)

  useEffect(() => {
    getReplyLanguage()
      .then((data) => setText(data.text))
      .catch(() => {
        setSuccess(false)
        setMessage('Could not load reply language.')
      })
  }, [])

  return (
    <div className="flex flex-col gap-3">
      <pre className="whitespace-pre-wrap rounded-xl border border-border px-3 py-2 text-sm">
        {text || 'Loading starter Markdown…'}
      </pre>
      <TextField fullWidth value={instruction} onChange={setInstruction}>
        <Label>Instruction</Label>
        <TextArea
          rows={2}
          placeholder="From now on keep the language more polite"
        />
      </TextField>
      <Button
        fullWidth
        onPress={async () => {
          if (!instruction.trim()) {
            return
          }
          try {
            const data = await applyLanguageInstruction(instruction)
            setText(data.text)
            setInstruction('')
            setSuccess(true)
            setMessage('Reply-language Markdown updated.')
            onChanged?.()
          } catch (error) {
            setSuccess(false)
            setMessage(error.message || 'Could not update reply language.')
          }
        }}
      >
        Update language
      </Button>
      {message ? (
        <p className={success ? 'quill-success' : 'text-sm text-muted'}>{message}</p>
      ) : null}
    </div>
  )
}
