import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
    Shield, FileText, MapPin, AlertCircle, CheckCircle2,
    Upload, Phone, Mail, Calendar, DollarSign, Building2,
    Loader2, ArrowRight, Zap
} from 'lucide-react'
import { api, ClaimSubmission } from '../api/client'

const INCIDENT_TYPES = [
    'Fire', 'Storm/Wind', 'Water Damage', 'Vandalism',
    'Theft', 'Hail Damage', 'Lightning', 'Structural Collapse',
    'Burst Pipe', 'Smoke Damage', 'Other',
]

const PROPERTY_TYPES = [
    'Single Family Home', 'Condominium', 'Townhouse', 'Commercial Building',
    'Apartment Complex', 'Warehouse', 'Retail Store', 'Office Building',
]

export default function CustomerPortalPage() {
    const navigate = useNavigate()
    const [submitting, setSubmitting] = useState(false)
    const [submitted, setSubmitted] = useState(false)
    const [submittedClaimId, setSubmittedClaimId] = useState('')
    const [error, setError] = useState('')

    // Set page title and theme on mount
    useEffect(() => {
        document.title = "Claims Submission Portal"
        // Cleanup on unmount
        return () => {
            document.title = "Claims Dashboard | FD PrediX"
        }
    }, [])

    const [form, setForm] = useState<ClaimSubmission>({
        claimant_name: '',
        policy_number: '',
        incident_type: '',
        incident_date: '',
        incident_description: '',
        property_type: '',
        property_address: '',
        estimated_damage: 0,
        has_documentation: false,
        email: '',
        phone: '',
    })

    const updateField = (field: keyof ClaimSubmission, value: any) => {
        setForm(prev => ({ ...prev, [field]: value }))
    }

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault()
        setError('')

        if (!form.claimant_name || !form.incident_type || !form.property_address) {
            setError('Please fill in all required fields.')
            return
        }

        setSubmitting(true)
        try {
            const result = await api.submitClaim(form)
            setSubmittedClaimId(result.claim.claim_id)
            setSubmitted(true)
        } catch (err: any) {
            setError(err.message || 'Submission failed. Please try again.')
        } finally {
            setSubmitting(false)
        }
    }

    // ─── Success Screen (Light Theme) ─────────────────────────────────────────────
    if (submitted) {
        return (
            <div className="fixed inset-0 z-50 bg-slate-50 overflow-y-auto">
                <div className="min-h-screen flex items-center justify-center animate-fade-in p-4">
                    <div className="bg-white border border-slate-200 shadow-xl rounded-2xl max-w-lg w-full text-center p-10">
                        <div className="w-20 h-20 rounded-full bg-emerald-100 flex items-center justify-center mx-auto mb-6 animate-bounce-in">
                            <CheckCircle2 className="w-10 h-10 text-emerald-600" />
                        </div>
                        <h2 className="text-2xl font-bold text-slate-900 mb-3">Claim Submitted Successfully</h2>
                        <p className="text-slate-600 mb-8 leading-relaxed">
                            Your claim has been successfully submitted. Our team is currently reviewing the details and will keep you informed of the next steps.
                        </p>

                        <div className="bg-slate-50 border border-slate-200 rounded-xl px-6 py-4 mb-8">
                            <p className="text-xs text-slate-500 uppercase tracking-wider mb-1 font-semibold">Your Claim ID</p>
                            <p className="text-3xl font-mono font-bold text-primary-600 tracking-tight">{submittedClaimId}</p>
                        </div>

                        <div className="flex flex-col sm:flex-row gap-3 justify-center">
                            <button
                                onClick={() => navigate(`/claim/${encodeURIComponent(submittedClaimId)}`)}
                                className="px-6 py-3 rounded-xl bg-primary-600 text-white font-semibold hover:bg-primary-700 transition-all flex items-center justify-center gap-2 shadow-lg shadow-primary-500/20"
                            >
                                Contact Customer Support <ArrowRight className="w-4 h-4" />
                            </button>
                            <button
                                onClick={() => navigate('/')}
                                className="px-6 py-3 rounded-xl bg-white border border-slate-200 text-slate-600 font-medium hover:bg-slate-50 hover:text-slate-900 transition-colors"
                            >
                                Provide Feedback
                            </button>
                        </div>

                        <div className="mt-10 pt-6 border-t border-slate-100 flex items-center justify-center gap-2 text-xs text-slate-400">
                            <Zap className="w-3 h-3 text-primary-500" />
                            <span>Powered by <span className="text-primary-600 font-semibold">FD PrediX</span></span>
                        </div>
                    </div>
                </div>
            </div>
        )
    }

    // ─── Submission Form (Light Theme) ─────────────────────────────────────────────
    return (
        <div className="fixed inset-0 z-50 bg-slate-50 overflow-y-auto">
            <div className="max-w-[1000px] mx-auto animate-fade-in p-6 md:p-10">
                {/* Header */}
                <header className="mb-8 flex flex-col md:flex-row md:items-center justify-between gap-4">
                    <div className="flex items-center gap-4">
                        <div className="w-12 h-12 rounded-xl bg-white shadow-sm border border-slate-200 flex items-center justify-center">
                            <Shield className="w-6 h-6 text-primary-600" />
                        </div>
                        <div>
                            <h1 className="text-2xl font-bold text-slate-900">Submit a Claim</h1>
                            <p className="text-slate-500 text-sm">Property & Casualty Insurance — Claim Filing Portal</p>
                        </div>
                    </div>
                    <div className="hidden md:block">
                        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-100 text-emerald-700 text-xs font-medium border border-emerald-200">
                            <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
                            System Online
                        </span>
                    </div>
                </header>


                {error && (
                    <div className="bg-red-50 border border-red-200 rounded-xl mb-6 p-4 flex items-center gap-3">
                        <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0" />
                        <p className="text-sm text-red-700 font-medium">{error}</p>
                    </div>
                )}

                <form onSubmit={handleSubmit} className="space-y-6">
                    {/* Claimant Information */}
                    <div className="bg-white border border-slate-200 shadow-sm rounded-xl p-6 md:p-8">
                        <h3 className="text-sm font-bold text-slate-400 uppercase tracking-wider mb-6 flex items-center gap-2 border-b border-slate-100 pb-3">
                            <FileText className="w-4 h-4 text-primary-500" />
                            Claimant Information
                        </h3>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                            <FormField label="Full Name *" icon={<FileText className="w-4 h-4" />}>
                                <input
                                    type="text"
                                    value={form.claimant_name}
                                    onChange={e => updateField('claimant_name', e.target.value)}
                                    placeholder="John Smith"
                                    className="w-full bg-slate-50 border border-slate-300 rounded-lg px-4 py-2.5 text-slate-900 text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 outline-none transition-all placeholder:text-slate-400"
                                    required
                                />
                            </FormField>
                            <FormField label="Policy Number" icon={<Shield className="w-4 h-4" />}>
                                <input
                                    type="text"
                                    value={form.policy_number}
                                    onChange={e => updateField('policy_number', e.target.value)}
                                    placeholder="POL-CA-123456"
                                    className="w-full bg-slate-50 border border-slate-300 rounded-lg px-4 py-2.5 text-slate-900 text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 outline-none transition-all placeholder:text-slate-400"
                                />
                            </FormField>
                            <FormField label="Email" icon={<Mail className="w-4 h-4" />}>
                                <input
                                    type="email"
                                    value={form.email}
                                    onChange={e => updateField('email', e.target.value)}
                                    placeholder="john.smith@email.com"
                                    className="w-full bg-slate-50 border border-slate-300 rounded-lg px-4 py-2.5 text-slate-900 text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 outline-none transition-all placeholder:text-slate-400"
                                />
                            </FormField>
                            <FormField label="Phone" icon={<Phone className="w-4 h-4" />}>
                                <input
                                    type="tel"
                                    value={form.phone}
                                    onChange={e => updateField('phone', e.target.value)}
                                    placeholder="(555) 123-4567"
                                    className="w-full bg-slate-50 border border-slate-300 rounded-lg px-4 py-2.5 text-slate-900 text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 outline-none transition-all placeholder:text-slate-400"
                                />
                            </FormField>
                        </div>
                    </div>

                    {/* Incident Details */}
                    <div className="bg-white border border-slate-200 shadow-sm rounded-xl p-6 md:p-8">
                        <h3 className="text-sm font-bold text-slate-400 uppercase tracking-wider mb-6 flex items-center gap-2 border-b border-slate-100 pb-3">
                            <AlertCircle className="w-4 h-4 text-orange-500" />
                            Incident Details
                        </h3>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                            <FormField label="Incident Type *" icon={<AlertCircle className="w-4 h-4" />}>
                                <select
                                    value={form.incident_type}
                                    onChange={e => updateField('incident_type', e.target.value)}
                                    className="w-full bg-slate-50 border border-slate-300 rounded-lg px-4 py-2.5 text-slate-900 text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 outline-none transition-all"
                                    required
                                >
                                    <option value="">Select incident type</option>
                                    {INCIDENT_TYPES.map(t => (
                                        <option key={t} value={t}>{t}</option>
                                    ))}
                                </select>
                            </FormField>
                            <FormField label="Date of Loss" icon={<Calendar className="w-4 h-4" />}>
                                <input
                                    type="datetime-local"
                                    value={form.incident_date}
                                    onChange={e => updateField('incident_date', e.target.value)}
                                    className="w-full bg-slate-50 border border-slate-300 rounded-lg px-4 py-2.5 text-slate-900 text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 outline-none transition-all"
                                />
                            </FormField>
                            <div className="md:col-span-2">
                                <FormField label="Incident Description" icon={<FileText className="w-4 h-4" />}>
                                    <textarea
                                        value={form.incident_description}
                                        onChange={e => updateField('incident_description', e.target.value)}
                                        placeholder="Describe the incident in detail..."
                                        rows={3}
                                        className="w-full bg-slate-50 border border-slate-300 rounded-lg px-4 py-2.5 text-slate-900 text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 outline-none resize-none transition-all placeholder:text-slate-400"
                                    />
                                </FormField>
                            </div>
                        </div>
                    </div>

                    {/* Property Details */}
                    <div className="bg-white border border-slate-200 shadow-sm rounded-xl p-6 md:p-8">
                        <h3 className="text-sm font-bold text-slate-400 uppercase tracking-wider mb-6 flex items-center gap-2 border-b border-slate-100 pb-3">
                            <Building2 className="w-4 h-4 text-teal-500" />
                            Property Details
                        </h3>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                            <FormField label="Property Type" icon={<Building2 className="w-4 h-4" />}>
                                <select
                                    value={form.property_type}
                                    onChange={e => updateField('property_type', e.target.value)}
                                    className="w-full bg-slate-50 border border-slate-300 rounded-lg px-4 py-2.5 text-slate-900 text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 outline-none transition-all"
                                >
                                    <option value="">Select property type</option>
                                    {PROPERTY_TYPES.map(t => (
                                        <option key={t} value={t}>{t}</option>
                                    ))}
                                </select>
                            </FormField>
                            <FormField label="Estimated Damage ($)" icon={<DollarSign className="w-4 h-4" />}>
                                <input
                                    type="number"
                                    value={form.estimated_damage || ''}
                                    onChange={e => updateField('estimated_damage', parseFloat(e.target.value) || 0)}
                                    placeholder="50000"
                                    min={0}
                                    className="w-full bg-slate-50 border border-slate-300 rounded-lg px-4 py-2.5 text-slate-900 text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 outline-none transition-all placeholder:text-slate-400"
                                />
                            </FormField>
                            <div className="md:col-span-2">
                                <FormField label="Property Address *" icon={<MapPin className="w-4 h-4" />}>
                                    <input
                                        type="text"
                                        value={form.property_address}
                                        onChange={e => updateField('property_address', e.target.value)}
                                        placeholder="1234 Oak Street, Springfield, CA 90210"
                                        className="w-full bg-slate-50 border border-slate-300 rounded-lg px-4 py-2.5 text-slate-900 text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 outline-none transition-all placeholder:text-slate-400"
                                        required
                                    />
                                </FormField>
                            </div>
                        </div>
                    </div>

                    {/* Documentation */}
                    <div className="bg-white border border-slate-200 shadow-sm rounded-xl p-6 md:p-8">
                        <h3 className="text-sm font-bold text-slate-400 uppercase tracking-wider mb-6 flex items-center gap-2 border-b border-slate-100 pb-3">
                            <Upload className="w-4 h-4 text-purple-500" />
                            Supporting Documentation
                        </h3>
                        <div className="flex items-center gap-3">
                            <label className="relative inline-flex items-center cursor-pointer">
                                <input
                                    type="checkbox"
                                    checked={form.has_documentation}
                                    onChange={e => updateField('has_documentation', e.target.checked)}
                                    className="sr-only"
                                />
                                <div className={`w-11 h-6 rounded-full transition-colors ${form.has_documentation ? 'bg-primary-600' : 'bg-slate-300'}`}>
                                    <div className={`w-5 h-5 rounded-full bg-white shadow-md transform transition-transform mt-0.5 ${form.has_documentation ? 'translate-x-5.5 ml-[22px]' : 'translate-x-0.5 ml-[2px]'}`} />
                                </div>
                            </label>
                            <span className="text-sm text-slate-600 font-medium">
                                I have supporting documents ready (photos, police report, estimates, etc.)
                            </span>
                        </div>
                        {form.has_documentation && (
                            <div className="mt-4 p-6 rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 text-center">
                                <Upload className="w-8 h-8 text-slate-400 mx-auto mb-2" />
                                <p className="text-sm text-slate-500 font-medium">
                                    Document upload will be available after claim submission
                                </p>
                                <p className="text-xs text-slate-400 mt-1">
                                    Supported: photos, PDF, estimates, police reports
                                </p>
                            </div>
                        )}
                    </div>

                    {/* Submit Button */}
                    <div className="flex flex-col md:flex-row items-center justify-between gap-4 pt-4">
                        <p className="text-xs text-slate-500">
                            Fields marked with * are required
                        </p>
                        <button
                            type="submit"
                            disabled={submitting}
                            className="w-full md:w-auto px-8 py-3.5 rounded-xl bg-primary-600 text-white font-semibold hover:bg-primary-700 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 shadow-lg shadow-primary-600/25"
                        >
                            {submitting ? (
                                <>
                                    <Loader2 className="w-5 h-5 animate-spin" />
                                    Submitting & Analyzing...
                                </>
                            ) : (
                                <>
                                    Submit Claim
                                    <ArrowRight className="w-5 h-5" />
                                </>
                            )}
                        </button>
                    </div>
                </form>

                {/* Footer */}
                <div className="mt-12 mb-6 text-center">
                    <div className="flex items-center justify-center gap-2 text-xs text-slate-400">
                        <Zap className="w-3 h-3 text-slate-400" />
                        <span>Powered by <span className="text-slate-600 font-semibold">FD PrediX</span> — AI-Powered Claims Intelligence</span>
                    </div>
                </div>
            </div>
        </div>
    )
}

// ─── Form Field Component (Light Theme) ──────────────────────────────────
function FormField({ label, icon, children }: { label: string; icon: React.ReactNode; children: React.ReactNode }) {
    return (
        <div>
            <label className="flex items-center gap-1.5 text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">
                <span className="text-slate-400">{icon}</span>
                {label}
            </label>
            {children}
        </div>
    )
}

