import { useEffect, useState } from 'react'
import { DispatchPage } from './pages/DispatchPage'
import { EventReportPage } from './pages/EventReportPage'
import { RouteMapPage } from './pages/RouteMapPage'

export default function App() {
  const [hash, setHash] = useState(window.location.hash || '#dispatch')

  useEffect(() => {
    const onHashChange = () => setHash(window.location.hash || '#dispatch')
    window.addEventListener('hashchange', onHashChange)
    return () => window.removeEventListener('hashchange', onHashChange)
  }, [])

  if (hash === '#event') return <EventReportPage />
  if (hash === '#map') return <RouteMapPage />
  return <DispatchPage />
}
