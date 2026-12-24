import { useEffect, useState } from 'react'
import { Alert, Button, Input, Label, TextField } from '@heroui/react'
import { getTokenStatus, saveToken } from '../api'

export default function ModelSetupTab({ onSaved }) {
  const [token, setToken] = useState('')
  const [status, setStatus] = useState(null)
  const [message, setMessage] = useState('')
  const [success, setSuccess] = useState(false)

  useEffect(() => {
    getTokenStatus()
      .then(setStatus)
      .catch(() => {
        setSuccess(false)
        setMessage('Could not load model setup.')
      })
  }, [])

  return (
    <div className="flex flex-col gap-3">
      {!status ? (
        <p className="text-sm text-muted">Loading model setup…</p>
      ) : status.setupIncomplete ? (
        <Alert status="warning">
          <Alert.Indicator />
          <Alert.Content>
            <Alert.Title>Setup incomplete</Alert.Title>
            <Alert.Description>
              Save an OpenAI API token to finish model setup. Model names stay as
              built-in defaults.
            </Alert.Description>
          </Alert.Content>
        </Alert>
      ) : (
        <p className="text-sm text-muted">Saved token: {status.masked}</p>
      )}
      <TextField fullWidth value={token} onChange={setToken}>
        <Label>OpenAI API token</Label>
        <Input type="password" placeholder="Paste token" />
      </TextField>
      <Button
        fullWidth
        onPress={async () => {
          const saved = await saveToken(token)
          setStatus(saved)
          setToken('')
          setSuccess(true)
          setMessage('Token saved locally.')
          onSaved?.(saved)
        }}
      >
        Save token
      </Button>
      <p className="text-sm text-muted">
        The token stays on this machine and is not committed to git. Model names
        are built-in defaults.
      </p>
      {message ? (
        <p className={success ? 'quill-success' : 'text-sm text-muted'}>{message}</p>
      ) : null}
    </div>
  )
}
