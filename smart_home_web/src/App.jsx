import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { MockStateProvider } from './context/MockState'
import HomePage from './pages/HomePage'
import DevicesPage from './pages/DevicesPage'
import DoorPage from './pages/DoorPage'
import WindowPage from './pages/WindowPage'
import PackagePage from './pages/PackagePage'
import LightPage from './pages/LightPage'
import AlarmPage from './pages/AlarmPage'
import AiPage from './pages/AiPage'
import EnvironmentPage from './pages/EnvironmentPage'
import ActivityPage from './pages/ActivityPage'
import NotificationsPage from './pages/NotificationsPage'
import SettingsPage from './pages/SettingsPage'
import OfflinePage from './pages/OfflinePage'
import './styles/app.css'

export default function App() {
  return (
    <MockStateProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/devices" element={<DevicesPage />} />
          <Route path="/door" element={<DoorPage />} />
          <Route path="/window" element={<WindowPage />} />
          <Route path="/package" element={<PackagePage />} />
          <Route path="/light" element={<LightPage />} />
          <Route path="/alarm" element={<AlarmPage />} />
          <Route path="/ai" element={<AiPage />} />
          <Route path="/environment" element={<EnvironmentPage />} />
          <Route path="/activity" element={<ActivityPage />} />
          <Route path="/notifications" element={<NotificationsPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="/offline" element={<OfflinePage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </MockStateProvider>
  )
}
