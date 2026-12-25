import { useEffect, useRef, useState } from 'react'
import {
  Accordion,
  Button,
  Drawer,
  Label,
  Switch,
  useOverlayState,
  useTheme,
} from '@heroui/react'
import {
  createConversation,
  deleteConversation,
  getConfig,
  getConversation,
  getHealth,
  getKnowledge,
  getTokenStatus,
  listConversations,
} from './api'
import ConfigTab from './components/ConfigTab'
import ConversationPanel from './components/ConversationPanel'
import EmailTemplateTab from './components/EmailTemplateTab'
import GuardrailsTab from './components/GuardrailsTab'
import Icon, { ActionLabel } from './components/Icon'
import KnowledgeTab from './components/KnowledgeTab'
import ModelSetupTab from './components/ModelSetupTab'
import ReplyLanguageTab from './components/ReplyLanguageTab'

const SETTINGS = [
  { id: 'knowledge', label: 'Knowledge base', icon: 'knowledge' },
  { id: 'language', label: 'My reply language', icon: 'language' },
  { id: 'guardrails', label: 'Reply guardrails', icon: 'template' },
  { id: 'template', label: 'Email template', icon: 'template' },
  { id: 'model', label: 'Model setup', icon: 'model' },
  { id: 'config', label: 'Config', icon: 'config' },
]

function shortDate(value) {
  if (!value) {
    return ''
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return ''
  }
  return date.toLocaleDateString(undefined, { day: 'numeric', month: 'short' })
}

const MIN_PANEL_WIDTH = 384
const PANEL_WIDTH_KEY = 'quill-panel-width'
const SETTINGS_EXPANDED_KEY = 'quill-settings-expanded'
const SETTINGS_IDS = new Set(SETTINGS.map((section) => section.id))

function readExpandedSettings() {
  try {
    const saved = JSON.parse(window.localStorage.getItem(SETTINGS_EXPANDED_KEY) || 'null')
    if (Array.isArray(saved)) {
      return new Set(saved.filter((id) => SETTINGS_IDS.has(id)))
    }
  } catch {
    return new Set()
  }
  return new Set()
}

function readPanelWidth() {
  const saved = Number(window.localStorage.getItem(PANEL_WIDTH_KEY))
  if (Number.isFinite(saved) && saved >= MIN_PANEL_WIDTH) {
    return saved
  }
  return MIN_PANEL_WIDTH
}

function maxPanelWidth() {
  return Math.max(MIN_PANEL_WIDTH, Math.min(640, Math.round(window.innerWidth * 0.5)))
}

function useIsNarrow() {
  const [isNarrow, setIsNarrow] = useState(() =>
    window.matchMedia('(max-width: 960px)').matches,
  )

  useEffect(() => {
    const media = window.matchMedia('(max-width: 960px)')
    const onChange = () => setIsNarrow(media.matches)
    media.addEventListener('change', onChange)
    return () => media.removeEventListener('change', onChange)
  }, [])

  return isNarrow
}

function ThemeToggle() {
  const { resolvedTheme, setTheme } = useTheme('system')
  const isDark = resolvedTheme === 'dark'

  return (
    <Switch
      isSelected={isDark}
      onChange={(selected) => setTheme(selected ? 'dark' : 'light')}
    >
      <Switch.Content>
        <Switch.Control>
          <Switch.Thumb />
        </Switch.Control>
        <Label>Dark mode</Label>
      </Switch.Content>
    </Switch>
  )
}

function HistoryPanel({
  config,
  conversations,
  activeId,
  onNewConversation,
  onOpenConversation,
  onDeleteConversation,
}) {
  const historyItems = conversations.filter((item) => !item.empty)

  return (
    <div className="flex h-full flex-col gap-3">
      <div>
        <p className="text-lg font-semibold">{config?.displayName || 'Quill'}</p>
        <p className="quill-panel-heading text-sm text-muted">
          <Icon name="history" size={20} />
          History
        </p>
      </div>
      <Button fullWidth onPress={onNewConversation}>
        <ActionLabel icon="plus">
          {config?.newConversationLabel || 'New conversation'}
        </ActionLabel>
      </Button>
      {historyItems.length === 0 ? (
        <div className="rounded-xl border border-dashed border-border px-4 py-6">
          <p className="font-medium">No conversations yet</p>
          <p className="mt-1 text-sm text-muted">
            Past chats will appear here. Opening the app starts a new conversation.
          </p>
        </div>
      ) : (
        <ul className="quill-history-list min-h-0 flex-1">
          {historyItems.map((item) => (
            <li key={item.id}>
              <button
                type="button"
                className={
                  item.id === activeId
                    ? 'quill-history-item is-active'
                    : 'quill-history-item'
                }
                onClick={() => onOpenConversation(item.id)}
              >
                <Icon name="chat" />
                <span className="quill-history-copy">
                  <span className="quill-history-title">{item.title}</span>
                  <span className="quill-history-date">
                    {shortDate(item.updatedAt || item.createdAt)}
                  </span>
                </span>
              </button>
              <button
                type="button"
                className="quill-history-delete"
                aria-label="Delete"
                onClick={() => onDeleteConversation(item.id)}
              >
                <Icon name="trash" />
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

function SettingsSections({ onConfigSaved, onTokenSaved }) {
  const [knowledgeSummary, setKnowledgeSummary] = useState('Loading sources…')
  const [expandedKeys, setExpandedKeys] = useState(readExpandedSettings)

  async function refreshKnowledgeSummary() {
    const knowledge = await getKnowledge()
    const sourceCount = knowledge.sources.length
    setKnowledgeSummary(
      sourceCount === 0
        ? 'No sources yet'
        : `${sourceCount} source${sourceCount === 1 ? '' : 's'}`,
    )
  }

  useEffect(() => {
    refreshKnowledgeSummary().catch(() => {})
  }, [])

  function handleExpandedChange(keys) {
    const next = new Set(keys)
    setExpandedKeys(next)
    window.localStorage.setItem(SETTINGS_EXPANDED_KEY, JSON.stringify([...next]))
  }

  const panels = {
    knowledge: <KnowledgeTab onChanged={refreshKnowledgeSummary} />,
    language: <ReplyLanguageTab />,
    guardrails: <GuardrailsTab />,
    template: <EmailTemplateTab />,
    model: <ModelSetupTab onSaved={onTokenSaved} />,
    config: <ConfigTab onSaved={onConfigSaved} />,
  }

  return (
    <Accordion
      allowsMultipleExpanded
      className="quill-settings-accordion"
      expandedKeys={expandedKeys}
      onExpandedChange={handleExpandedChange}
    >
      {SETTINGS.map((section) => (
        <Accordion.Item key={section.id} id={section.id}>
          <Accordion.Heading>
            <Accordion.Trigger>
              <span className="quill-settings-heading">
                <Icon name={section.icon} />
                <span className="quill-settings-heading-text">
                  <span>{section.label}</span>
                  {section.id === 'knowledge' ? (
                    <span className="quill-settings-summary">
                      {knowledgeSummary}
                    </span>
                  ) : null}
                </span>
              </span>
              <Accordion.Indicator />
            </Accordion.Trigger>
          </Accordion.Heading>
          <Accordion.Panel>
            <Accordion.Body>{panels[section.id]}</Accordion.Body>
          </Accordion.Panel>
        </Accordion.Item>
      ))}
    </Accordion>
  )
}

function SidePanel({
  history,
  onConfigSaved,
  onTokenSaved,
}) {
  return (
    <div className="quill-side-panel">
      <div className="quill-side-history">{history}</div>
      <div className="quill-side-settings">
        <p className="quill-panel-heading mb-2 text-sm text-muted">
          <Icon name="settings" size={20} />
          Settings
        </p>
        <SettingsSections
          onConfigSaved={onConfigSaved}
          onTokenSaved={onTokenSaved}
        />
      </div>
    </div>
  )
}

export default function App() {
  const isNarrow = useIsNarrow()
  const panelDrawer = useOverlayState()
  const [status, setStatus] = useState('loading')
  const [config, setConfig] = useState(null)
  const [setupIncomplete, setSetupIncomplete] = useState(false)
  const [conversations, setConversations] = useState([])
  const [conversation, setConversation] = useState(null)
  const [composerReset, setComposerReset] = useState(0)
  const [panelWidth, setPanelWidth] = useState(readPanelWidth)
  const panelWidthRef = useRef(panelWidth)
  const resizingRef = useRef(false)
  const resizeHandleRef = useRef(null)

  useEffect(() => {
    panelWidthRef.current = panelWidth
  }, [panelWidth])

  function startPanelResize(event) {
    if (resizingRef.current) {
      return
    }
    resizingRef.current = true
    event.preventDefault()
    const startX = event.clientX
    const startWidth = panelWidthRef.current

    function onMove(moveEvent) {
      const next = Math.min(
        Math.max(startWidth + (moveEvent.clientX - startX), MIN_PANEL_WIDTH),
        maxPanelWidth(),
      )
      panelWidthRef.current = next
      setPanelWidth(next)
    }

    function onUp() {
      resizingRef.current = false
      window.removeEventListener('pointermove', onMove)
      window.removeEventListener('pointerup', onUp)
      window.removeEventListener('mousemove', onMove)
      window.removeEventListener('mouseup', onUp)
      window.localStorage.setItem(PANEL_WIDTH_KEY, String(panelWidthRef.current))
    }

    window.addEventListener('pointermove', onMove)
    window.addEventListener('pointerup', onUp)
    window.addEventListener('mousemove', onMove)
    window.addEventListener('mouseup', onUp)
  }

  useEffect(() => {
    const handle = resizeHandleRef.current
    if (!handle || isNarrow) {
      return undefined
    }
    handle.addEventListener('pointerdown', startPanelResize)
    handle.addEventListener('mousedown', startPanelResize)
    return () => {
      handle.removeEventListener('pointerdown', startPanelResize)
      handle.removeEventListener('mousedown', startPanelResize)
    }
  }, [isNarrow])

  async function refreshHistory() {
    const data = await listConversations()
    setConversations(data.conversations)
  }

  async function startNewConversation() {
    setComposerReset((value) => value + 1)
    panelDrawer.close()
    if (conversation && (conversation.messages || []).length === 0) {
      return
    }
    const created = await createConversation()
    setConversation(created)
    await refreshHistory()
  }

  async function removeConversation(id) {
    await deleteConversation(id)
    const listed = await listConversations()
    setConversations(listed.conversations)
    if (conversation?.id !== id) {
      return
    }
    const emptyCurrent = listed.conversations.find((item) => item.empty)
    if (emptyCurrent) {
      setConversation(await getConversation(emptyCurrent.id))
      return
    }
    const created = await createConversation()
    setConversation(created)
    await refreshHistory()
  }

  useEffect(() => {
    let cancelled = false

    async function boot() {
      try {
        await getHealth()
        const [loadedConfig, tokenStatus] = await Promise.all([
          getConfig(),
          getTokenStatus(),
        ])
        if (cancelled) {
          return
        }
        setConfig(loadedConfig)
        setSetupIncomplete(tokenStatus.setupIncomplete)
        const listed = await listConversations()
        const latest = listed.conversations[0]
        if (latest) {
          const full = await getConversation(latest.id)
          if (full.messages.length === 0) {
            setConversation(full)
            setConversations(listed.conversations)
          } else {
            await startNewConversation()
          }
        } else {
          await startNewConversation()
        }
        if (!cancelled) {
          setStatus('ready')
        }
      } catch {
        if (!cancelled) {
          setStatus('error')
        }
      }
    }

    boot()
    return () => {
      cancelled = true
    }
  }, [])

  const history = (
    <HistoryPanel
      config={config}
      conversations={conversations}
      activeId={conversation?.id}
      onNewConversation={startNewConversation}
      onOpenConversation={async (id) => {
        const loaded = await getConversation(id)
        setConversation(loaded)
        panelDrawer.close()
      }}
      onDeleteConversation={removeConversation}
    />
  )

  const side = (
    <SidePanel
      history={history}
      onConfigSaved={setConfig}
      onTokenSaved={(tokenStatus) =>
        setSetupIncomplete(tokenStatus.setupIncomplete)
      }
    />
  )

  const workspace = (
    <ConversationPanel
      status={status}
      showThemeToggle={!isNarrow}
      themeToggle={<ThemeToggle />}
      config={config}
      conversation={conversation}
      composerReset={composerReset}
      setupIncomplete={setupIncomplete}
      onConversationChange={(next) => {
        setConversation(next)
        setConversations((current) =>
          current.map((item) =>
            item.id === next.id
              ? {
                  ...item,
                  title: next.title,
                  empty: (next.messages || []).length === 0,
                }
              : item,
          ),
        )
      }}
    />
  )

  return (
    <div className="h-screen overflow-hidden bg-background text-foreground">
      {isNarrow ? (
        <div className="flex h-screen flex-col">
          <div className="flex items-center justify-between gap-3 border-b border-border px-4 py-3">
            <p className="font-semibold">{config?.displayName || 'Quill'}</p>
            <div className="flex items-center gap-2">
              <ThemeToggle />
              <Button variant="secondary" onPress={panelDrawer.open}>
                <ActionLabel icon="menu">Menu</ActionLabel>
              </Button>
            </div>
          </div>
          {workspace}
          <Drawer state={panelDrawer}>
            <Drawer.Backdrop>
              <Drawer.Content placement="left">
                <Drawer.Dialog className="h-full">
                  <Drawer.CloseTrigger />
                  <Drawer.Header>
                    <Drawer.Heading>Menu</Drawer.Heading>
                  </Drawer.Header>
                  <Drawer.Body className="min-h-0 flex-1 overflow-hidden p-0">
                    {side}
                  </Drawer.Body>
                </Drawer.Dialog>
              </Drawer.Content>
            </Drawer.Backdrop>
          </Drawer>
        </div>
      ) : (
        <div
          className="grid h-screen"
          style={{ gridTemplateColumns: `${panelWidth}px minmax(0, 1fr)` }}
        >
          <aside className="relative min-h-0 overflow-hidden border-r border-border bg-surface p-4">
            {side}
            <button
              ref={resizeHandleRef}
              type="button"
              className="quill-side-resize"
              aria-label="Resize side panel"
            />
          </aside>
          {workspace}
        </div>
      )}
    </div>
  )
}
