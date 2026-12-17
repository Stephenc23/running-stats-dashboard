import { useEffect } from 'react'
import { Routes, Route, Navigate, useLocation } from 'react-router-dom'
import { getToken } from './api'
import Layout from './components/Layout'
import Login from './pages/Login'
import Register from './pages/Register'
import Dashboard from './pages/Dashboard'
import Runs from './pages/Runs'
import RunDetail from './pages/RunDetail'
import AddRuns from './pages/AddRuns'
import Recommendations from './pages/Recommendations'
import ForgotPassword from './pages/ForgotPassword'
import ResetPassword from './pages/ResetPassword'
import Account from './pages/Account'
import Privacy from './pages/Privacy'

const TITLES = {
  '/': 'Dashboard',
  '/login': 'Sign in',
  '/register': 'Create your account',
  '/forgot-password': 'Forgot your password',
  '/reset-password': 'Choose a new password',
  '/privacy': 'Privacy',
  '/runs': 'Runs',
  '/add': 'Add runs',
  '/recommendations': 'Training',
  '/account': 'Your account',
}

function Protected({ children }) {
  if (!getToken()) return <Navigate to="/login" replace />
  return children
}

export default function App() {
  const { pathname } = useLocation()
  // A run's page puts its own name here once it has loaded.
  useEffect(() => { document.title = `${TITLES[pathname] || 'Run'} | Running Stats` }, [pathname])

  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password" element={<ResetPassword />} />
      <Route path="/privacy" element={<Privacy />} />
      <Route
        path="/"
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route index element={<Dashboard />} />
        <Route path="runs" element={<Runs />} />
        <Route path="runs/:id" element={<RunDetail />} />
        <Route path="add" element={<AddRuns />} />
        <Route path="recommendations" element={<Recommendations />} />
        <Route path="account" element={<Account />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
