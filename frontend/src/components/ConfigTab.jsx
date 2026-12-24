import { useEffect, useState } from 'react'
import { Button, Input, Label, TextField } from '@heroui/react'
import { getConfig, saveConfig } from '../api'

const FIELDS = [
  ['displayName', 'Display name'],
  ['greeting', 'Greeting'],
  ['subtitle', 'Workspace subtitle'],
  ['queryLabel', 'Query label'],
  ['sendLabel', 'Send button label'],
  ['copyLabel', 'Copy button label'],
  ['newConversationLabel', 'New conversation label'],
]

export default function ConfigTab({ onSaved }) {
  const [config, setConfig] = useState(null)
  const [status, setStatus] = useState('')
  const [success, setSuccess] = useState(false)

  useEffect(() => {
    getConfig()
      .then(setConfig)
      .catch(() => {
        setSuccess(false)
        setStatus('Could not load config.')
      })
  }, [])

  if (!config) {
    return <p className="text-sm text-muted">{status || 'Loading config…'}</p>
  }

  return (
    <form
      className="flex flex-col gap-3"
      onSubmit={async (event) => {
        event.preventDefault()
        const saved = await saveConfig(config)
        setConfig(saved)
        setSuccess(true)
        setStatus('Config saved.')
        onSaved?.(saved)
      }}
    >
      {FIELDS.map(([key, label]) => (
        <TextField
          key={key}
          fullWidth
          value={config[key] || ''}
          onChange={(value) => setConfig((current) => ({ ...current, [key]: value }))}
        >
          <Label>{label}</Label>
          <Input />
        </TextField>
      ))}
      <Button fullWidth type="submit">
        Save config
      </Button>
      {status ? (
        <p className={success ? 'quill-success' : 'text-sm text-muted'}>{status}</p>
      ) : null}
    </form>
  )
}
