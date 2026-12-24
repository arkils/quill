import { useEffect, useState } from 'react'
import {
  Alert,
  Button,
  Drawer,
  Label,
  Spinner,
  Switch,
  Tabs,
  useOverlayState,
  useTheme,
} from '@heroui/react'

const TABS = [
  {
    id: 'knowledge',
    label: 'Knowledge base',
    empty: 'No knowledge sources yet.',
  },
  {
    id: 'language',
    label: 'My reply language',
    empty: 'No reply language saved yet.',
  },
  {
    id: 'template',
    label: 'Email template',
    empty: 'No email template saved yet.',
  },
  {
    id: 'model',
    label: 'Model setup',
    empty: 'Model setup is empty. The API token is not saved yet.',
  },
  {
    id: 'config',
    label: 'Config',
    empty: 'Config is empty. Greeting and labels are not saved yet.',
  },
]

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

function EmptyState({ title, detail }) {
  return (
    <div className="rounded-xl border border-dashed border-border px-4 py-6">
      <p className="font-medium">{title}</p>
      <p className="mt-1 text-sm text-muted">{detail}</p>
    </div>
  )
}

function HistoryPanel() {
  return (
    <div className="flex h-full flex-col gap-3">
      <div>
        <p className="text-lg font-semibold">Quill</p>
        <p className="text-sm text-muted">History</p>
      </div>
      <Button fullWidth>New conversation</Button>
      <EmptyState
        title="No conversations yet"
        detail="Past chats will appear here. Opening the app starts a new conversation."
      />
    </div>
  )
}

function SidePanel() {
  return (
    <div className="flex h-full min-h-0 flex-col gap-3">
      <p className="text-sm text-muted">Side panel</p>
      <Tabs
        className="quill-side-tabs flex min-h-0 w-full flex-1 flex-col"
        orientation="vertical"
        align="start"
        defaultSelectedKey="knowledge"
      >
        <Tabs.ListContainer>
          <Tabs.List aria-label="Settings" className="w-full">
            {TABS.map((tab) => (
              <Tabs.Tab key={tab.id} id={tab.id}>
                {tab.label}
              </Tabs.Tab>
            ))}
          </Tabs.List>
        </Tabs.ListContainer>
        {TABS.map((tab) => (
          <Tabs.Panel key={tab.id} id={tab.id} className="pt-3">
            <EmptyState title={tab.label} detail={tab.empty} />
          </Tabs.Panel>
        ))}
      </Tabs>
    </div>
  )
}

function ConversationPanel({ status, showThemeToggle }) {
  return (
    <section className="flex min-h-0 flex-1 flex-col">
      <header className="flex items-start justify-between gap-4 border-b border-border px-5 py-4">
        <div>
          <h1 className="text-2xl font-semibold">Hello</h1>
          <p className="text-sm text-muted">
            Paste a query. Review the draft. Copy and send it yourself.
          </p>
        </div>
        {showThemeToggle ? <ThemeToggle /> : null}
      </header>
      <div className="flex min-h-0 flex-1 flex-col gap-4 p-5">
        {status === 'loading' ? (
          <div className="flex items-center gap-3 rounded-xl border border-border px-4 py-6">
            <Spinner />
            <p>Loading the workspace…</p>
          </div>
        ) : null}
        {status === 'error' ? (
          <Alert status="danger">
            <Alert.Indicator />
            <Alert.Content>
              <Alert.Title>Could not reach the local API</Alert.Title>
              <Alert.Description>
                Start Quill with the local start script, then refresh this page.
              </Alert.Description>
            </Alert.Content>
          </Alert>
        ) : null}
        {status === 'ready' ? (
          <EmptyState
            title="No query yet"
            detail="The conversation stays here while you change settings. Paste a query to draft a reply."
          />
        ) : null}
      </div>
    </section>
  )
}

function App() {
  const isNarrow = useIsNarrow()
  const historyDrawer = useOverlayState()
  const settingsDrawer = useOverlayState()
  const [status, setStatus] = useState('loading')

  useEffect(() => {
    let cancelled = false

    fetch('http://127.0.0.1:8000/health')
      .then((response) => {
        if (!response.ok) {
          throw new Error('Health check failed')
        }
        return response.json()
      })
      .then(() => {
        if (!cancelled) {
          setStatus('ready')
        }
      })
      .catch(() => {
        if (!cancelled) {
          setStatus('error')
        }
      })

    return () => {
      cancelled = true
    }
  }, [])

  return (
    <div className="min-h-screen bg-background text-foreground">
      {isNarrow ? (
        <div className="flex min-h-screen flex-col">
          <div className="flex items-center justify-between gap-3 border-b border-border px-4 py-3">
            <p className="font-semibold">Quill</p>
            <div className="flex items-center gap-2">
              <ThemeToggle />
              <Button variant="secondary" onPress={historyDrawer.open}>
                History
              </Button>
              <Button variant="secondary" onPress={settingsDrawer.open}>
                Settings
              </Button>
            </div>
          </div>
          <ConversationPanel status={status} />
          <Drawer state={historyDrawer}>
            <Drawer.Backdrop>
              <Drawer.Content placement="left">
                <Drawer.Dialog>
                  <Drawer.CloseTrigger />
                  <Drawer.Header>
                    <Drawer.Heading>History</Drawer.Heading>
                  </Drawer.Header>
                  <Drawer.Body>
                    <HistoryPanel />
                  </Drawer.Body>
                </Drawer.Dialog>
              </Drawer.Content>
            </Drawer.Backdrop>
          </Drawer>
          <Drawer state={settingsDrawer}>
            <Drawer.Backdrop>
              <Drawer.Content placement="right">
                <Drawer.Dialog>
                  <Drawer.CloseTrigger />
                  <Drawer.Header>
                    <Drawer.Heading>Settings</Drawer.Heading>
                  </Drawer.Header>
                  <Drawer.Body>
                    <SidePanel />
                  </Drawer.Body>
                </Drawer.Dialog>
              </Drawer.Content>
            </Drawer.Backdrop>
          </Drawer>
        </div>
      ) : (
        <div className="grid min-h-screen grid-cols-[220px_340px_minmax(0,1fr)]">
          <aside className="border-r border-border bg-surface p-4">
            <HistoryPanel />
          </aside>
          <aside className="border-r border-border bg-surface p-4">
            <SidePanel />
          </aside>
          <ConversationPanel status={status} showThemeToggle />
        </div>
      )}
    </div>
  )
}

export default App
