import { useEffect, useRef, useState } from 'react'
import {
  Button,
  Input,
  Label,
  ProgressBar,
  TextArea,
  TextField,
} from '@heroui/react'
import {
  addKnowledgeNote,
  addKnowledgeUrl,
  deleteKnowledgeSource,
  editKnowledgeNote,
  getKnowledge,
  getKnowledgeUpdate,
  updateKnowledge,
  uploadKnowledgeFiles,
} from '../api'
import Icon, { ActionLabel, sourceIconName } from './Icon'

export default function KnowledgeTab({ onChanged }) {
  const [sources, setSources] = useState([])
  const [url, setUrl] = useState('')
  const [note, setNote] = useState('')
  const [editingId, setEditingId] = useState(null)
  const [editingText, setEditingText] = useState('')
  const [progress, setProgress] = useState(null)
  const [message, setMessage] = useState('')
  const [success, setSuccess] = useState(false)
  const fileInputRef = useRef(null)

  async function refresh() {
    const data = await getKnowledge()
    setSources(data.sources)
    onChanged?.()
  }

  useEffect(() => {
    refresh().catch(() => {
      setSuccess(false)
      setMessage('Could not load knowledge sources.')
    })
  }, [])

  return (
    <div className="flex flex-col gap-3">
      <Button
        fullWidth
        onPress={async () => {
          setSuccess(false)
          setProgress(10)
          setMessage('Updating knowledge…')
          await updateKnowledge()
          let result = await getKnowledgeUpdate()
          while (result.status === 'running') {
            setProgress(result.progress || 10)
            setMessage(result.message || 'Updating knowledge…')
            await new Promise((resolve) => setTimeout(resolve, 300))
            result = await getKnowledgeUpdate()
          }
          setSources(result.sources || [])
          setProgress(100)
          setSuccess(result.status === 'updated')
          setMessage(result.message || 'Knowledge update finished')
          onChanged?.()
        }}
      >
        <ActionLabel icon="refresh">Update knowledge</ActionLabel>
      </Button>
      {progress !== null ? (
        <ProgressBar value={progress} aria-label="Knowledge update progress">
          <ProgressBar.Track>
            <ProgressBar.Fill />
          </ProgressBar.Track>
        </ProgressBar>
      ) : null}
      <input
        ref={fileInputRef}
        className="hidden"
        type="file"
        multiple
        accept=".pdf,.xlsx,.xls,.docx,.doc,.txt,text/plain"
        onChange={async (event) => {
          if (!event.target.files?.length) {
            return
          }
          const data = await uploadKnowledgeFiles(event.target.files)
          setSources(data.sources)
          event.target.value = ''
          onChanged?.()
        }}
      />
      <Button fullWidth variant="secondary" onPress={() => fileInputRef.current?.click()}>
        <ActionLabel icon="upload">Upload documents</ActionLabel>
      </Button>
      <TextField fullWidth value={url} onChange={setUrl}>
        <Label>Website URL</Label>
        <Input placeholder="https://www.example.com" />
      </TextField>
      <Button
        fullWidth
        onPress={async () => {
          if (!url.trim()) {
            return
          }
          const data = await addKnowledgeUrl(url)
          setSources(data.sources)
          setUrl('')
          onChanged?.()
        }}
      >
        <ActionLabel icon="link">Add URL</ActionLabel>
      </Button>
      <TextField fullWidth value={note} onChange={setNote}>
        <Label>Plain-text note</Label>
        <TextArea rows={3} placeholder="Paste a team note or update" />
      </TextField>
      <Button
        fullWidth
        onPress={async () => {
          if (!note.trim()) {
            return
          }
          const data = await addKnowledgeNote(note)
          setSources(data.sources)
          setNote('')
          onChanged?.()
        }}
      >
        <ActionLabel icon="note">Save note</ActionLabel>
      </Button>
      {sources.length === 0 ? (
        <p className="text-sm text-muted">No knowledge sources yet.</p>
      ) : (
        <ul className="flex flex-col gap-2">
          {sources.map((source) => (
            <li
              key={source.id}
              className="rounded-xl border border-border px-3 py-2"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="quill-source-main">
                  <Icon name={sourceIconName(source)} />
                  <div className="min-w-0 flex-1">
                    {source.error ? (
                      <>
                        <p className="text-sm text-danger">{source.error}</p>
                        <p className="break-all text-sm">{source.name}</p>
                      </>
                    ) : (
                      <p className="break-words text-sm font-medium">{source.name}</p>
                    )}
                    <div className="quill-source-meta">
                      <span className="text-xs text-muted">{source.type}</span>
                      {source.included || source.scanStatus === 'failed' ? null : (
                        <span className="quill-chip">Unused until update</span>
                      )}
                      {source.scanStatus === 'failed' ? (
                        <span className="quill-chip is-danger">Scan failed</span>
                      ) : null}
                    </div>
                    {source.type === 'note' ? (
                      <p className="mt-1 text-sm">{source.text}</p>
                    ) : null}
                  </div>
                </div>
                <div className="flex shrink-0 gap-1">
                  {source.type === 'note' ? (
                    <Button
                      size="sm"
                      variant="secondary"
                      onPress={() => {
                        setEditingId(source.id)
                        setEditingText(source.text)
                      }}
                    >
                      <ActionLabel icon="edit">Edit</ActionLabel>
                    </Button>
                  ) : null}
                  <Button
                    size="sm"
                    variant="secondary"
                    onPress={async () => {
                      const data = await deleteKnowledgeSource(source.id)
                      setSources(data.sources)
                      onChanged?.()
                    }}
                  >
                    <ActionLabel icon="trash">Delete</ActionLabel>
                  </Button>
                </div>
              </div>
              {editingId === source.id ? (
                <div className="mt-2 flex flex-col gap-2">
                  <TextArea
                    fullWidth
                    rows={3}
                    value={editingText}
                    onChange={(event) =>
                      setEditingText(
                        typeof event === 'string' ? event : event.target.value,
                      )
                    }
                  />
                  <Button
                    size="sm"
                    onPress={async () => {
                      const data = await editKnowledgeNote(source.id, editingText)
                      setSources(data.sources)
                      setEditingId(null)
                      onChanged?.()
                    }}
                  >
                    Save edit
                  </Button>
                </div>
              ) : null}
            </li>
          ))}
        </ul>
      )}
      {message ? (
        <p className={success ? 'quill-success' : 'text-sm text-muted'}>{message}</p>
      ) : null}
    </div>
  )
}
