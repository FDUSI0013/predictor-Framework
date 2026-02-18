import { useState, useEffect } from 'react'
import { Routes, Route, Link, useLocation } from 'react-router-dom'
import {
    LayoutDashboard, Settings, Shield,
    ChevronLeft, ChevronRight, FileEdit
} from 'lucide-react'

import DashboardPage from './pages/DashboardPage'
import ClaimDetailPage from './pages/ClaimDetailPage'
import CustomerPortalPage from './pages/CustomerPortalPage'
import SettingsPage from './pages/SettingsPage'

const navItems = [
    { path: '/', icon: LayoutDashboard, label: 'Dashboard' },
    { path: '/submit-claim', icon: FileEdit, label: 'Submit Claim' },
    { path: '/settings', icon: Settings, label: 'Settings' },
]

function App() {
    const location = useLocation()
    const [collapsed, setCollapsed] = useState(false)
    const [currentTime, setCurrentTime] = useState(new Date())

    useEffect(() => {
        const t = setInterval(() => setCurrentTime(new Date()), 1000)
        return () => clearInterval(t)
    }, [])

    const timeStr = currentTime.toLocaleTimeString('en-US', {
        hour: '2-digit', minute: '2-digit', second: '2-digit'
    })
    const dateStr = currentTime.toLocaleDateString('en-US', {
        weekday: 'short', month: 'short', day: 'numeric'
    })

    return (
        <div className="min-h-screen flex">
            {/* Sidebar */}
            <nav className={`${collapsed ? 'w-16' : 'w-60'} glass fixed h-full flex flex-col transition-all duration-300 z-40`}>
                {/* Logo */}
                <div className="p-4 border-b border-dark-700/50">
                    <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-primary-500 to-purple-500 flex items-center justify-center flex-shrink-0">
                            <Shield className="w-5 h-5 text-white" />
                        </div>
                        {!collapsed && (
                            <div>
                                <h1 className="text-lg font-bold bg-gradient-to-r from-primary-400 to-purple-400 bg-clip-text text-transparent leading-tight">
                                    FD PrediX
                                </h1>
                                <p className="text-[10px] text-dark-400 leading-tight">AI-Powered Claims Intelligence</p>
                            </div>
                        )}
                    </div>
                </div>

                {/* Navigation */}
                <div className="flex-1 py-4">
                    <ul className="space-y-1 px-2">
                        {navItems.map((item) => {
                            const isActive = location.pathname === item.path
                                || (item.path === '/' && location.pathname.startsWith('/claim/'))
                            const Icon = item.icon
                            return (
                                <li key={item.path}>
                                    <Link
                                        to={item.path}
                                        className={`
                                            flex items-center gap-3 px-3 py-2.5 rounded-lg
                                            transition-all duration-200
                                            ${isActive
                                                ? 'bg-primary-600/20 text-primary-400 border-l-2 border-primary-400'
                                                : 'text-dark-400 hover:text-white hover:bg-dark-700/50'
                                            }
                                        `}
                                        title={item.label}
                                    >
                                        <Icon size={18} />
                                        {!collapsed && <span className="font-medium text-sm">{item.label}</span>}
                                    </Link>
                                </li>
                            )
                        })}
                    </ul>
                </div>

                {/* Collapse button */}
                <div className="p-2 border-t border-dark-700/50">
                    <button
                        onClick={() => setCollapsed(!collapsed)}
                        className="w-full flex items-center justify-center p-2 text-dark-500 hover:text-white rounded-lg hover:bg-dark-700/50 transition-colors"
                    >
                        {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
                    </button>
                </div>

                {/* Footer */}
                {!collapsed && (
                    <div className="p-3 border-t border-dark-700/50">
                        <div className="flex items-center gap-2 text-[10px] text-dark-500">
                            <div className="w-5 h-5 rounded bg-dark-700 flex items-center justify-center">
                                <span className="text-primary-400 font-bold text-[8px]">FD</span>
                            </div>
                            Fulcrum Digital © 2026
                        </div>
                    </div>
                )}
            </nav>

            {/* Main area */}
            <div className={`flex-1 ${collapsed ? 'ml-16' : 'ml-60'} transition-all duration-300 flex flex-col`}>
                {/* Top bar */}
                <header className="sticky top-0 z-30 px-6 py-3 glass border-b border-dark-700/30 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="flex items-center gap-2 px-2.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/20">
                            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                            <span className="text-[10px] font-medium text-emerald-400 uppercase tracking-wider">System Active</span>
                        </div>
                    </div>
                    <div className="flex items-center gap-4">
                        <div className="text-right">
                            <p className="text-xs font-mono text-dark-300">{timeStr}</p>
                            <p className="text-[10px] text-dark-500">{dateStr}</p>
                        </div>
                    </div>
                </header>

                {/* Page content */}
                <main className="flex-1 p-6 overflow-y-auto">
                    <Routes>
                        <Route path="/" element={<DashboardPage />} />
                        <Route path="/claim/:claimId" element={<ClaimDetailPage />} />
                        <Route path="/submit-claim" element={<CustomerPortalPage />} />
                        <Route path="/settings" element={<SettingsPage />} />
                    </Routes>
                </main>
            </div>
        </div>
    )
}

export default App
