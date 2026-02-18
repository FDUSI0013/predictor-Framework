import { useState, useEffect, useCallback } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import {
    Shield, AlertTriangle, TrendingUp,
    Search, Filter, RefreshCw, Bell, ChevronRight,
    Activity, DollarSign, Zap, X
} from 'lucide-react'
import { api, Claim } from '../api/client'
import ArchitectureModal from '../components/ArchitectureModal'

// ─── P&C 15-Stage Info ─────────────────────────────────────────────
const STAGE_NAMES = [
    "First Notice of Loss (FNOL)",
    "Claim Registration",
    "Policy Validation",
    "Coverage Verification",
    "Document Intake & Digitization",
    "Fraud Pre-Screening",
    "Loss Triage & Severity Assessment",
    "Adjuster / Surveyor Assignment",
    "Damage Assessment & Inspection",
    "Estimate Validation",
    "Liability Determination",
    "Fraud Investigation (SIU Review)",
    "Settlement Calculation",
    "Approval & Adjudication",
    "Payment & Claim Closure",
]

// ─── Stage badge component ─────────────────────────────────────────
function StageBadge({ stageNumber }: { stageNumber: number }) {
    // Color by position in lifecycle
    let bg: string, text: string, dot: string
    if (stageNumber <= 4) {
        // Early stages — blue/teal
        bg = 'bg-blue-500/15'; text = 'text-blue-400'; dot = 'bg-blue-400'
    } else if (stageNumber <= 8) {
        // Mid stages — yellow/orange
        bg = 'bg-yellow-500/15'; text = 'text-yellow-400'; dot = 'bg-yellow-400'
    } else if (stageNumber <= 12) {
        // Investigation/assessment — orange/red
        bg = 'bg-orange-500/15'; text = 'text-orange-400'; dot = 'bg-orange-400'
    } else {
        // Final stages — green/emerald
        bg = 'bg-emerald-500/15'; text = 'text-emerald-400'; dot = 'bg-emerald-400'
    }
    return (
        <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium ${bg} ${text}`}>
            <span className={`w-1.5 h-1.5 rounded-full ${dot}`}></span>
            {stageNumber}/15
        </span>
    )
}

// Risk meter component
function RiskMeter({ score, level }: { score: number; level: string }) {
    const pct = Math.round(score)
    const color = level === 'CRITICAL' ? '#ef4444'
        : level === 'HIGH' ? '#f97316'
            : level === 'MEDIUM' ? '#eab308'
                : '#22c55e'
    return (
        <div className="flex items-center gap-2">
            <div className="flex-1 h-2 bg-dark-700 rounded-full overflow-hidden" style={{ minWidth: 60 }}>
                <div
                    className="h-full rounded-full transition-all duration-500"
                    style={{ width: `${pct}%`, background: color }}
                />
            </div>
            <span className="text-xs font-semibold" style={{ color, minWidth: 32 }}>{pct}%</span>
        </div>
    )
}

// Risk level badge
function RiskBadge({ level }: { level: string }) {
    const config: Record<string, string> = {
        'CRITICAL': 'bg-red-500/20 text-red-400 border border-red-500/30',
        'HIGH': 'bg-orange-500/20 text-orange-400 border border-orange-500/30',
        'MEDIUM': 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30',
        'LOW': 'bg-green-500/20 text-green-400 border border-green-500/30',
    }
    return (
        <span className={`px-2 py-0.5 rounded text-xs font-bold ${config[level] || config['LOW']}`}>
            {level}
        </span>
    )
}

// Toast notification
function Toast({ claim, onClose }: { claim: Claim; onClose: () => void }) {
    useEffect(() => {
        const t = setTimeout(onClose, 6000)
        return () => clearTimeout(t)
    }, [onClose])
    return (
        <div className="animate-slide-up glass-card border-l-4 border-primary-400 p-4 flex items-start gap-3 shadow-2xl max-w-sm">
            <Bell className="w-5 h-5 text-primary-400 flex-shrink-0 mt-0.5" />
            <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-white">New P&C Claim Ingested</p>
                <p className="text-xs text-dark-400 mt-0.5">
                    {claim.claim_id} — {claim.claimant_name}
                </p>
                <div className="mt-1 flex items-center gap-2">
                    <RiskBadge level={claim.risk_level} />
                    <span className="text-xs text-dark-500">AI analysis complete</span>
                </div>
            </div>
            <button onClick={onClose} className="text-dark-500 hover:text-white">
                <X className="w-4 h-4" />
            </button>
        </div>
    )
}

export default function DashboardPage() {
    const navigate = useNavigate()
    const [search, setSearch] = useState('')
    const [filterStage, setFilterStage] = useState<string>('')
    const [filterRisk, setFilterRisk] = useState<string>('')
    const [toasts, setToasts] = useState<Claim[]>([])
    const [lastFeedCheck, setLastFeedCheck] = useState<number>(0)
    const [showArchitecture, setShowArchitecture] = useState(false)

    // Fetch claims
    const { data: claims, refetch: refetchClaims } = useQuery({
        queryKey: ['claims', filterStage, filterRisk],
        queryFn: () => api.getClaims(filterStage || undefined, filterRisk || undefined),
        refetchInterval: 15000,
    })

    // Fetch stats
    const { data: stats } = useQuery({
        queryKey: ['claims-stats'],
        queryFn: () => api.getClaimsStats(),
        refetchInterval: 20000,
    })

    // Fetch feed for notifications
    const { data: feed } = useQuery({
        queryKey: ['claims-feed'],
        queryFn: () => api.getClaimsFeed(2),
        refetchInterval: 30000,
    })

    // Show toast for new claims
    useEffect(() => {
        if (feed && feed.claims.length > 0 && lastFeedCheck > 0) {
            const newClaims = feed.claims.filter(c => {
                const created = new Date(c.created_at || '').getTime()
                return created > lastFeedCheck
            })
            if (newClaims.length > 0) {
                setToasts(prev => [...prev, ...newClaims.slice(0, 2)])
            }
        }
        if (feed) {
            setLastFeedCheck(Date.now())
        }
    }, [feed])

    const removeToast = useCallback((idx: number) => {
        setToasts(prev => prev.filter((_, i) => i !== idx))
    }, [])

    // Filter claims by search
    const filteredClaims = (claims || []).filter(c => {
        if (!search) return true
        const s = search.toLowerCase()
        return c.claim_id.toLowerCase().includes(s)
            || c.claimant_name.toLowerCase().includes(s)
            || (c.incident_type || '').toLowerCase().includes(s)
    })

    const formatAmount = (n: number) => '$' + n.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 })
    const formatTime = (iso: string) => {
        const d = new Date(iso)
        const now = new Date()
        const diff = now.getTime() - d.getTime()
        const hours = Math.floor(diff / 3600000)
        if (hours < 1) return 'Just now'
        if (hours < 24) return `${hours}h ago`
        const days = Math.floor(hours / 24)
        return `${days}d ago`
    }

    return (
        <div className="max-w-[1400px] mx-auto animate-fade-in">
            {/* Toast notifications */}
            <div className="fixed top-4 right-4 z-50 space-y-2">
                {toasts.map((t, i) => (
                    <Toast key={t.claim_id + i} claim={t} onClose={() => removeToast(i)} />
                ))}
            </div>

            {/* Page Header */}
            <header className="mb-6">
                <div className="flex items-center justify-between">
                    <div>
                        <h1 className="text-2xl font-bold text-white flex items-center gap-3">
                            <Shield className="w-7 h-7 text-primary-400" />
                            Claims Operations Dashboard
                            <button
                                onClick={() => setShowArchitecture(true)}
                                className="text-xs font-medium px-2.5 py-1 rounded-full bg-gradient-to-r from-primary-500/15 to-purple-500/15 border border-primary-500/25 hover:border-primary-400/50 hover:from-primary-500/25 hover:to-purple-500/25 transition-all cursor-pointer group"
                            >
                                <span className="bg-gradient-to-r from-primary-400 to-purple-400 bg-clip-text text-transparent group-hover:text-primary-300">Powered by FD PrediX</span>
                            </button>
                        </h1>
                        <p className="text-dark-400 text-sm mt-1">
                            Real-time AI-powered risk monitoring for insurance claims
                        </p>
                    </div>
                    <div className="flex items-center gap-3">
                        <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/20">
                            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
                            <span className="text-xs font-medium text-emerald-400">Live</span>
                        </div>
                        <button
                            onClick={() => refetchClaims()}
                            className="p-2 rounded-lg bg-dark-700/50 hover:bg-dark-600/50 text-dark-400 hover:text-white transition-colors"
                        >
                            <RefreshCw className="w-4 h-4" />
                        </button>
                    </div>
                </div>
            </header>

            {/* KPI Cards */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
                <KpiCard
                    icon={<Activity className="w-5 h-5" />}
                    label="Active P&C Claims"
                    value={stats?.total_claims || 0}
                    color="primary"
                />
                <KpiCard
                    icon={<AlertTriangle className="w-5 h-5" />}
                    label="High Risk"
                    value={stats?.high_risk_claims || 0}
                    color="red"
                    subtitle={stats ? `${Math.round((stats.high_risk_claims / Math.max(stats.total_claims, 1)) * 100)}% of total` : ''}
                />
                <KpiCard
                    icon={<DollarSign className="w-5 h-5" />}
                    label="Total Value"
                    value={formatAmount(stats?.total_claim_amount || 0)}
                    color="green"
                    isString
                />
                <KpiCard
                    icon={<TrendingUp className="w-5 h-5" />}
                    label="Avg Risk Score"
                    value={`${Math.round(stats?.avg_risk_score || 0)}%`}
                    color="yellow"
                    isString
                />
            </div>

            {/* Business Context Banner */}
            <div className="glass-card mb-6 py-3 px-5 bg-gradient-to-r from-primary-900/30 to-purple-900/20 border-primary-500/20">
                <div className="flex items-center gap-3">
                    <Zap className="w-5 h-5 text-primary-400 flex-shrink-0" />
                    <p className="text-sm text-dark-300">
                        <span className="text-primary-400 font-semibold">FD PrediX</span> analyzes claim patterns in real-time to predict
                        <span className="text-yellow-400 font-medium"> risk of claim failure </span>
                        before human review — enabling early fraud detection, workload reduction, and faster genuine claim processing.
                    </p>
                </div>
            </div>

            {/* Filters & Search */}
            <div className="glass-card mb-4 py-3 px-4">
                <div className="flex flex-wrap items-center gap-3">
                    <div className="flex items-center gap-2 flex-1 min-w-[200px] bg-dark-800 rounded-lg px-3 py-2 border border-dark-600">
                        <Search className="w-4 h-4 text-dark-400" />
                        <input
                            type="text"
                            placeholder="Search by claim ID, name, or incident type..."
                            value={search}
                            onChange={e => setSearch(e.target.value)}
                            className="bg-transparent border-none outline-none text-sm text-white placeholder-dark-500 w-full"
                        />
                    </div>
                    <div className="flex items-center gap-2">
                        <Filter className="w-4 h-4 text-dark-400" />
                        <select
                            value={filterStage}
                            onChange={e => setFilterStage(e.target.value)}
                            className="bg-dark-800 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white"
                        >
                            <option value="">All Stages</option>
                            {STAGE_NAMES.map(s => (
                                <option key={s} value={s}>{s}</option>
                            ))}
                        </select>
                        <select
                            value={filterRisk}
                            onChange={e => setFilterRisk(e.target.value)}
                            className="bg-dark-800 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white"
                        >
                            <option value="">All Risk Levels</option>
                            <option value="CRITICAL">Critical</option>
                            <option value="HIGH">High</option>
                            <option value="MEDIUM">Medium</option>
                            <option value="LOW">Low</option>
                        </select>
                    </div>
                </div>
            </div>

            {/* Claims Table */}
            <div className="glass-card p-0 overflow-hidden">
                <div className="overflow-x-auto">
                    <table className="w-full">
                        <thead>
                            <tr className="border-b border-dark-700/50">
                                <th className="text-left px-4 py-3 text-xs font-medium text-dark-400 uppercase tracking-wider">Claim ID</th>
                                <th className="text-left px-4 py-3 text-xs font-medium text-dark-400 uppercase tracking-wider">Claimant</th>
                                <th className="text-left px-4 py-3 text-xs font-medium text-dark-400 uppercase tracking-wider">Incident</th>
                                <th className="text-right px-4 py-3 text-xs font-medium text-dark-400 uppercase tracking-wider">Amount</th>
                                <th className="text-left px-4 py-3 text-xs font-medium text-dark-400 uppercase tracking-wider">Current Stage</th>
                                <th className="text-left px-4 py-3 text-xs font-medium text-dark-400 uppercase tracking-wider" style={{ minWidth: 140 }}>AI Risk Score</th>
                                <th className="text-left px-4 py-3 text-xs font-medium text-dark-400 uppercase tracking-wider">Outcome</th>
                                <th className="text-left px-4 py-3 text-xs font-medium text-dark-400 uppercase tracking-wider">Submitted</th>
                                <th className="text-left px-4 py-3 text-xs font-medium text-dark-400 uppercase tracking-wider"></th>
                            </tr>
                        </thead>
                        <tbody>
                            {filteredClaims.map(claim => (
                                <tr
                                    key={claim.claim_id}
                                    onClick={() => navigate(`/claim/${encodeURIComponent(claim.claim_id)}`)}
                                    className="border-b border-dark-800/50 hover:bg-dark-700/30 cursor-pointer transition-colors group"
                                >
                                    <td className="px-4 py-3">
                                        <span className="text-sm font-mono font-medium text-primary-400">
                                            {claim.claim_id}
                                        </span>
                                    </td>
                                    <td className="px-4 py-3">
                                        <div className="flex items-center gap-2">
                                            <div className="w-7 h-7 rounded-full bg-gradient-to-br from-primary-500 to-purple-500 flex items-center justify-center text-xs font-bold text-white">
                                                {claim.claimant_name.split(' ').map(n => n[0]).join('')}
                                            </div>
                                            <span className="text-sm text-white">{claim.claimant_name}</span>
                                        </div>
                                    </td>
                                    <td className="px-4 py-3 text-sm text-dark-300">{claim.incident_type || 'P&C'}</td>
                                    <td className="px-4 py-3 text-sm text-white font-medium text-right">
                                        {formatAmount(claim.amount)}
                                    </td>
                                    <td className="px-4 py-3">
                                        <StageBadge stageNumber={claim.current_stage_number || 1} />
                                    </td>
                                    <td className="px-4 py-3">
                                        <div className="flex items-center gap-2">
                                            <RiskMeter score={claim.overall_risk_score} level={claim.risk_level} />
                                            <RiskBadge level={claim.risk_level} />
                                        </div>
                                    </td>
                                    <td className="px-4 py-3">
                                        <span className={`text-sm font-medium ${claim.predicted_outcome === 'Approval' ? 'text-emerald-400' : 'text-red-400'}`}>
                                            {claim.predicted_outcome}
                                        </span>
                                    </td>
                                    <td className="px-4 py-3 text-xs text-dark-400">
                                        {formatTime(claim.submitted_at)}
                                    </td>
                                    <td className="px-4 py-3">
                                        <ChevronRight className="w-4 h-4 text-dark-500 group-hover:text-primary-400 transition-colors" />
                                    </td>
                                </tr>
                            ))}
                            {filteredClaims.length === 0 && (
                                <tr>
                                    <td colSpan={9} className="px-4 py-12 text-center text-dark-400">
                                        No claims found matching your filters
                                    </td>
                                </tr>
                            )}
                        </tbody>
                    </table>
                </div>
            </div>

            {/* Stage Distribution - mini */}
            {stats && Object.keys(stats.stage_distribution || {}).length > 0 && (
                <div className="glass-card mt-4 py-3 px-4">
                    <div className="flex items-center gap-6 overflow-x-auto">
                        <span className="text-xs text-dark-400 font-medium flex-shrink-0">Stage Distribution:</span>
                        {Object.entries(stats.stage_distribution).map(([stage, count]) => {
                            // Shorten stage names for display
                            const short = stage.length > 20 ? stage.substring(0, 18) + '…' : stage
                            return (
                                <div key={stage} className="flex items-center gap-2 flex-shrink-0" title={stage}>
                                    <span className="text-xs text-dark-300 font-medium">{short}</span>
                                    <span className="text-xs text-dark-400 font-mono bg-dark-700/50 px-1.5 py-0.5 rounded">{count}</span>
                                </div>
                            )
                        })}
                    </div>
                </div>
            )}

            <ArchitectureModal isOpen={showArchitecture} onClose={() => setShowArchitecture(false)} />
        </div>
    )
}

// KPI Card component
function KpiCard({ icon, label, value, color, subtitle, isString }: {
    icon: React.ReactNode
    label: string
    value: string | number
    color: string
    subtitle?: string
    isString?: boolean
}) {
    const colors: Record<string, { bg: string; text: string; border: string }> = {
        primary: { bg: 'from-primary-900/40 to-primary-800/20', text: 'text-primary-400', border: 'border-primary-500/20' },
        red: { bg: 'from-red-900/40 to-red-800/20', text: 'text-red-400', border: 'border-red-500/20' },
        green: { bg: 'from-emerald-900/40 to-emerald-800/20', text: 'text-emerald-400', border: 'border-emerald-500/20' },
        yellow: { bg: 'from-yellow-900/40 to-yellow-800/20', text: 'text-yellow-400', border: 'border-yellow-500/20' },
    }
    const c = colors[color] || colors.primary
    return (
        <div className={`glass-card bg-gradient-to-br ${c.bg} ${c.border} card-hover`}>
            <div className={`flex items-center gap-2 ${c.text} mb-2`}>
                {icon}
                <span className="text-xs font-medium text-dark-400">{label}</span>
            </div>
            <p className={`text-2xl font-bold ${c.text}`}>
                {isString ? value : (value as number).toLocaleString()}
            </p>
            {subtitle && <p className="text-xs text-dark-500 mt-1">{subtitle}</p>}
        </div>
    )
}
