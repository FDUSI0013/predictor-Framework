import { useState, useEffect } from 'react'
import {
    X, Database, Server, Cpu, BrainCircuit,
    LayoutDashboard, ArrowRight, Sparkles, ShieldCheck, Zap, Layers
} from 'lucide-react'

interface ArchitectureModalProps {
    isOpen: boolean
    onClose: () => void
}

export default function ArchitectureModal({ isOpen, onClose }: ArchitectureModalProps) {
    const [activeStage, setActiveStage] = useState<number | null>(null)

    // Reset interaction when closed
    useEffect(() => {
        if (!isOpen) setActiveStage(null)
    }, [isOpen])

    if (!isOpen) return null

    const stages = [
        {
            id: 1,
            title: "Data Sources",
            icon: Database,
            color: "text-blue-400",
            bg: "bg-blue-500/10",
            border: "border-blue-500/20",
            desc: "Real-time ingestion from multiple streams",
            details: [
                "Claims Management System (FNOL)",
                "Policy Administration (Coverage)",
                "External Fraud Databases (NICB)",
                "IoT Telematics & Weather Data"
            ]
        },
        {
            id: 2,
            title: "Ingestion & State",
            icon: Server,
            color: "text-indigo-400",
            bg: "bg-indigo-500/10",
            border: "border-indigo-500/20",
            desc: "Event stream processing & state management",
            details: [
                "Kafka Event Bus",
                "Digital Twin State Engine",
                "Temporal Feature Extraction",
                "Velocity & Frequency Encoding"
            ]
        },
        {
            id: 3,
            title: "Feature Engineering",
            icon: Layers,
            color: "text-cyan-400",
            bg: "bg-cyan-500/10",
            border: "border-cyan-500/20",
            desc: "Real-time extraction of predictive signals",
            details: [
                "Temporal: Hour, Day, Elapsed Time",
                "Sequence: History, Trace Length",
                "Transition: Probabilities, Loops",
                "Statistical: Rarity, Percentiles"
            ]
        },
        {
            id: 4,
            title: "ML Model Hub",
            icon: Cpu,
            color: "text-purple-400",
            bg: "bg-purple-500/10",
            border: "border-purple-500/20",
            desc: "Ensemble of specialized predictive models",
            details: [
                "Next Activity: XGBoost (Multi-class)",
                "Outcome: XGBoost (Binary)",
                "Time: XGBoost Regressor",
                "Uncertainty: Quantile Regression"
            ]
        },
        {
            id: 5,
            title: "Fulcrum AI",
            icon: BrainCircuit,
            color: "text-pink-400",
            bg: "bg-pink-500/10",
            border: "border-pink-500/20",
            desc: "Explainability & Generative Insights",
            details: [
                "SHAP (Shapley) Feature Attribution",
                "LLM-Driven Risk Narratives",
                "Contextual Recommendation Engine",
                "Preventive Action Generation"
            ]
        },
        {
            id: 6,
            title: "Intelligence Dashboard",
            icon: LayoutDashboard,
            color: "text-emerald-400",
            bg: "bg-emerald-500/10",
            border: "border-emerald-500/20",
            desc: "Actionable insights for adjusters",
            details: [
                "Real-Time WebSocket Updates",
                "Risk-Prioritized Work Queues",
                "Visual Explanation Widgets",
                "Interactive 'What-If' Scenarios"
            ]
        }
    ]

    return (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fade-in">
            <div className="relative w-full max-w-6xl bg-[#0f172a] rounded-2xl border border-slate-700 shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">

                {/* Header */}
                <div className="flex items-center justify-between p-6 border-b border-slate-800 bg-slate-900/50">
                    <div className="flex items-center gap-3">
                        <div className="p-2 rounded-lg bg-gradient-to-br from-primary-500 to-purple-600">
                            <ShieldCheck className="w-6 h-6 text-white" />
                        </div>
                        <div>
                            <h2 className="text-xl font-bold text-white tracking-tight">FD PrediX Intelligence Pipeline</h2>
                            <p className="text-sm text-slate-400">Enterprise AI Architecture • Real-Time Inference Flow</p>
                        </div>
                    </div>
                    <button
                        onClick={onClose}
                        className="p-2 rounded-full hover:bg-slate-800 text-slate-400 hover:text-white transition-colors"
                    >
                        <X className="w-6 h-6" />
                    </button>
                </div>

                {/* Main Architecture View */}
                <div className="flex-1 p-8 overflow-y-auto relative bg-slate-950">
                    {/* Background Grid */}
                    <div className="absolute inset-0 bg-[linear-gradient(to_right,#1e293b_1px,transparent_1px),linear-gradient(to_bottom,#1e293b_1px,transparent_1px)] bg-[size:40px_40px] opacity-[0.15]"></div>

                    <div className="relative z-10 flex flex-col items-center justify-center h-full min-h-[500px]">

                        {/* Connecting Lines (Desktop) */}
                        <div className="absolute top-1/2 left-[5%] right-[5%] h-1 bg-slate-800 -translate-y-1/2 hidden lg:block z-0 rounded-full" />

                        {/* Animated Data Packets */}
                        <div className="absolute top-1/2 left-[5%] right-[5%] h-1 -translate-y-1/2 hidden lg:block z-0 overflow-hidden rounded-full">
                            <div className="absolute top-0 left-0 w-32 h-full bg-gradient-to-r from-transparent via-cyan-400 to-transparent opacity-70 animate-data-flow blur-[2px]" />
                            <div className="absolute top-0 left-0 w-32 h-full bg-gradient-to-r from-transparent via-purple-400 to-transparent opacity-70 animate-data-flow" style={{ animationDelay: '1.5s' }} />
                        </div>

                        {/* Stages Container */}
                        <div className="w-full flex flex-col lg:flex-row items-stretch justify-between gap-6">
                            {stages.map((stage, idx) => {
                                const Icon = stage.icon
                                const isActive = activeStage === stage.id

                                return (
                                    <div
                                        key={stage.id}
                                        onMouseEnter={() => setActiveStage(stage.id)}
                                        onClick={() => setActiveStage(isActive ? null : stage.id)}
                                        className={`relative z-10 flex-1 flex flex-col group cursor-pointer transition-all duration-500 ease-out py-4 ${isActive ? 'lg:-translate-y-4' : 'hover:lg:-translate-y-2'}`}
                                    >
                                        {/* Card */}
                                        <div className={`
                                            h-full flex flex-col p-5 rounded-2xl border backdrop-blur-md transition-all duration-500
                                            ${isActive
                                                ? `${stage.bg} ${stage.border} ring-1 ring-white/20 shadow-[0_0_40px_-5px_rgba(0,0,0,0.5)] bg-opacity-30`
                                                : 'bg-slate-900/60 border-slate-800/80 hover:border-slate-600 hover:bg-slate-800/60'
                                            }
                                        `}>
                                            {/* Icon Header */}
                                            <div className="flex items-center gap-3 mb-4">
                                                <div className={`p-3 rounded-xl ${isActive ? 'bg-white/10 shadow-lg' : 'bg-slate-800 shadow-inner'} transition-all duration-300`}>
                                                    <Icon className={`w-7 h-7 ${stage.color} ${isActive ? 'animate-pulse' : ''}`} />
                                                </div>
                                                <div className={`font-bold text-base transition-colors ${isActive ? 'text-white' : 'text-slate-300'}`}>
                                                    {stage.title}
                                                </div>
                                            </div>

                                            {/* Description */}
                                            <p className="text-xs text-slate-400 leading-relaxed mb-4 min-h-[40px]">
                                                {stage.desc}
                                            </p>

                                            {/* Details List */}
                                            <div className={`mt-auto space-y-2.5 overflow-hidden transition-all duration-500 ${isActive ? 'opacity-100 max-h-[300px]' : 'opacity-50 max-h-[120px] lg:opacity-30'}`}>
                                                <div className="h-px w-full bg-gradient-to-r from-transparent via-slate-700 to-transparent mb-3" />
                                                {stage.details.map((detail, i) => (
                                                    <div key={i} className="flex items-start gap-2.5 text-[11px] text-slate-300 leading-tight">
                                                        <div className={`w-1.5 h-1.5 rounded-full mt-1 flex-shrink-0 ${stage.color.replace('text-', 'bg-')} ${isActive ? 'shadow-[0_0_8px_currentColor]' : ''}`} />
                                                        {detail}
                                                    </div>
                                                ))}
                                            </div>

                                            {/* Active Glow Effect */}
                                            {isActive && (
                                                <div className="absolute inset-0 rounded-2xl bg-gradient-to-b from-white/5 to-transparent pointer-events-none" />
                                            )}
                                        </div>

                                        {/* Mobile Connector */}
                                        {idx < stages.length - 1 && (
                                            <div className="flex lg:hidden justify-center my-2 text-slate-700">
                                                <ArrowRight className="w-5 h-5 rotate-90" />
                                            </div>
                                        )}
                                    </div>
                                )
                            })}
                        </div>
                    </div>

                    {/* Footer Legend */}
                    <div className="mt-8 grid grid-cols-1 md:grid-cols-3 gap-6 pt-8 border-t border-slate-800/50">
                        <div className="flex items-center gap-4 px-4">
                            <div className="w-10 h-10 rounded-full bg-cyan-500/10 flex items-center justify-center border border-cyan-500/20">
                                <Sparkles className="w-5 h-5 text-cyan-400" />
                            </div>
                            <div>
                                <h4 className="text-slate-200 font-medium text-sm">Real-Time Event Stream</h4>
                                <p className="text-[11px] text-slate-500">Sub-second latency ingestion</p>
                            </div>
                        </div>
                        <div className="flex items-center gap-4 px-4 border-l border-slate-800/50">
                            <div className="w-10 h-10 rounded-full bg-purple-500/10 flex items-center justify-center border border-purple-500/20">
                                <ShieldCheck className="w-5 h-5 text-purple-400" />
                            </div>
                            <div>
                                <h4 className="text-slate-200 font-medium text-sm">Enterprise Security</h4>
                                <p className="text-[11px] text-slate-500">RBAC & PII Redaction</p>
                            </div>
                        </div>
                        <div className="flex items-center gap-4 px-4 border-l border-slate-800/50">
                            <div className="w-10 h-10 rounded-full bg-emerald-500/10 flex items-center justify-center border border-emerald-500/20">
                                <Zap className="w-5 h-5 text-emerald-400" />
                            </div>
                            <div>
                                <h4 className="text-slate-200 font-medium text-sm">Actionable Intelligence</h4>
                                <p className="text-[11px] text-slate-500">Decision support engine</p>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <style>{`
                @keyframes data-flow {
                    0% { transform: translateX(-100%) scaleX(0.5); opacity: 0; }
                    10% { opacity: 1; }
                    90% { opacity: 1; }
                    100% { transform: translateX(500%) scaleX(1); opacity: 0; }
                }
                .animate-data-flow {
                    animation: data-flow 3s linear infinite;
                }
                .animate-fade-in {
                    animation: fadeIn 0.4s cubic-bezier(0.16, 1, 0.3, 1);
                }
                @keyframes fadeIn {
                    from { opacity: 0; transform: scale(0.98) translateY(10px); }
                    to { opacity: 1; transform: scale(1) translateY(0); }
                }
            `}</style>
        </div>
    )
}
