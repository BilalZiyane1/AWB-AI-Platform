import { useState, useCallback } from "react";
import {
  Upload,
  FileText,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Loader2,
  Mail,
  Shield,
  TrendingUp,
  ArrowLeft,
} from "lucide-react";

interface AnalysisResult {
  applicant: string;
  email: string;
  national_id: string;
  risk_score: number;
  risk_level: string;
  decision: string;
  compliance_status: string;
  compliance_issues: string[];
  explanation: string;
  email_sent: boolean;
  email_error?: string;
  processing_time_seconds: number;
  // Bank enrichment data
  client_found_in_db: boolean;
  credit_score: number;
  monthly_income: number;
  employment_status: string;
  employer_name: string | null;
  years_with_bank: number;
  existing_loans: number;
  previous_defaults: number;
  current_active_debt: number;
}

interface Props {
  onBack: () => void;
}

export default function LoanAnalyzer({ onBack }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string>("");
  const [progress, setProgress] = useState<string>("");

  /* ── File handling ─────────────────────────────────────────────────── */
  const handleFile = useCallback((f: File) => {
    if (f.type !== "application/pdf") {
      setError("Only PDF files are accepted.");
      return;
    }
    if (f.size > 10 * 1024 * 1024) {
      setError("File too large. Maximum 10MB.");
      return;
    }
    setFile(f);
    setError("");
    setResult(null);
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      const f = e.dataTransfer.files[0];
      if (f) handleFile(f);
    },
    [handleFile]
  );

  /* ── Submit ────────────────────────────────────────────────────────── */
  const handleSubmit = useCallback(async () => {
    if (!file) return;
    setLoading(true);
    setError("");
    setResult(null);
    setProgress("Uploading PDF...");

    const formData = new FormData();
    formData.append("file", file);

    try {
      setProgress("Analyzing loan application...");
      const res = await fetch("/analyze-loan", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const detail = await res.json().catch(() => ({}));
        throw new Error(detail.detail || `Server error ${res.status}`);
      }

      const data: AnalysisResult = await res.json();
      setResult(data);
      setProgress("");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Analysis failed");
      setProgress("");
    } finally {
      setLoading(false);
    }
  }, [file]);

  /* ── Decision badge color ──────────────────────────────────────────── */
  const decisionColor = (decision: string) => {
    if (decision === "Approved") return "bg-green-100 text-green-800 border-green-300";
    if (decision === "Rejected") return "bg-red-100 text-red-800 border-red-300";
    return "bg-amber-100 text-amber-800 border-amber-300";
  };

  const riskColor = (level: string) => {
    if (level === "LOW") return "text-green-600";
    if (level === "HIGH") return "text-red-600";
    return "text-amber-600";
  };

  /* ── Render ────────────────────────────────────────────────────────── */
  return (
    <div className="flex flex-col h-full bg-gray-50">
      {/* Header */}
      <header className="flex items-center gap-3 px-4 py-3 border-b border-gray-200 bg-white shrink-0">
        <button
          onClick={onBack}
          className="p-1.5 rounded-lg hover:bg-gray-100 transition"
          aria-label="Back to chat"
        >
          <ArrowLeft size={20} />
        </button>
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-awb-gold-400 to-awb-red-400 flex items-center justify-center">
            <Shield className="text-white" size={16} />
          </div>
          <div>
            <h1 className="text-sm font-semibold text-gray-800 leading-tight">
              Loan Risk Analyzer
            </h1>
            <p className="text-[11px] text-gray-400 leading-tight">
              Multi-Agent Credit Assessment
            </p>
          </div>
        </div>
      </header>

      {/* Content */}
      <div className="flex-1 overflow-y-auto px-4 py-6">
        <div className="max-w-2xl mx-auto space-y-6">

          {/* Upload zone */}
          {!result && (
            <div
              onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
              onDragLeave={() => setDragOver(false)}
              onDrop={handleDrop}
              className={`border-2 border-dashed rounded-2xl p-10 text-center transition-all 
                ${dragOver
                  ? "border-awb-gold-400 bg-awb-gold-50"
                  : "border-gray-300 hover:border-awb-gold-300 hover:bg-gray-50"
                }`}
            >
              <Upload className="mx-auto text-gray-400 mb-3" size={40} />
              <p className="text-gray-600 font-medium">
                Drop your loan application PDF here
              </p>
              <p className="text-gray-400 text-sm mt-1">or click to browse</p>
              <input
                type="file"
                accept=".pdf"
                className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) handleFile(f);
                }}
                style={{ position: "relative" }}
              />
            </div>
          )}

          {/* Selected file */}
          {file && !result && (
            <div className="flex items-center gap-3 bg-white rounded-xl p-4 border border-gray-200">
              <FileText className="text-awb-red-400 shrink-0" size={24} />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-gray-800 truncate">{file.name}</p>
                <p className="text-xs text-gray-400">
                  {(file.size / 1024).toFixed(1)} KB
                </p>
              </div>
              <button
                onClick={handleSubmit}
                disabled={loading}
                className="px-5 py-2.5 bg-awb-gold-400 text-white font-medium rounded-xl 
                           hover:bg-awb-gold-500 transition disabled:opacity-50 flex items-center gap-2"
              >
                {loading ? (
                  <>
                    <Loader2 size={16} className="animate-spin" />
                    Analyzing…
                  </>
                ) : (
                  <>
                    <TrendingUp size={16} />
                    Analyze
                  </>
                )}
              </button>
            </div>
          )}

          {/* Progress */}
          {loading && progress && (
            <div className="flex items-center gap-3 text-gray-500 text-sm bg-white rounded-xl p-4 border border-gray-200">
              <Loader2 className="animate-spin text-awb-gold-400" size={20} />
              {progress}
            </div>
          )}

          {/* Error */}
          {error && (
            <div className="flex items-start gap-3 bg-red-50 border border-red-200 rounded-xl p-4">
              <XCircle className="text-red-500 shrink-0 mt-0.5" size={20} />
              <p className="text-sm text-red-700">{error}</p>
            </div>
          )}

          {/* ── Result ──────────────────────────────────────────────────── */}
          {result && (
            <div className="space-y-4">
              {/* Score card */}
              <div className="bg-white rounded-2xl border border-gray-200 overflow-hidden shadow-sm">
                <div className="bg-gradient-to-r from-awb-gold-400 to-awb-red-400 px-6 py-4">
                  <h2 className="text-white font-semibold">Assessment Result</h2>
                  <p className="text-white/80 text-xs mt-0.5">
                    Processed in {result.processing_time_seconds}s
                  </p>
                </div>
                <div className="p-6">
                  {/* Decision + Score */}
                  <div className="flex items-center justify-between mb-6">
                    <div>
                      <p className="text-xs text-gray-500 uppercase tracking-wide">Decision</p>
                      <span className={`inline-block mt-1 px-4 py-1.5 rounded-full text-sm font-semibold border ${decisionColor(result.decision)}`}>
                        {result.decision}
                      </span>
                    </div>
                    <div className="text-right">
                      <p className="text-xs text-gray-500 uppercase tracking-wide">Risk Score</p>
                      <p className="text-4xl font-bold text-gray-800 mt-1">
                        {result.risk_score}
                        <span className="text-lg text-gray-400">/100</span>
                      </p>
                      <p className={`text-xs font-semibold ${riskColor(result.risk_level)}`}>
                        {result.risk_level} RISK
                      </p>
                    </div>
                  </div>

                  {/* Applicant info */}
                  <div className="grid grid-cols-2 gap-4 mb-5 text-sm">
                    <div>
                      <p className="text-gray-400 text-xs">Applicant</p>
                      <p className="font-medium text-gray-800">{result.applicant}</p>
                    </div>
                    <div>
                      <p className="text-gray-400 text-xs">National ID</p>
                      <p className="font-medium text-gray-800">{result.national_id}</p>
                    </div>
                    <div>
                      <p className="text-gray-400 text-xs">Email</p>
                      <p className="font-medium text-gray-800">{result.email}</p>
                    </div>
                    <div>
                      <p className="text-gray-400 text-xs">Compliance</p>
                      <p className={`font-medium ${result.compliance_status === "PASS" ? "text-green-600" : "text-amber-600"}`}>
                        {result.compliance_status === "PASS" ? (
                          <span className="flex items-center gap-1"><CheckCircle size={14} /> PASS</span>
                        ) : (
                          <span className="flex items-center gap-1"><AlertTriangle size={14} /> FAIL</span>
                        )}
                      </p>
                    </div>
                  </div>

                  {/* Bank Profile */}
                  <div className={`rounded-xl p-4 mb-5 border ${
                    result.client_found_in_db
                      ? "bg-blue-50 border-blue-200"
                      : "bg-amber-50 border-amber-200"
                  }`}>
                    <div className="flex items-center gap-2 mb-3">
                      <Shield size={16} className={result.client_found_in_db ? "text-blue-600" : "text-amber-600"} />
                      <p className={`text-sm font-semibold ${result.client_found_in_db ? "text-blue-800" : "text-amber-800"}`}>
                        {result.client_found_in_db ? "Bank Client Profile (from database)" : "Unknown Client — Not in bank records"}
                      </p>
                    </div>
                    {result.client_found_in_db ? (
                      <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-sm">
                        <div>
                          <p className="text-blue-500 text-[11px] uppercase tracking-wider">Credit Score</p>
                          <p className="font-semibold text-gray-800">{result.credit_score}</p>
                        </div>
                        <div>
                          <p className="text-blue-500 text-[11px] uppercase tracking-wider">Monthly Income</p>
                          <p className="font-semibold text-gray-800">{result.monthly_income?.toLocaleString()} MAD</p>
                        </div>
                        <div>
                          <p className="text-blue-500 text-[11px] uppercase tracking-wider">Employment</p>
                          <p className="font-semibold text-gray-800">{result.employment_status}</p>
                        </div>
                        <div>
                          <p className="text-blue-500 text-[11px] uppercase tracking-wider">Employer</p>
                          <p className="font-semibold text-gray-800">{result.employer_name || "—"}</p>
                        </div>
                        <div>
                          <p className="text-blue-500 text-[11px] uppercase tracking-wider">Years with Bank</p>
                          <p className="font-semibold text-gray-800">{result.years_with_bank} years</p>
                        </div>
                        <div>
                          <p className="text-blue-500 text-[11px] uppercase tracking-wider">Existing Loans</p>
                          <p className="font-semibold text-gray-800">{result.existing_loans}</p>
                        </div>
                        <div>
                          <p className="text-blue-500 text-[11px] uppercase tracking-wider">Previous Defaults</p>
                          <p className={`font-semibold ${result.previous_defaults > 0 ? "text-red-600" : "text-green-600"}`}>
                            {result.previous_defaults}
                          </p>
                        </div>
                        <div>
                          <p className="text-blue-500 text-[11px] uppercase tracking-wider">Active Debt</p>
                          <p className="font-semibold text-gray-800">{result.current_active_debt?.toLocaleString()} MAD</p>
                        </div>
                      </div>
                    ) : (
                      <p className="text-sm text-amber-700">
                        This applicant was not found in the bank's client database. Risk assessment uses conservative defaults. 
                        Manual verification recommended.
                      </p>
                    )}
                  </div>

                  {/* Explanation */}
                  <div className="bg-gray-50 rounded-xl p-4 mb-4">
                    <p className="text-xs text-gray-500 uppercase tracking-wide mb-2">Explanation</p>
                    <p className="text-sm text-gray-700 leading-relaxed whitespace-pre-wrap">
                      {result.explanation}
                    </p>
                  </div>

                  {/* Compliance issues */}
                  {result.compliance_issues.length > 0 && (
                    <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 mb-4">
                      <p className="text-xs text-amber-700 uppercase tracking-wide font-semibold mb-2">
                        <AlertTriangle size={14} className="inline mr-1" />
                        Compliance Issues
                      </p>
                      <ul className="space-y-1.5">
                        {result.compliance_issues.map((issue, i) => (
                          <li key={i} className="text-sm text-amber-800 flex items-start gap-2">
                            <span className="text-amber-400 mt-1">•</span>
                            {issue}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Email status */}
                  <div className={`flex items-center gap-2 text-sm rounded-lg p-3 ${
                    result.email_sent
                      ? "bg-green-50 text-green-700"
                      : "bg-amber-50 text-amber-700"
                  }`}>
                    <Mail size={16} />
                    {result.email_sent
                      ? `Decision email sent to ${result.email}`
                      : "Email notification unavailable (network/security restriction). Decision is recorded in the system."}
                  </div>
                </div>
              </div>

              {/* New analysis button */}
              <button
                onClick={() => { setFile(null); setResult(null); setError(""); }}
                className="w-full py-3 border border-gray-300 rounded-xl text-sm text-gray-600 
                           hover:bg-gray-100 transition font-medium"
              >
                Analyze Another Application
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
