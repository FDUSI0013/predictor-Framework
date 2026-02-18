import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
    ArrowLeft, Shield, AlertTriangle, CheckCircle2, Clock,
    Zap, TrendingUp, FileWarning, Search as SearchIcon,
    ShieldAlert, AlertCircle, Lightbulb, BarChart3,
    ChevronDown, ChevronUp, Eye, List, User, MapPin, Hash
} from 'lucide-react'
import { api, Claim, StageAnalysis } from '../api/client'

// ─── Color helpers ─────────────────────────────────────────────────
function riskColor(prob: number): string {
    if (prob >= 70) return '#ef4444'   // red
    if (prob >= 50) return '#f97316'   // orange
    if (prob >= 30) return '#eab308'   // yellow
    return '#22c55e'                    // green
}

function riskBg(prob: number): string {
    if (prob >= 70) return 'from-red-500/20 to-red-900/10 border-red-500/30'
    if (prob >= 50) return 'from-orange-500/20 to-orange-900/10 border-orange-500/30'
    if (prob >= 30) return 'from-yellow-500/20 to-yellow-900/10 border-yellow-500/30'
    return 'from-green-500/20 to-green-900/10 border-green-500/30'
}

function riskLabel(prob: number): string {
    if (prob >= 70) return 'CRITICAL'
    if (prob >= 50) return 'HIGH'
    if (prob >= 30) return 'MEDIUM'
    return 'LOW'
}

// ─── Main Component ─────────────────────────────────────────────────
export default function ClaimDetailPage() {
    const { claimId } = useParams<{ claimId: string }>()
    const navigate = useNavigate()
    const [selectedStage, setSelectedStage] = useState<number | null>(null)
    const [viewMode, setViewMode] = useState<'detail' | 'overview'>('detail')

    const { data: claim, isLoading, error } = useQuery({
        queryKey: ['claim', claimId],
        queryFn: () => api.getClaim(claimId!),
        enabled: !!claimId,
    })

    if (isLoading) {
        return (
            <div className="flex items-center justify-center min-h-[60vh]">
                <div className="text-center">
                    <div className="w-12 h-12 rounded-full border-2 border-primary-400 border-t-transparent animate-spin mx-auto mb-4" />
                    <p className="text-dark-400">Loading claim analysis...</p>
                </div>
            </div>
        )
    }

    if (error || !claim) {
        return (
            <div className="flex items-center justify-center min-h-[60vh]">
                <div className="text-center glass-card p-8">
                    <AlertTriangle className="w-12 h-12 text-red-400 mx-auto mb-4" />
                    <p className="text-white text-lg font-medium">Claim not found</p>
                    <button onClick={() => navigate('/')} className="mt-4 text-primary-400 hover:underline text-sm">
                        Back to Dashboard
                    </button>
                </div>
            </div>
        )
    }

    const stages = claim.stage_analyses || []
    const currentStageNum = claim.current_stage_number || 1
    const activeStage = selectedStage !== null ? stages[selectedStage - 1] : null

    const overallColor = riskColor(claim.overall_risk_score)

    return (
        <div className="max-w-[1500px] mx-auto animate-fade-in">
            {/* ─── Back + Header ──────────────────────────────────────── */}
            <button
                onClick={() => navigate('/')}
                className="flex items-center gap-2 text-dark-400 hover:text-white transition-colors mb-4 text-sm"
            >
                <ArrowLeft className="w-4 h-4" /> Back to Dashboard
            </button>

            <div className="glass-card mb-5">
                <div className="flex flex-wrap items-start justify-between gap-4">
                    {/* Left: claim info */}
                    <div className="flex items-start gap-4">
                        <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-primary-500 to-purple-600 flex items-center justify-center flex-shrink-0">
                            <Shield className="w-7 h-7 text-white" />
                        </div>
                        <div>
                            <div className="flex items-center gap-3 mb-1">
                                <h1 className="text-xl font-bold text-white font-mono">{claim.claim_id}</h1>
                                <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold border ${claim.risk_level === 'CRITICAL' ? 'bg-red-500/20 text-red-400 border-red-500/30' :
                                    claim.risk_level === 'HIGH' ? 'bg-orange-500/20 text-orange-400 border-orange-500/30' :
                                        claim.risk_level === 'MEDIUM' ? 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30' :
                                            'bg-green-500/20 text-green-400 border-green-500/30'
                                    }`}>
                                    {claim.risk_level}
                                </span>
                            </div>
                            <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-dark-300">
                                <span className="flex items-center gap-1.5"><User className="w-3.5 h-3.5 text-dark-500" />{claim.claimant_name}</span>
                                <span className="flex items-center gap-1.5"><MapPin className="w-3.5 h-3.5 text-dark-500" />{claim.incident_type || 'P&C'}</span>
                                <span className="flex items-center gap-1.5"><Hash className="w-3.5 h-3.5 text-dark-500" />{claim.policy_number || 'N/A'}</span>
                                <span className="text-primary-400 font-semibold">${claim.amount.toLocaleString()}</span>
                            </div>
                            <div className="flex items-center gap-3 mt-2 text-xs text-dark-400">
                                <span>Stage {currentStageNum}/15 — {claim.current_stage}</span>
                                <span>•</span>
                                <span>Predicted: <span className={claim.predicted_outcome === 'Approval' ? 'text-emerald-400' : 'text-red-400'}>{claim.predicted_outcome}</span></span>
                            </div>
                        </div>
                    </div>

                    {/* Right: overall risk gauge */}
                    <div className="text-center flex-shrink-0">
                        <div className="relative w-24 h-24">
                            <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90">
                                <circle cx="50" cy="50" r="42" fill="none" stroke="rgba(255,255,255,0.05)" strokeWidth="8" />
                                <circle
                                    cx="50" cy="50" r="42" fill="none"
                                    stroke={overallColor}
                                    strokeWidth="8"
                                    strokeDasharray={`${claim.overall_risk_score * 2.64} 264`}
                                    strokeLinecap="round"
                                    className="transition-all duration-700"
                                />
                            </svg>
                            <div className="absolute inset-0 flex flex-col items-center justify-center">
                                <span className="text-2xl font-bold" style={{ color: overallColor }}>
                                    {Math.round(claim.overall_risk_score)}
                                </span>
                                <span className="text-[9px] text-dark-400 uppercase tracking-wider">Risk</span>
                            </div>
                        </div>
                        <div className="flex items-center gap-1 justify-center mt-1">
                            <Zap className="w-3 h-3 text-primary-400" />
                            <span className="text-[10px] text-dark-500">FD PrediX</span>
                        </div>
                    </div>
                </div>
            </div>

            {/* ─── 15-Stage Pipeline ─────────────────────────────────── */}
            <div className="glass-card mb-5 pb-4 pt-3 px-3">
                <div className="flex items-center justify-between mb-3 px-2">
                    <h2 className="text-sm font-semibold text-dark-300 uppercase tracking-wider flex items-center gap-2">
                        <BarChart3 className="w-4 h-4 text-primary-400" />
                        15-Stage Claim Verification Lifecycle
                    </h2>
                    <div className="flex items-center gap-2">
                        <button
                            onClick={() => setViewMode('detail')}
                            className={`px-3 py-1 rounded-lg text-xs font-medium transition-colors ${viewMode === 'detail' ? 'bg-primary-500/20 text-primary-400 border border-primary-500/30' : 'text-dark-400 hover:text-white'
                                }`}
                        >
                            <Eye className="w-3 h-3 inline mr-1" />Stage Detail
                        </button>
                        <button
                            onClick={() => setViewMode('overview')}
                            className={`px-3 py-1 rounded-lg text-xs font-medium transition-colors ${viewMode === 'overview' ? 'bg-primary-500/20 text-primary-400 border border-primary-500/30' : 'text-dark-400 hover:text-white'
                                }`}
                        >
                            <List className="w-3 h-3 inline mr-1" />Overview
                        </button>
                    </div>
                </div>

                {/* Pipeline visual */}
                <div className="overflow-x-auto pb-2">
                    <div className="flex items-center gap-0 min-w-[900px] px-2">
                        {stages.map((stage, idx) => {
                            const stageNum = idx + 1
                            const isCompleted = stage.stage_status === 'completed'
                            const isCurrent = stage.stage_status === 'current'
                            const isSelected = selectedStage === stageNum
                            const color = riskColor(stage.failure_probability)
                            const size = isCurrent ? 'w-11 h-11' : 'w-9 h-9'

                            return (
                                <div key={stageNum} className="flex items-center flex-1 min-w-0">
                                    {/* Stage node */}
                                    <div className="flex flex-col items-center relative group">
                                        <button
                                            onClick={() => {
                                                setSelectedStage(isSelected ? null : stageNum)
                                                setViewMode('detail')
                                            }}
                                            className={`
                                                ${size} rounded-full flex items-center justify-center text-xs font-bold
                                                transition-all duration-300 cursor-pointer relative z-10
                                                ${isSelected ? 'ring-2 ring-offset-2 ring-offset-dark-900 scale-110' : ''}
                                                ${isCurrent ? 'ring-2 ring-offset-1 ring-offset-dark-900 animate-pulse-soft' : ''}
                                            `}
                                            style={{
                                                background: isCompleted || isCurrent
                                                    ? `linear-gradient(135deg, ${color}, ${color}dd)`
                                                    : 'rgba(255,255,255,0.05)',
                                                border: `2px solid ${isCompleted || isCurrent ? color : 'rgba(255,255,255,0.1)'}`,
                                                color: isCompleted || isCurrent ? 'white' : color,
                                                boxShadow: isSelected ? `0 0 20px ${color}40` : isCurrent ? `0 0 12px ${color}30` : 'none',
                                            }}
                                            title={`Stage ${stageNum}: ${stage.stage_name} — ${stage.failure_probability}% failure risk`}
                                        >
                                            {isCompleted ? (
                                                <CheckCircle2 className="w-4 h-4" />
                                            ) : (
                                                stageNum
                                            )}
                                        </button>
                                        {/* Stage label */}
                                        <span className={`text-[9px] mt-1.5 text-center leading-tight max-w-[70px] ${isCurrent ? 'text-white font-semibold' : isSelected ? 'text-dark-200' : 'text-dark-500'
                                            }`}>
                                            {stage.stage_short}
                                        </span>
                                        {/* Risk score below */}
                                        <span className="text-[9px] font-mono font-bold mt-0.5" style={{ color }}>
                                            {Math.round(stage.failure_probability)}%
                                        </span>
                                    </div>
                                    {/* Connector line */}
                                    {idx < stages.length - 1 && (
                                        <div className="flex-1 h-0.5 mx-0.5 rounded-full" style={{
                                            background: stageNum < currentStageNum
                                                ? `linear-gradient(90deg, ${riskColor(stage.failure_probability)}, ${riskColor(stages[idx + 1].failure_probability)})`
                                                : 'rgba(255,255,255,0.06)',
                                        }} />
                                    )}
                                </div>
                            )
                        })}
                    </div>
                </div>

                {/* Legend */}
                <div className="flex items-center gap-4 px-2 mt-2">
                    <div className="flex items-center gap-1.5 text-[10px] text-dark-500">
                        <div className="w-3 h-3 rounded-full bg-emerald-500" /> Low Risk (0-30%)
                    </div>
                    <div className="flex items-center gap-1.5 text-[10px] text-dark-500">
                        <div className="w-3 h-3 rounded-full bg-yellow-500" /> Medium (30-50%)
                    </div>
                    <div className="flex items-center gap-1.5 text-[10px] text-dark-500">
                        <div className="w-3 h-3 rounded-full bg-orange-500" /> High (50-70%)
                    </div>
                    <div className="flex items-center gap-1.5 text-[10px] text-dark-500">
                        <div className="w-3 h-3 rounded-full bg-red-500" /> Critical (70%+)
                    </div>
                </div>
            </div>

            {/* ─── Content Area ───────────────────────────────────────── */}
            {viewMode === 'overview' ? (
                <OverviewMode stages={stages} overallRisk={claim.overall_risk_score} onSelectStage={(n) => { setSelectedStage(n); setViewMode('detail') }} />
            ) : activeStage ? (
                <StageDetailPanel stage={activeStage} onClose={() => setSelectedStage(null)} />
            ) : (
                <DefaultView claim={claim} stages={stages} />
            )}
        </div>
    )
}


// ─── Overview Mode ──────────────────────────────────────────────────
function OverviewMode({ stages, overallRisk, onSelectStage }: {
    stages: StageAnalysis[]
    overallRisk: number
    onSelectStage: (n: number) => void
}) {
    return (
        <div className="space-y-4">
            {/* Overall score banner */}
            <div className={`glass-card bg-gradient-to-r ${riskBg(overallRisk)} p-5`}>
                <div className="flex items-center justify-between">
                    <div>
                        <p className="text-xs text-dark-400 uppercase tracking-wider mb-1">Overall Claim Risk Score</p>
                        <p className="text-4xl font-bold" style={{ color: riskColor(overallRisk) }}>
                            {Math.round(overallRisk)}<span className="text-lg text-dark-400">/100</span>
                        </p>
                    </div>
                    <div className="flex items-center gap-2">
                        <Zap className="w-5 h-5 text-primary-400" />
                        <span className="text-sm text-dark-300">FD PrediX AI Analysis</span>
                    </div>
                </div>
            </div>

            {/* All stages table */}
            <div className="glass-card p-0 overflow-hidden">
                <table className="w-full">
                    <thead>
                        <tr className="border-b border-dark-700/50">
                            <th className="text-left px-4 py-3 text-xs font-medium text-dark-400 uppercase tracking-wider">#</th>
                            <th className="text-left px-4 py-3 text-xs font-medium text-dark-400 uppercase tracking-wider">Stage Name</th>
                            <th className="text-left px-4 py-3 text-xs font-medium text-dark-400 uppercase tracking-wider">Status</th>
                            <th className="text-center px-4 py-3 text-xs font-medium text-dark-400 uppercase tracking-wider">Failure Risk</th>
                            <th className="text-center px-4 py-3 text-xs font-medium text-dark-400 uppercase tracking-wider">Confidence</th>
                            <th className="text-center px-4 py-3 text-xs font-medium text-dark-400 uppercase tracking-wider">Risk Level</th>
                            <th className="text-left px-4 py-3 text-xs font-medium text-dark-400 uppercase tracking-wider">Top Signal</th>
                            <th className="px-4 py-3"></th>
                        </tr>
                    </thead>
                    <tbody>
                        {stages.map((s) => {
                            const color = riskColor(s.failure_probability)
                            return (
                                <tr key={s.stage_number} className="border-b border-dark-800/50 hover:bg-dark-700/30 cursor-pointer transition-colors" onClick={() => onSelectStage(s.stage_number)}>
                                    <td className="px-4 py-2.5">
                                        <div className="w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold" style={{
                                            background: s.stage_status !== 'upcoming' ? color : 'transparent',
                                            border: `2px solid ${color}`,
                                            color: s.stage_status !== 'upcoming' ? 'white' : color,
                                        }}>
                                            {s.stage_status === 'completed' ? '✓' : s.stage_number}
                                        </div>
                                    </td>
                                    <td className="px-4 py-2.5 text-sm text-white font-medium">{s.stage_name}</td>
                                    <td className="px-4 py-2.5">
                                        <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${s.stage_status === 'completed' ? 'bg-emerald-500/15 text-emerald-400' :
                                            s.stage_status === 'current' ? 'bg-blue-500/15 text-blue-400' :
                                                'bg-dark-600/30 text-dark-400'
                                            }`}>
                                            {s.stage_status === 'completed' ? 'Completed' : s.stage_status === 'current' ? 'In Progress' : 'Upcoming'}
                                        </span>
                                    </td>
                                    <td className="px-4 py-2.5 text-center">
                                        <div className="flex items-center gap-2 justify-center">
                                            <div className="w-16 h-1.5 bg-dark-700 rounded-full overflow-hidden">
                                                <div className="h-full rounded-full" style={{ width: `${s.failure_probability}%`, background: color }} />
                                            </div>
                                            <span className="text-xs font-bold font-mono" style={{ color }}>{Math.round(s.failure_probability)}%</span>
                                        </div>
                                    </td>
                                    <td className="px-4 py-2.5 text-center text-xs text-dark-300">{s.confidence_score}%</td>
                                    <td className="px-4 py-2.5 text-center">
                                        <span className={`text-xs font-bold px-2 py-0.5 rounded border ${s.failure_probability >= 70 ? 'bg-red-500/20 text-red-400 border-red-500/30' :
                                            s.failure_probability >= 50 ? 'bg-orange-500/20 text-orange-400 border-orange-500/30' :
                                                s.failure_probability >= 30 ? 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30' :
                                                    'bg-green-500/20 text-green-400 border-green-500/30'
                                            }`}>
                                            {riskLabel(s.failure_probability)}
                                        </span>
                                    </td>
                                    <td className="px-4 py-2.5 text-xs text-dark-400 max-w-[200px] truncate">{s.risk_signals[0] || '—'}</td>
                                    <td className="px-4 py-2.5">
                                        <button className="text-primary-400 hover:text-primary-300 text-xs">View →</button>
                                    </td>
                                </tr>
                            )
                        })}
                    </tbody>
                </table>
            </div>
        </div>
    )
}


// ─── Stage Detail Panel ──────────────────────────────────────────────
function StageDetailPanel({ stage, onClose }: { stage: StageAnalysis; onClose: () => void }) {
    const [expanded, setExpanded] = useState<string | null>('why')
    const color = riskColor(stage.failure_probability)

    const toggleSection = (key: string) => {
        setExpanded(expanded === key ? null : key)
    }

    return (
        <div className="animate-fade-in space-y-4">
            {/* Stage header */}
            <div className={`glass-card bg-gradient-to-r ${riskBg(stage.failure_probability)} border`}>
                <div className="flex items-start justify-between">
                    <div>
                        <div className="flex items-center gap-3 mb-2">
                            <div className="w-10 h-10 rounded-full flex items-center justify-center text-sm font-bold" style={{
                                background: color,
                                color: 'white',
                                boxShadow: `0 0 20px ${color}40`,
                            }}>
                                {stage.stage_number}
                            </div>
                            <div>
                                <h3 className="text-lg font-bold text-white">{stage.stage_name}</h3>
                                <span className={`text-xs font-medium ${stage.stage_status === 'completed' ? 'text-emerald-400' :
                                    stage.stage_status === 'current' ? 'text-blue-400' : 'text-dark-400'
                                    }`}>
                                    {stage.stage_status === 'completed' ? '✓ Completed' :
                                        stage.stage_status === 'current' ? '● In Progress' : '○ Upcoming'}
                                </span>
                            </div>
                        </div>
                    </div>
                    <button onClick={onClose} className="text-dark-400 hover:text-white text-sm px-3 py-1 rounded-lg hover:bg-dark-700/50 transition-colors">
                        ✕ Close
                    </button>
                </div>

                {/* Key metrics */}
                <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mt-4">
                    <div className="text-center p-3 rounded-xl bg-dark-800/30">
                        <p className="text-3xl font-bold" style={{ color }}>{Math.round(stage.failure_probability)}%</p>
                        <p className="text-[10px] text-dark-400 uppercase tracking-wider mt-1">Failure Probability</p>
                    </div>
                    <div className="text-center p-3 rounded-xl bg-dark-800/30">
                        <p className="text-3xl font-bold text-blue-400">{stage.confidence_score}%</p>
                        <p className="text-[10px] text-dark-400 uppercase tracking-wider mt-1">Confidence Score</p>
                    </div>
                    <div className="text-center p-3 rounded-xl bg-dark-800/30 md:col-span-1 col-span-2">
                        <p className={`text-xl font-bold ${stage.failure_probability >= 70 ? 'text-red-400' :
                            stage.failure_probability >= 50 ? 'text-orange-400' :
                                stage.failure_probability >= 30 ? 'text-yellow-400' : 'text-green-400'
                            }`}>{riskLabel(stage.failure_probability)}</p>
                        <p className="text-[10px] text-dark-400 uppercase tracking-wider mt-1">Risk Level</p>
                    </div>
                </div>
            </div>

            {/* Impact Narrative */}
            <div className="glass-card py-3 px-4 bg-gradient-to-r from-primary-900/20 to-purple-900/10 border-primary-500/20">
                <div className="flex items-start gap-3">
                    <Zap className="w-5 h-5 text-primary-400 flex-shrink-0 mt-0.5" />
                    <p className="text-sm text-dark-300 italic">{stage.impact_narrative}</p>
                </div>
            </div>

            {/* ─── "Why It May Fail" Section ─────────────────────────── */}
            <CollapsibleSection
                title="Why It May Fail"
                subtitle="Contributing features, risk signals, data anomalies, fraud indicators"
                icon={<FileWarning className="w-4 h-4 text-red-400" />}
                isOpen={expanded === 'why'}
                onToggle={() => toggleSection('why')}
                accentColor="red"
            >
                {/* Contributing Features */}
                {stage.contributing_features.length > 0 && (
                    <div className="mb-5">
                        <h4 className="text-xs font-semibold text-dark-400 uppercase tracking-wider mb-2 flex items-center gap-2">
                            <TrendingUp className="w-3.5 h-3.5" /> Contributing Features
                        </h4>
                        <div className="space-y-2">
                            {stage.contributing_features.map((f, i) => (
                                <div key={i} className="flex items-center gap-3">
                                    <span className="text-xs text-dark-300 min-w-[150px]">{f.feature}</span>
                                    <div className="flex-1 h-2 bg-dark-700 rounded-full overflow-hidden">
                                        <div
                                            className="h-full rounded-full transition-all duration-500"
                                            style={{ width: `${f.importance * 100}%`, background: riskColor(f.importance * 100) }}
                                        />
                                    </div>
                                    <span className="text-xs font-mono font-bold" style={{ color: riskColor(f.importance * 100) }}>
                                        {Math.round(f.importance * 100)}%
                                    </span>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Risk Signals */}
                {stage.risk_signals.length > 0 && (
                    <div className="mb-5">
                        <h4 className="text-xs font-semibold text-dark-400 uppercase tracking-wider mb-2 flex items-center gap-2">
                            <AlertTriangle className="w-3.5 h-3.5" /> Risk Signals
                        </h4>
                        <ul className="space-y-1.5">
                            {stage.risk_signals.map((sig, i) => (
                                <li key={i} className="flex items-start gap-2 text-sm text-dark-300">
                                    <span className="w-1.5 h-1.5 rounded-full bg-red-400 mt-1.5 flex-shrink-0" />
                                    {sig}
                                </li>
                            ))}
                        </ul>
                    </div>
                )}

                {/* Data Anomalies */}
                {stage.data_anomalies.length > 0 && (
                    <div className="mb-5">
                        <h4 className="text-xs font-semibold text-dark-400 uppercase tracking-wider mb-2 flex items-center gap-2">
                            <SearchIcon className="w-3.5 h-3.5" /> Data Anomalies
                        </h4>
                        <ul className="space-y-1.5">
                            {stage.data_anomalies.map((a, i) => (
                                <li key={i} className="flex items-start gap-2 text-sm text-orange-300">
                                    <span className="w-1.5 h-1.5 rounded-full bg-orange-400 mt-1.5 flex-shrink-0" />
                                    {a}
                                </li>
                            ))}
                        </ul>
                    </div>
                )}

                {/* Missing Documentation */}
                {stage.missing_documentation.length > 0 && (
                    <div className="mb-5">
                        <h4 className="text-xs font-semibold text-dark-400 uppercase tracking-wider mb-2 flex items-center gap-2">
                            <AlertCircle className="w-3.5 h-3.5" /> Missing Documentation
                        </h4>
                        <ul className="space-y-1.5">
                            {stage.missing_documentation.map((d, i) => (
                                <li key={i} className="flex items-start gap-2 text-sm text-yellow-300">
                                    <span className="w-1.5 h-1.5 rounded-full bg-yellow-400 mt-1.5 flex-shrink-0" />
                                    {d}
                                </li>
                            ))}
                        </ul>
                    </div>
                )}

                {/* Fraud Indicators */}
                {stage.fraud_indicators.length > 0 && (
                    <div>
                        <h4 className="text-xs font-semibold text-dark-400 uppercase tracking-wider mb-2 flex items-center gap-2">
                            <ShieldAlert className="w-3.5 h-3.5" /> Fraud Indicators
                        </h4>
                        <ul className="space-y-1.5">
                            {stage.fraud_indicators.map((f, i) => (
                                <li key={i} className="flex items-start gap-2 text-sm text-red-300">
                                    <span className="w-1.5 h-1.5 rounded-full bg-red-500 mt-1.5 flex-shrink-0" />
                                    {f}
                                </li>
                            ))}
                        </ul>
                    </div>
                )}
            </CollapsibleSection>

            {/* ─── "Preventive Recommendations" Section ───────────────── */}
            <CollapsibleSection
                title="Preventive Recommendations — Fulcrum AI"
                subtitle="Actionable steps for adjusters, SIU, and customer follow-up"
                icon={<Lightbulb className="w-4 h-4 text-emerald-400" />}
                isOpen={expanded === 'actions'}
                onToggle={() => toggleSection('actions')}
                accentColor="green"
            >
                <ul className="space-y-3">
                    {stage.preventive_actions.map((action, i) => (
                        <li key={i} className="flex items-start gap-3 p-3 rounded-xl bg-emerald-500/5 border border-emerald-500/10">
                            <div className="w-6 h-6 rounded-full bg-emerald-500/20 flex items-center justify-center flex-shrink-0 mt-0.5">
                                <span className="text-xs font-bold text-emerald-400">{i + 1}</span>
                            </div>
                            <p className="text-sm text-dark-200">{action}</p>
                        </li>
                    ))}
                </ul>
            </CollapsibleSection>
        </div>
    )
}


// ─── Default View (no stage selected) ────────────────────────────────
function DefaultView({ claim, stages }: { claim: Claim; stages: StageAnalysis[] }) {
    // Top 3 riskiest stages
    const topRisks = [...stages].sort((a, b) => b.failure_probability - a.failure_probability).slice(0, 3)

    return (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {/* Left: Top risk stages */}
            <div className="glass-card">
                <h3 className="text-sm font-semibold text-dark-300 uppercase tracking-wider mb-4 flex items-center gap-2">
                    <AlertTriangle className="w-4 h-4 text-orange-400" />
                    Highest Risk Stages
                </h3>
                <div className="space-y-3">
                    {topRisks.map(s => {
                        const color = riskColor(s.failure_probability)
                        return (
                            <div key={s.stage_number} className="p-3 rounded-xl bg-dark-700/30 border border-dark-700/50">
                                <div className="flex items-center justify-between mb-2">
                                    <div className="flex items-center gap-2">
                                        <div className="w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold" style={{ background: color, color: 'white' }}>
                                            {s.stage_number}
                                        </div>
                                        <span className="text-sm font-medium text-white">{s.stage_short}</span>
                                    </div>
                                    <span className="text-lg font-bold font-mono" style={{ color }}>
                                        {Math.round(s.failure_probability)}%
                                    </span>
                                </div>
                                <p className="text-xs text-dark-400 mb-1">{s.risk_signals[0] || 'No specific signals'}</p>
                                <p className="text-xs text-emerald-400">→ {s.preventive_actions[0] || 'Monitor'}</p>
                            </div>
                        )
                    })}
                </div>
            </div>

            {/* Right: AI Recommendations & Info */}
            <div className="space-y-4">
                <div className="glass-card">
                    <h3 className="text-sm font-semibold text-dark-300 uppercase tracking-wider mb-3 flex items-center gap-2">
                        <Lightbulb className="w-4 h-4 text-emerald-400" />
                        AI Recommendations
                    </h3>
                    <ul className="space-y-2">
                        {claim.ai_recommendations.map((rec, i) => (
                            <li key={i} className="flex items-start gap-2 text-sm text-dark-300">
                                <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0 mt-0.5" />
                                {rec}
                            </li>
                        ))}
                    </ul>
                </div>

                <div className="glass-card">
                    <h3 className="text-sm font-semibold text-dark-300 uppercase tracking-wider mb-3 flex items-center gap-2">
                        <Clock className="w-4 h-4 text-blue-400" />
                        Claim Timeline
                    </h3>
                    <div className="space-y-2">
                        {claim.events.map((ev, i) => (
                            <div key={i} className="flex items-center gap-3 text-sm">
                                <div className="w-6 h-6 rounded-full bg-dark-700 flex items-center justify-center text-xs text-primary-400 font-bold flex-shrink-0">
                                    {ev.stage_number || i + 1}
                                </div>
                                <div className="flex-1 min-w-0">
                                    <p className="text-dark-200 truncate">{ev.stage_name}</p>
                                    <p className="text-xs text-dark-500">{new Date(ev.timestamp).toLocaleString()} — {ev.resource}</p>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            </div>
        </div>
    )
}


// ─── Collapsible Section Component ───────────────────────────────────
function CollapsibleSection({ title, subtitle, icon, isOpen, onToggle, accentColor, children }: {
    title: string
    subtitle: string
    icon: React.ReactNode
    isOpen: boolean
    onToggle: () => void
    accentColor: string
    children: React.ReactNode
}) {
    const borderColor = accentColor === 'red' ? 'border-red-500/20' : 'border-emerald-500/20'
    const hoverColor = accentColor === 'red' ? 'hover:border-red-500/40' : 'hover:border-emerald-500/40'

    return (
        <div className={`glass-card border ${borderColor} ${hoverColor} transition-colors`}>
            <button
                onClick={onToggle}
                className="w-full flex items-center justify-between text-left"
            >
                <div className="flex items-center gap-3">
                    {icon}
                    <div>
                        <h3 className="text-sm font-semibold text-white">{title}</h3>
                        <p className="text-xs text-dark-500">{subtitle}</p>
                    </div>
                </div>
                {isOpen ? <ChevronUp className="w-4 h-4 text-dark-400" /> : <ChevronDown className="w-4 h-4 text-dark-400" />}
            </button>
            {isOpen && (
                <div className="mt-4 pt-4 border-t border-dark-700/50 animate-fade-in">
                    {children}
                </div>
            )}
        </div>
    )
}
