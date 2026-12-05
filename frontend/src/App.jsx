import { Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/Layout.jsx'
import Home from './pages/Home.jsx'
import Plan from './pages/Plan.jsx'
import Result from './pages/Result.jsx'
import Dashboard from './pages/Dashboard.jsx'
import Trips from './pages/Trips.jsx'
import Saved from './pages/Saved.jsx'
import About from './pages/About.jsx'
import Settings from './pages/Settings.jsx'
import Shared from './pages/Shared.jsx'
import Login from './pages/Login.jsx'

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/plan" element={<Plan />} />
        <Route path="/trip/:id" element={<Result />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/trips" element={<Trips />} />
        <Route path="/saved" element={<Saved />} />
        <Route path="/about" element={<About />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="/login" element={<Login />} />
        <Route path="/shared/:token" element={<Shared />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  )
}
