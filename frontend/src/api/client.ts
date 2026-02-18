/**
 * API client for communicating with the backend
 * FD PrediX — P&C Claims Intelligence Platform
 */

const API_BASE = '/api'

// ─────────────────────────────────────────────────────────────────────────────
// Shared Types
// ─────────────────────────────────────────────────────────────────────────────

interface DomainAnalysis {
    domain_type?: string
    description?: string
    data_quality?: string
    critical_activities?: string[]
    suggestions?: string[]
}

interface UploadResponse {
    log_id: string
    trace_count: number
    event_count: number
    unique_activities: number
    time_range_start: string
    time_range_end: string
    sample_activities: string[]
    domain_analysis?: DomainAnalysis
}

interface SplitResponse {
    train_traces: number
    test_traces: number
    excluded_traces: number
    cutoff_time: string
    effective_ratio: number
    warnings: string[]
}

interface TrainingResponse {
    model_id: string
    training_time_seconds: number
    metrics: Record<string, { loss: number, validation_score: number | null }>
}

interface EvaluationResults {
    next_activity_accuracy: number
    next_activity_top3_accuracy: number
    next_activity_macro_f1: number
    next_activity_confusion_matrix: number[][]
    next_activity_class_labels: string[]
    outcome_auc_roc: number
    outcome_precision: number
    outcome_recall: number
    outcome_f1: number
    time_mae_hours: number
    time_rmse_hours: number
    time_mape: number
    time_coverage: number
    early_detection: Record<string, number>
    expected_calibration_error: number
    sample_predictions: Array<{
        case_id: string
        prefix_length: number
        last_activity: string
        predicted_next: string
        predicted_probability: number
        actual_next: string
        correct: boolean
    }>
}

interface Event {
    activity: string
    timestamp: string
    resource?: string
}

interface PredictionResult {
    next_activity: string
    next_activity_probability: number
    next_activity_calibrated: number
    next_activity_confidence: string
    alternatives: Array<{ activity: string; probability: number }>
    remaining_time_hours: number
    time_lower_bound_hours: number
    time_upper_bound_hours: number
    time_confidence: string
    predicted_outcome: string
    outcome_probability: number
    outcome_calibrated: number
    outcome_confidence: string
    outcome_distribution: Record<string, number>
    top_features: Array<{ feature: string; importance: number }>
    risk_factors: string[]
    aggregate_confidence_score: number
    aggregate_confidence_level: string
    confidence_flags: string[]
    recommendations?: string[]
}

interface TraceSummary {
    trace_id: string
    case_id: string
    event_count: number
    final_activity: string
    duration_hours: number
}

interface SimulatorStepResult {
    step: number
    total_steps: number
    current_events: Array<{ activity: string; timestamp: string; resource?: string }>
    current_activity: string
    predicted_next: string
    predicted_probability: number
    predicted_confidence: string
    alternatives: Array<{ activity: string; probability: number }>
    predicted_time_hours: number
    time_lower_hours: number
    time_upper_hours: number
    predicted_outcome: string
    outcome_probability: number
    outcome_confidence: string
    risk_factors: string[]
    actual_next: string | null
    actual_time_hours: number | null
    actual_outcome: string | null
    next_correct: boolean | null
    time_error_hours: number | null
    outcome_correct: boolean | null
    recommendations: string[] | null
    llm_explanation?: string
    llm_risk_narrative?: string
}

interface SimulatorState {
    trace_id: string
    current_step: number
    total_steps: number
    is_complete: boolean
}

// ─────────────────────────────────────────────────────────────────────────────
// P&C Claims Types (15-Stage Lifecycle)
// ─────────────────────────────────────────────────────────────────────────────

interface StageAnalysis {
    stage_number: number
    stage_name: string
    stage_short: string
    stage_status: 'completed' | 'current' | 'upcoming'
    failure_probability: number
    confidence_score: number
    risk_signals: string[]
    contributing_features: Array<{ feature: string; importance: number }>
    data_anomalies: string[]
    missing_documentation: string[]
    fraud_indicators: string[]
    preventive_actions: string[]
    impact_narrative: string
}

interface Claim {
    claim_id: string
    claimant_name: string
    claim_type: string
    amount: number
    incident_type: string
    property_type: string
    property_address: string
    policy_number: string
    submitted_at: string
    current_stage: string
    current_stage_number: number
    overall_risk_score: number
    risk_level: string
    risk_factors: string[]
    predicted_outcome: string
    outcome_probability: number
    assigned_agent: string
    ai_recommendations: string[]
    events: Array<{ stage_number: number; stage_name: string; timestamp: string; resource?: string }>
    stage_analyses: StageAnalysis[]
    created_at?: string
}

interface ClaimsStats {
    total_claims: number
    high_risk_claims: number
    avg_risk_score: number
    total_claim_amount: number
    risk_distribution: Record<string, number>
    stage_distribution: Record<string, number>
}

interface ClaimsFeed {
    claims: Claim[]
    total_ingested: number
    last_ingested_at: string | null
    auto_ingestion_active: boolean
}

interface ClaimSubmission {
    claimant_name: string
    policy_number: string
    incident_type: string
    incident_date: string
    incident_description: string
    property_type: string
    property_address: string
    estimated_damage: number
    has_documentation: boolean
    email: string
    phone: string
}

interface StageInfo {
    number: number
    name: string
    short: string
}

// ─────────────────────────────────────────────────────────────────────────────
// HTTP helpers
// ─────────────────────────────────────────────────────────────────────────────

async function fetchJson<T>(url: string, options?: RequestInit): Promise<T> {
    const response = await fetch(url, {
        ...options,
        headers: {
            'Content-Type': 'application/json',
            ...options?.headers,
        },
    })

    if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: 'Unknown error' }))
        throw new Error(error.detail || `HTTP ${response.status}`)
    }

    return response.json()
}

// ─────────────────────────────────────────────────────────────────────────────
// API Methods
// ─────────────────────────────────────────────────────────────────────────────

export const api = {
    // Upload
    async uploadFile(file: File): Promise<UploadResponse> {
        const formData = new FormData()
        formData.append('file', file)

        const response = await fetch(`${API_BASE}/upload`, {
            method: 'POST',
            body: formData,
        })

        if (!response.ok) {
            const error = await response.json().catch(() => ({ detail: 'Upload failed' }))
            throw new Error(error.detail)
        }

        return response.json()
    },

    async getLogInfo(logId: string) {
        return fetchJson<any>(`${API_BASE}/logs/${logId}`)
    },

    // Split
    async splitData(logId: string, trainRatio = 0.9): Promise<SplitResponse> {
        return fetchJson<SplitResponse>(`${API_BASE}/split/${logId}?train_ratio=${trainRatio}`, {
            method: 'POST',
        })
    },

    async getLatestSplit(logId: string) {
        return fetchJson<any>(`${API_BASE}/split/${logId}/latest`)
    },

    // Training
    async trainModels(logId: string): Promise<TrainingResponse> {
        return fetchJson<TrainingResponse>(`${API_BASE}/train/${logId}`, {
            method: 'POST',
        })
    },

    async getModelStatus(modelId: string) {
        return fetchJson<{ model_id: string; status: string; progress?: number; error?: string }>(
            `${API_BASE}/models/${modelId}/status`
        )
    },

    // Evaluation
    async getEvaluation(modelId: string): Promise<EvaluationResults> {
        return fetchJson<EvaluationResults>(`${API_BASE}/evaluate/${modelId}`)
    },

    async getConfusionMatrix(modelId: string) {
        return fetchJson<{ matrix: number[][]; labels: string[]; total_predictions: number }>(
            `${API_BASE}/evaluate/${modelId}/confusion-matrix`
        )
    },

    async getEarlyDetection(modelId: string) {
        return fetchJson<{ results: Record<string, number> }>(`${API_BASE}/evaluate/${modelId}/early-detection`)
    },

    async getReliabilityDiagram(modelId: string) {
        return fetchJson<any>(`${API_BASE}/evaluate/${modelId}/reliability-diagram`)
    },

    // Prediction
    async predict(modelId: string, events: Event[]): Promise<PredictionResult> {
        return fetchJson<PredictionResult>(`${API_BASE}/predict/${modelId}`, {
            method: 'POST',
            body: JSON.stringify({ events }),
        })
    },

    async getTestCases(logId: string, limit = 10) {
        return fetchJson<Array<{ case_id: string; event_count: number; final_outcome: string; duration_hours: number }>>(
            `${API_BASE}/test-cases/${logId}?limit=${limit}`
        )
    },

    async getCaseEvents(logId: string, caseId: string) {
        return fetchJson<{ case_id: string; events: Event[] }>(
            `${API_BASE}/test-cases/${logId}/${caseId}/events`
        )
    },

    // Simulator
    async getSimulatorTraces(modelId: string, limit = 20): Promise<TraceSummary[]> {
        return fetchJson<TraceSummary[]>(`${API_BASE}/simulator/${modelId}/traces?limit=${limit}`)
    },

    async loadSimulatorTrace(modelId: string, traceId: string): Promise<{ state: SimulatorState; initial_prediction: SimulatorStepResult | null }> {
        return fetchJson<any>(`${API_BASE}/simulator/${modelId}/load`, {
            method: 'POST',
            body: JSON.stringify({ trace_id: traceId }),
        })
    },

    async simulatorStep(modelId: string): Promise<{ result: SimulatorStepResult; state: SimulatorState }> {
        return fetchJson<any>(`${API_BASE}/simulator/${modelId}/step`, {
            method: 'POST',
        })
    },

    async simulatorStepBack(modelId: string): Promise<{ result: SimulatorStepResult; state: SimulatorState }> {
        return fetchJson<any>(`${API_BASE}/simulator/${modelId}/step-back`, {
            method: 'POST',
        })
    },

    async simulatorJump(modelId: string, step: number): Promise<{ result: SimulatorStepResult; state: SimulatorState }> {
        return fetchJson<any>(`${API_BASE}/simulator/${modelId}/jump/${step}`, {
            method: 'POST',
        })
    },

    async getSimulatorEvolution(modelId: string) {
        return fetchJson<{ evolution: any[]; summary: any }>(`${API_BASE}/simulator/${modelId}/evolution`)
    },

    async resetSimulator(modelId: string) {
        return fetchJson<any>(`${API_BASE}/simulator/${modelId}/reset`, {
            method: 'POST',
        })
    },

    async getSimulatorState(modelId: string) {
        return fetchJson<{ loaded: boolean; state?: SimulatorState; current_prediction?: SimulatorStepResult }>(
            `${API_BASE}/simulator/${modelId}/state`
        )
    },

    // ─── Claims Dashboard (P&C 15-Stage Lifecycle) ──────────────────────────

    async getClaims(stage?: string, riskLevel?: string) {
        let url = `${API_BASE}/claims/`
        const params: string[] = []
        if (stage) params.push(`stage=${encodeURIComponent(stage)}`)
        if (riskLevel) params.push(`risk_level=${riskLevel}`)
        if (params.length) url += `?${params.join('&')}`
        return fetchJson<Claim[]>(url)
    },

    async getClaim(claimId: string) {
        return fetchJson<Claim>(`${API_BASE}/claims/${claimId}`)
    },

    async getClaimsStats() {
        return fetchJson<ClaimsStats>(`${API_BASE}/claims/stats`)
    },

    async getClaimsFeed(sinceMinutes = 5) {
        return fetchJson<ClaimsFeed>(`${API_BASE}/claims/feed?since_minutes=${sinceMinutes}`)
    },

    async getClaimStages(claimId: string) {
        return fetchJson<{ claim_id: string; current_stage_number: number; overall_risk_score: number; stages: StageAnalysis[] }>(
            `${API_BASE}/claims/${claimId}/stages`
        )
    },

    async getStageDetail(claimId: string, stageNumber: number) {
        return fetchJson<StageAnalysis>(`${API_BASE}/claims/${claimId}/stages/${stageNumber}`)
    },

    async getStageList() {
        return fetchJson<{ stages: StageInfo[]; total: number }>(`${API_BASE}/claims/stages`)
    },

    async submitClaim(data: ClaimSubmission) {
        return fetchJson<{ message: string; claim: Claim }>(`${API_BASE}/claims/submit`, {
            method: 'POST',
            body: JSON.stringify(data),
        })
    },

    async triggerIngestion(count = 3) {
        return fetchJson<{ ingested: number; claims: Claim[] }>(`${API_BASE}/claims/ingest?count=${count}`, {
            method: 'POST',
        })
    },

    async startAutoIngestion() {
        return fetchJson<{ status: string }>(`${API_BASE}/claims/ingestion/start`, { method: 'POST' })
    },

    async stopAutoIngestion() {
        return fetchJson<{ status: string }>(`${API_BASE}/claims/ingestion/stop`, { method: 'POST' })
    },

    async getIngestionStatus() {
        return fetchJson<{ running: boolean; total_ingested: number; last_ingested_at: string | null }>(
            `${API_BASE}/claims/ingestion/status`
        )
    },
}

export type {
    UploadResponse,
    DomainAnalysis,
    SplitResponse,
    TrainingResponse,
    EvaluationResults,
    PredictionResult,
    TraceSummary,
    SimulatorStepResult,
    SimulatorState,
    Event,
    Claim,
    ClaimsStats,
    ClaimsFeed,
    ClaimSubmission,
    StageAnalysis,
    StageInfo,
}
