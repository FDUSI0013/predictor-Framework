import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
    ArrowLeft, Shield, AlertTriangle, Clock, Target,
    Zap, CheckCircle, XCircle, User, FileText,
    TrendingUp, Activity
} from 'lucide-react'
import { api } from '../api/client'

function RiskGauge({ score, level }: { score: number; level: string }) {
    const pct = Math.round(score * 100)
    const color = level === 'CRITICAL' ? '#ef4444'
        : level === 'HIGH' ? '#f97316'
            : level === 'MEDIUM' ? '#eab308'
                : '#22c55e'
    const circumference = 2 * Math.PI * 54
    const offset = circumference - (pct / 100) * circumference

    return (
        <div className="relative w-36 h-36 mx-auto">
            <svg className="w-full h-full -rotate-90" viewBox="0 0 120 120">
                <circle cx="60" cy="60" r="54" fill="none" stroke="rgba(71,85,105,0.3)" strokeWidth="10" />
                <circle
                    cx="60" cy="60" r="54" fill="none"
                    stroke={color} strokeWidth="10"
                    strokeDasharray={circumference}
                    strokeDashoffset={offset}
                    strokeLinecap="round"
                    className="transition-all duration-1000"
                />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
                <span className="text-3xl font-bold text-white">{pct}</span>
                <span className="text-xs text-dark-400">Risk Score</span>
            </div>
        </div>
    )
}

function StatusBadge({ status }: { status: string }) {
    const config: Record<string, { bg: string; text: string }> = {
        'Submitted': { bg: 'bg-blue-500/15', text: 'text-blue-400' },
        'Under Review': { bg: 'bg-yellow-500/15', text: 'text-yellow-400' },
        'Under Investigation': { bg: 'bg-red-500/15', text: 'text-red-400' },
        'Investigation Active': { bg: 'bg-red-600/15', text: 'text-red-500' },
        'Approved': { bg: 'bg-emerald-500/15', text: 'text-emerald-400' },
        'Rejected': { bg: 'bg-red-700/15', text: 'text-red-500' },
        'Payment Processing': { bg: 'bg-green-500/15', text: 'text-green-400' },
        'Closed': { bg: 'bg-gray-500/15', text: 'text-gray-400' },
    }
    const c = config[status] || { bg: 'bg-dark-700', text: 'text-dark-300' }
    return (
        <span className={`px-3 py-1 rounded-full text-sm font-medium ${c.bg} ${c.text}`}>
            {status}
        </span>
    )
}

function RiskLevelBadge({ level }: { level: string }) {
    const config: Record<string, string> = {
        'CRITICAL': 'bg-red-500 text-white',
        'HIGH': 'bg-orange-500 text-white',
        'MEDIUM': 'bg-yellow-500 text-dark-900',
        'LOW': 'bg-green-500 text-white',
    }
    return (
        <span className={`px-3 py-1 rounded-full text-sm font-bold ${config[level] || 'bg-dark-500'}`}>
            {level} RISK
        </span>
    )
}

// Activity status mapping for timeline icons
const TIMELINE_CONFIG: Record<string, { icon: typeof Shield; color: string }> = {
    'Submit_Claim': { icon: FileText, color: 'text-blue-400 bg-blue-500/20' },
    'Initial_Review': { icon: Activity, color: 'text-yellow-400 bg-yellow-500/20' },
    'Request_Documents': { icon: FileText, color: 'text-orange-400 bg-orange-500/20' },
    'Receive_Documents': { icon: CheckCircle, color: 'text-teal-400 bg-teal-500/20' },
    'Detailed_Review': { icon: Target, color: 'text-indigo-400 bg-indigo-500/20' },
    'Fast_Track_Approval': { icon: Zap, color: 'text-cyan-400 bg-cyan-500/20' },
    'Escalate': { icon: AlertTriangle, color: 'text-orange-500 bg-orange-600/20' },
    'Senior_Review': { icon: User, color: 'text-purple-400 bg-purple-500/20' },
    'Flag_For_Investigation': { icon: AlertTriangle, color: 'text-red-400 bg-red-500/20' },
    'Investigate': { icon: Shield, color: 'text-red-500 bg-red-600/20' },
    'Complete_Investigation': { icon: CheckCircle, color: 'text-amber-400 bg-amber-500/20' },
    'Approve_Claim': { icon: CheckCircle, color: 'text-emerald-400 bg-emerald-500/20' },
    'Reject_Claim': { icon: XCircle, color: 'text-red-500 bg-red-600/20' },
    'Send_Rejection_Notice': { icon: FileText, color: 'text-red-600 bg-red-700/20' },
    'Process_Payment': { icon: TrendingUp, color: 'text-green-400 bg-green-500/20' },
    'Close_Case': { icon: CheckCircle, color: 'text-gray-400 bg-gray-500/20' },
}

export default function ClaimDetailPage() {
    const { claimId } = useParams<{ claimId: string }>()
    const navigate = useNavigate()

    const { data: claim, isLoading, error } = useQuery({
        queryKey: ['claim', claimId],
        queryFn: () => api.getClaim(claimId!),
        enabled: !!claimId,
    })

    if (isLoading) {
        return (
            <div className="flex items-center justify-center h-[60vh]">
                <div className="w-8 h-8 border-2 border-primary-400 border-t-transparent rounded-full animate-spin" />
            </div>
        )
    }

    if (error || !claim) {
        return (
            <div className="max-w-4xl mx-auto text-center py-20">
                <p className="text-red-400 text-lg">Claim not found</p>
                <button onClick={() => navigate('/')} className="btn-primary mt-4">
                    <ArrowLeft className="w-4 h-4" /> Back to Dashboard
                </button>
            </div>
        )
    }

    const formatAmount = (n: number) => '$' + n.toLocaleString('en-US', { minimumFractionDigits: 2 })
    const formatDate = (iso: string) => new Date(iso).toLocaleString('en-US', {
        month: 'short', day: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit'
    })

    const humanize = (s: string) => s.replace(/_/g, ' ')

    return (
        <div className="max-w-6xl mx-auto animate-fade-in">
            {/* Back button */}
            <button
                onClick={() => navigate('/')}
                className="flex items-center gap-2 text-dark-400 hover:text-white mb-4 transition-colors"
            >
                <ArrowLeft className="w-4 h-4" />
                <span className="text-sm">Back to Dashboard</span>
            </button>

            {/* Header */}
            <div className="glass-card mb-6">
                <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                    <div>
                        <div className="flex items-center gap-3 mb-2">
                            <h1 className="text-2xl font-bold text-white font-mono">{claim.claim_id}</h1>
                            <StatusBadge status={claim.current_status} />
                            <RiskLevelBadge level={claim.risk_level} />
                        </div>
                        <div className="flex flex-wrap items-center gap-4 text-sm text-dark-400">
                            <span className="flex items-center gap-1.5">
                                <User className="w-4 h-4" />
                                {claim.claimant_name}
                            </span>
                            <span>•</span>
                            <span>{claim.claim_type}</span>
                            <span>•</span>
                            <span className="text-white font-medium">{formatAmount(claim.amount)}</span>
                            <span>•</span>
                            <span className="flex items-center gap-1.5">
                                <Clock className="w-4 h-4" />
                                {formatDate(claim.submitted_at)}
                            </span>
                        </div>
                    </div>
                    <div className="text-sm text-dark-400">
                        Assigned to: <span className="text-white font-medium">{claim.assigned_agent}</span>
                    </div>
                </div>
            </div>

            {/* Main grid */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Left column - Risk Analysis */}
                <div className="space-y-6">
                    {/* Risk Gauge */}
                    <div className="glass-card text-center">
                        <h3 className="text-sm font-medium text-dark-400 mb-4">AI Risk Assessment</h3>
                        <RiskGauge score={claim.risk_score} level={claim.risk_level} />
                        <div className="mt-4">
                            <RiskLevelBadge level={claim.risk_level} />
                        </div>
                    </div>

                    {/* Predicted Outcome */}
                    <div className="glass-card">
                        <h3 className="text-sm font-medium text-dark-400 mb-3 flex items-center gap-2">
                            <Target className="w-4 h-4" />
                            Predicted Outcome
                        </h3>
                        <div className="flex items-center justify-between">
                            <span className={`text-xl font-bold ${claim.predicted_outcome === 'Approval' ? 'text-emerald-400' : 'text-red-400'}`}>
                                {claim.predicted_outcome}
                            </span>
                            <span className="text-lg font-mono text-dark-300">
                                {Math.round(claim.outcome_probability * 100)}%
                            </span>
                        </div>
                        <div className="mt-2 h-2 bg-dark-700 rounded-full overflow-hidden">
                            <div
                                className="h-full rounded-full transition-all duration-700"
                                style={{
                                    width: `${claim.outcome_probability * 100}%`,
                                    background: claim.predicted_outcome === 'Approval' ? '#22c55e' : '#ef4444'
                                }}
                            />
                        </div>
                        <p className="text-xs text-dark-500 mt-2">
                            Probability of {claim.predicted_outcome.toLowerCase()}
                        </p>
                    </div>
                </div>

                {/* Center column - Risk Factors & Timeline */}
                <div className="space-y-6">
                    {/* Risk Factors */}
                    <div className="glass-card border-yellow-500/20">
                        <h3 className="text-sm font-medium text-yellow-400 mb-3 flex items-center gap-2">
                            <AlertTriangle className="w-4 h-4" />
                            Risk Factors Identified
                        </h3>
                        <div className="space-y-2">
                            {claim.risk_factors.map((factor: string, i: number) => (
                                <div key={i} className="flex items-start gap-2 p-2 bg-dark-800/50 rounded-lg">
                                    <span className="text-yellow-500 mt-0.5">⚠</span>
                                    <p className="text-sm text-dark-300">{factor}</p>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Process Timeline */}
                    <div className="glass-card">
                        <h3 className="text-sm font-medium text-dark-400 mb-4 flex items-center gap-2">
                            <Activity className="w-4 h-4" />
                            Claim Journey
                        </h3>
                        <div className="space-y-0">
                            {claim.events.map((event: { activity: string; timestamp: string; resource?: string }, i: number) => {
                                const isLast = i === claim.events.length - 1
                                const cfg = TIMELINE_CONFIG[event.activity] || { icon: Activity, color: 'text-dark-400 bg-dark-700' }
                                const Icon = cfg.icon
                                return (
                                    <div key={i} className="flex items-start gap-3">
                                        <div className="flex flex-col items-center">
                                            <div className={`w-8 h-8 rounded-full flex items-center justify-center ${cfg.color} ${isLast ? 'ring-2 ring-primary-400/50' : ''}`}>
                                                <Icon className="w-4 h-4" />
                                            </div>
                                            {!isLast && <div className="w-0.5 h-6 bg-dark-700" />}
                                        </div>
                                        <div className="pb-4">
                                            <p className={`text-sm font-medium ${isLast ? 'text-white' : 'text-dark-300'}`}>
                                                {humanize(event.activity)}
                                            </p>
                                            <p className="text-xs text-dark-500">
                                                {formatDate(event.timestamp)}
                                                {event.resource && ` • ${event.resource}`}
                                            </p>
                                        </div>
                                    </div>
                                )
                            })}
                        </div>
                    </div>
                </div>

                {/* Right column - AI Recommendations */}
                <div className="space-y-6">
                    <div className="glass-card bg-gradient-to-br from-purple-900/20 to-primary-900/20 border-purple-500/20">
                        <h3 className="text-sm font-medium text-purple-400 mb-4 flex items-center gap-2">
                            <Zap className="w-4 h-4" />
                            AI Recommendations
                            <span className="text-xs bg-purple-500/20 px-2 py-0.5 rounded-full ml-auto">Powered by Fulcrum AI</span>
                        </h3>
                        <div className="space-y-3">
                            {claim.ai_recommendations.map((rec: string, i: number) => (
                                <div key={i} className="flex items-start gap-3 p-3 bg-dark-800/50 rounded-lg border border-purple-500/10">
                                    <div className="w-6 h-6 rounded-full bg-purple-500/30 flex items-center justify-center flex-shrink-0 text-purple-400 text-xs font-bold">
                                        {i + 1}
                                    </div>
                                    <p className="text-sm text-dark-200">{rec}</p>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Feature Importance (simplified) */}
                    <div className="glass-card">
                        <h3 className="text-sm font-medium text-dark-400 mb-3">Contributing Factors</h3>
                        <div className="space-y-3">
                            {[
                                { name: 'Claim Amount', value: claim.amount > 50000 ? 0.8 : claim.amount > 20000 ? 0.5 : 0.3 },
                                { name: 'Process Stage', value: claim.events.length > 5 ? 0.7 : 0.4 },
                                { name: 'Investigation Flag', value: claim.current_activity.includes('Investig') ? 0.9 : 0.2 },
                                { name: 'Document Completeness', value: claim.events.some((e: { activity: string }) => e.activity === 'Receive_Documents') ? 0.3 : 0.6 },
                                { name: 'Escalation History', value: claim.events.some((e: { activity: string }) => e.activity === 'Escalate') ? 0.75 : 0.15 },
                            ].sort((a, b) => b.value - a.value).map(f => (
                                <div key={f.name}>
                                    <div className="flex justify-between text-xs mb-1">
                                        <span className="text-dark-300">{f.name}</span>
                                        <span className="text-dark-400">{Math.round(f.value * 100)}%</span>
                                    </div>
                                    <div className="h-1.5 bg-dark-700 rounded-full overflow-hidden">
                                        <div
                                            className="h-full rounded-full bg-gradient-to-r from-primary-500 to-purple-500 transition-all duration-700"
                                            style={{ width: `${f.value * 100}%` }}
                                        />
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}
