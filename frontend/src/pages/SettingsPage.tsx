import { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import {
    Settings, Upload, Database, Brain, Play, Pause,
    CheckCircle2, Layers,
    RefreshCw, Zap
} from 'lucide-react'
import { api } from '../api/client'

export default function SettingsPage() {
    const [setupStep, setSetupStep] = useState<'idle' | 'uploading' | 'splitting' | 'training' | 'done'>('idle')
    const [uploadFile, setUploadFile] = useState<File | null>(null)
    const [setupProgress, setSetupProgress] = useState('')
    const [modelId, setModelId] = useState('')

    // Ingestion status
    const { data: ingestionStatus, refetch: refetchIngestion } = useQuery({
        queryKey: ['ingestion-status'],
        queryFn: () => api.getIngestionStatus(),
        refetchInterval: 10000,
    })

    // Stats
    const { data: stats } = useQuery({
        queryKey: ['claims-stats'],
        queryFn: () => api.getClaimsStats(),
        refetchInterval: 30000,
    })

    // Ingestion controls
    const startMutation = useMutation({
        mutationFn: () => api.startAutoIngestion(),
        onSuccess: () => refetchIngestion(),
    })

    const stopMutation = useMutation({
        mutationFn: () => api.stopAutoIngestion(),
        onSuccess: () => refetchIngestion(),
    })

    const ingestMutation = useMutation({
        mutationFn: (count: number) => api.triggerIngestion(count),
    })

    // Quick Setup wizard
    async function runQuickSetup() {
        if (!uploadFile) return

        try {
            // Step 1: Upload
            setSetupStep('uploading')
            setSetupProgress('Uploading XES data file...')
            const uploadResult = await api.uploadFile(uploadFile)
            const newLogId = uploadResult.log_id

            // Step 2: Split
            setSetupStep('splitting')
            setSetupProgress('Splitting data into training and test sets...')
            await api.splitData(newLogId, 0.8)

            // Step 3: Train
            setSetupStep('training')
            setSetupProgress('Training AI prediction model...')
            const trainResult = await api.trainModels(newLogId)
            setModelId(trainResult.model_id)

            setSetupStep('done')
            setSetupProgress('Model trained successfully! AI predictions are now active.')
        } catch (err: any) {
            setSetupProgress(`Error: ${err.message || 'Setup failed'}`)
            setSetupStep('idle')
        }
    }

    return (
        <div className="max-w-4xl mx-auto animate-fade-in">
            <header className="mb-6">
                <h1 className="text-2xl font-bold text-white flex items-center gap-3">
                    <Settings className="w-7 h-7 text-primary-400" />
                    System Configuration
                </h1>
                <p className="text-dark-400 text-sm mt-1">
                    Model management, auto-ingestion controls, and system administration
                </p>
            </header>

            <div className="space-y-6">
                {/* Auto-Ingestion Controls */}
                <div className="glass-card">
                    <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                        <RefreshCw className="w-5 h-5 text-primary-400" />
                        Auto-Ingestion Engine
                    </h2>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                        <div className="p-3 bg-dark-800/50 rounded-lg">
                            <p className="text-xs text-dark-400 mb-1">Status</p>
                            <div className="flex items-center gap-2">
                                {ingestionStatus?.running ? (
                                    <>
                                        <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                                        <span className="text-emerald-400 font-medium">Active</span>
                                    </>
                                ) : (
                                    <>
                                        <span className="w-2 h-2 rounded-full bg-dark-500" />
                                        <span className="text-dark-400">Inactive</span>
                                    </>
                                )}
                            </div>
                        </div>
                        <div className="p-3 bg-dark-800/50 rounded-lg">
                            <p className="text-xs text-dark-400 mb-1">Total Ingested</p>
                            <p className="text-xl font-bold text-white">{ingestionStatus?.total_ingested || 0}</p>
                        </div>
                        <div className="p-3 bg-dark-800/50 rounded-lg">
                            <p className="text-xs text-dark-400 mb-1">Last Ingestion</p>
                            <p className="text-sm text-dark-300">
                                {ingestionStatus?.last_ingested_at
                                    ? new Date(ingestionStatus.last_ingested_at).toLocaleTimeString()
                                    : 'Never'}
                            </p>
                        </div>
                    </div>
                    <div className="flex items-center gap-3">
                        {ingestionStatus?.running ? (
                            <button
                                onClick={() => stopMutation.mutate()}
                                className="flex items-center gap-2 px-4 py-2 bg-red-500/20 text-red-400 rounded-lg hover:bg-red-500/30 transition-colors"
                            >
                                <Pause className="w-4 h-4" /> Stop Auto-Ingestion
                            </button>
                        ) : (
                            <button
                                onClick={() => startMutation.mutate()}
                                className="flex items-center gap-2 px-4 py-2 bg-emerald-500/20 text-emerald-400 rounded-lg hover:bg-emerald-500/30 transition-colors"
                            >
                                <Play className="w-4 h-4" /> Start Auto-Ingestion
                            </button>
                        )}
                        <button
                            onClick={() => ingestMutation.mutate(3)}
                            disabled={ingestMutation.isPending}
                            className="flex items-center gap-2 px-4 py-2 bg-primary-500/20 text-primary-400 rounded-lg hover:bg-primary-500/30 transition-colors disabled:opacity-50"
                        >
                            <Zap className="w-4 h-4" />
                            {ingestMutation.isPending ? 'Ingesting...' : 'Ingest 3 Claims Now'}
                        </button>
                    </div>
                </div>

                {/* Dashboard Stats */}
                {stats && (
                    <div className="glass-card">
                        <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                            <Database className="w-5 h-5 text-primary-400" />
                            Database Overview
                        </h2>
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                            <InfoCard label="Total Claims" value={stats.total_claims.toString()} />
                            <InfoCard label="High Risk Claims" value={stats.high_risk_claims.toString()} />
                            <InfoCard label="Avg Risk Score" value={`${Math.round(stats.avg_risk_score * 100)}%`} />
                            <InfoCard label="Total Value" value={`$${Math.round(stats.total_claim_amount).toLocaleString()}`} />
                        </div>
                    </div>
                )}

                {/* Quick Setup */}
                <div className="glass-card">
                    <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                        <Brain className="w-5 h-5 text-primary-400" />
                        Model Setup Wizard
                    </h2>
                    <p className="text-sm text-dark-400 mb-4">
                        Upload an XES event log to train the AI prediction model. This enables real predictions on the dashboard.
                    </p>

                    {setupStep === 'idle' && (
                        <div>
                            <div className="flex items-center gap-4 mb-4">
                                <label className="flex-1">
                                    <div className="p-6 border-2 border-dashed border-dark-600 rounded-lg text-center cursor-pointer hover:border-primary-500/50 transition-colors">
                                        <Upload className="w-8 h-8 text-dark-400 mx-auto mb-2" />
                                        <p className="text-sm text-dark-300">
                                            {uploadFile ? uploadFile.name : 'Drop XES file here or click to browse'}
                                        </p>
                                    </div>
                                    <input type="file" accept=".xes" className="hidden" onChange={e => {
                                        if (e.target.files?.[0]) setUploadFile(e.target.files[0])
                                    }} />
                                </label>
                            </div>
                            <button
                                onClick={runQuickSetup}
                                disabled={!uploadFile}
                                className="btn-primary disabled:opacity-40 disabled:cursor-not-allowed"
                            >
                                <Layers className="w-4 h-4" />
                                Run Setup (Upload → Split → Train)
                            </button>
                        </div>
                    )}

                    {(setupStep === 'uploading' || setupStep === 'splitting' || setupStep === 'training') && (
                        <div className="space-y-4">
                            <div className="flex items-center gap-3">
                                <div className="w-6 h-6 border-2 border-primary-400 border-t-transparent rounded-full animate-spin" />
                                <p className="text-sm text-dark-300">{setupProgress}</p>
                            </div>
                            <div className="flex items-center gap-4 text-sm">
                                <StepIndicator label="Upload" active={setupStep === 'uploading'} done={setupStep !== 'uploading'} />
                                <StepIndicator label="Split" active={setupStep === 'splitting'} done={['training', 'done'].includes(setupStep)} />
                                <StepIndicator label="Train" active={setupStep === 'training'} done={['done'].includes(setupStep)} />
                            </div>
                        </div>
                    )}

                    {setupStep === 'done' && (
                        <div className="p-4 bg-emerald-500/10 border border-emerald-500/20 rounded-lg">
                            <div className="flex items-center gap-2 text-emerald-400 font-medium mb-1">
                                <CheckCircle2 className="w-5 h-5" />
                                Setup Complete!
                            </div>
                            <p className="text-sm text-dark-300">{setupProgress}</p>
                            <p className="text-xs text-dark-500 mt-2">Model ID: {modelId}</p>
                        </div>
                    )}
                </div>
            </div>
        </div>
    )
}

function InfoCard({ label, value }: { label: string; value: string }) {
    return (
        <div className="p-3 bg-dark-800/50 rounded-lg">
            <p className="text-xs text-dark-400 mb-1">{label}</p>
            <p className="text-lg font-bold text-white">{value}</p>
        </div>
    )
}

function StepIndicator({ label, active, done }: { label: string; active: boolean; done: boolean }) {
    return (
        <div className="flex items-center gap-2">
            <div className={`w-5 h-5 rounded-full flex items-center justify-center text-xs ${done ? 'bg-emerald-500 text-white' : active ? 'bg-primary-500 text-white animate-pulse' : 'bg-dark-700 text-dark-500'
                }`}>
                {done ? '✓' : active ? '•' : '○'}
            </div>
            <span className={`text-sm ${done ? 'text-emerald-400' : active ? 'text-primary-400' : 'text-dark-500'}`}>
                {label}
            </span>
        </div>
    )
}
