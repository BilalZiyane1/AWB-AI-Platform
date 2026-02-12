import { useState, useEffect, useCallback } from "react";
import {
  ArrowLeft,
  RefreshCw,
  Clock,
  Search,
  ChevronDown,
  ChevronUp,
  Filter,
  CheckCircle,
  XCircle,
  AlertTriangle,
  PlayCircle,
  Mail,
  Shield,
  FileText,
  Activity,
} from "lucide-react";

interface AuditLog {
  id: number;
  timestamp: string;
  agent_name: string;
  action: string;
  input_summary: string;
  output_summary: string;
  decision_reference: string | null;
}

interface Props {
  onBack: () => void;
}

/* ── Agent badge colors ───────────────────────────────────────────────── */
const agentStyles: Record<string, { bg: string; text: string; icon: React.ReactNode }> = {
  PipelineOrchestrator: {
    bg: "bg-purple-100",
    text: "text-purple-700",
    icon: <Activity size={12} />,
  },
  ExtractorAgent: {
    bg: "bg-blue-100",
    text: "text-blue-700",
    icon: <FileText size={12} />,
  },
  RiskAgent: {
    bg: "bg-amber-100",
    text: "text-amber-700",
    icon: <Shield size={12} />,
  },
  ComplianceAgent: {
    bg: "bg-emerald-100",
    text: "text-emerald-700",
    icon: <CheckCircle size={12} />,
  },
  NotificationAgent: {
    bg: "bg-pink-100",
    text: "text-pink-700",
    icon: <Mail size={12} />,
  },
};

/* ── Action status icon ───────────────────────────────────────────────── */
function ActionIcon({ action }: { action: string }) {
  if (action.includes("COMPLETE") || action.includes("SUCCESS") || action.includes("SENT"))
    return <CheckCircle size={14} className="text-green-500" />;
  if (action.includes("FAIL") || action.includes("ERROR"))
    return <XCircle size={14} className="text-red-500" />;
  if (action.includes("SKIP") || action.includes("WARNING"))
    return <AlertTriangle size={14} className="text-amber-500" />;
  if (action.includes("START"))
    return <PlayCircle size={14} className="text-blue-500" />;
  return <Activity size={14} className="text-gray-400" />;
}

/* ── Format timestamp ─────────────────────────────────────────────────── */
function formatTimestamp(ts: string): { date: string; time: string } {
  const d = new Date(ts);
  return {
    date: d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" }),
    time: d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", second: "2-digit" }),
  };
}

export default function AuditLogs({ onBack }: Props) {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [agentFilter, setAgentFilter] = useState<string>("all");
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  /* ── Fetch logs ─────────────────────────────────────────────────────── */
  const fetchLogs = useCallback(async (showRefresh = false) => {
    if (showRefresh) setRefreshing(true);
    else setLoading(true);
    setError("");
    try {
      const res = await fetch("/audit-logs?limit=100");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setLogs(data);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to load logs");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  /* ── Filtering ──────────────────────────────────────────────────────── */
  const agents = ["all", ...Array.from(new Set(logs.map((l) => l.agent_name)))];

  const filtered = logs.filter((log) => {
    const matchesAgent = agentFilter === "all" || log.agent_name === agentFilter;
    const matchesSearch =
      search === "" ||
      log.action.toLowerCase().includes(search.toLowerCase()) ||
      log.agent_name.toLowerCase().includes(search.toLowerCase()) ||
      log.output_summary.toLowerCase().includes(search.toLowerCase()) ||
      log.input_summary.toLowerCase().includes(search.toLowerCase());
    return matchesAgent && matchesSearch;
  });

  /* ── Stats ──────────────────────────────────────────────────────────── */
  const stats = {
    total: logs.length,
    success: logs.filter((l) => l.action.includes("COMPLETE") || l.action.includes("SUCCESS") || l.action.includes("SENT")).length,
    failed: logs.filter((l) => l.action.includes("FAIL") || l.action.includes("ERROR")).length,
    pipelines: logs.filter((l) => l.action === "PIPELINE_STARTED").length,
  };

  return (
    <div className="flex-1 overflow-y-auto bg-gradient-to-b from-gray-50 to-gray-100">
      <div className="max-w-5xl mx-auto px-4 sm:px-6 py-6 space-y-5">

        {/* ── Header ──────────────────────────────────────────────────── */}
        <div className="flex flex-col sm:flex-row sm:items-center gap-3">
          <button
            onClick={onBack}
            className="flex items-center gap-1.5 text-sm text-gray-500 hover:text-gray-800 transition w-fit"
          >
            <ArrowLeft size={16} />
            Back
          </button>
          <div className="flex-1">
            <h2 className="text-xl sm:text-2xl font-bold text-gray-800 flex items-center gap-2">
              <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-awb-gold-400 to-awb-gold-600 flex items-center justify-center shadow-sm">
                <Clock size={18} className="text-white" />
              </div>
              Audit Trail
            </h2>
            <p className="text-sm text-gray-500 mt-0.5">
              Complete pipeline activity log for compliance & traceability
            </p>
          </div>
          <button
            onClick={() => fetchLogs(true)}
            disabled={refreshing}
            className="flex items-center gap-1.5 px-3 py-2 bg-white border border-gray-200 rounded-xl text-sm 
                       text-gray-600 hover:bg-gray-50 hover:border-gray-300 transition shadow-sm disabled:opacity-50"
          >
            <RefreshCw size={14} className={refreshing ? "animate-spin" : ""} />
            Refresh
          </button>
        </div>

        {/* ── Stats cards ─────────────────────────────────────────────── */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {[
            { label: "Total Events", value: stats.total, color: "text-gray-800", bg: "bg-white" },
            { label: "Successful", value: stats.success, color: "text-green-600", bg: "bg-green-50" },
            { label: "Failed", value: stats.failed, color: "text-red-600", bg: "bg-red-50" },
            { label: "Pipelines Run", value: stats.pipelines, color: "text-purple-600", bg: "bg-purple-50" },
          ].map((s) => (
            <div
              key={s.label}
              className={`${s.bg} rounded-xl p-3 sm:p-4 border border-gray-200/60 shadow-sm`}
            >
              <p className="text-[11px] sm:text-xs text-gray-500 uppercase tracking-wider font-medium">
                {s.label}
              </p>
              <p className={`text-xl sm:text-2xl font-bold mt-1 ${s.color}`}>{s.value}</p>
            </div>
          ))}
        </div>

        {/* ── Search & Filter bar ─────────────────────────────────────── */}
        <div className="flex flex-col sm:flex-row gap-2">
          <div className="relative flex-1">
            <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <input
              type="text"
              placeholder="Search logs..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-4 py-2.5 bg-white border border-gray-200 rounded-xl text-sm 
                         placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-awb-gold-300 
                         focus:border-awb-gold-400 transition shadow-sm"
            />
          </div>
          <div className="relative">
            <Filter size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <select
              value={agentFilter}
              onChange={(e) => setAgentFilter(e.target.value)}
              className="appearance-none pl-8 pr-8 py-2.5 bg-white border border-gray-200 rounded-xl text-sm
                         text-gray-700 focus:outline-none focus:ring-2 focus:ring-awb-gold-300 
                         focus:border-awb-gold-400 transition shadow-sm cursor-pointer"
            >
              {agents.map((a) => (
                <option key={a} value={a}>
                  {a === "all" ? "All Agents" : a}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* ── Loading / Error ─────────────────────────────────────────── */}
        {loading && (
          <div className="flex items-center justify-center py-16">
            <div className="flex items-center gap-2 text-gray-500">
              <RefreshCw size={18} className="animate-spin" />
              <span className="text-sm">Loading audit logs...</span>
            </div>
          </div>
        )}

        {error && (
          <div className="bg-red-50 border border-red-200 rounded-xl p-4 text-sm text-red-700 flex items-center gap-2">
            <XCircle size={16} />
            {error}
          </div>
        )}

        {/* ── Log entries ─────────────────────────────────────────────── */}
        {!loading && !error && (
          <div className="space-y-2">
            {filtered.length === 0 ? (
              <div className="text-center py-12 text-gray-400">
                <Activity size={40} className="mx-auto mb-3 opacity-40" />
                <p className="text-sm">No logs match your filter</p>
              </div>
            ) : (
              filtered.map((log) => {
                const expanded = expandedId === log.id;
                const { date, time } = formatTimestamp(log.timestamp);
                const agent = agentStyles[log.agent_name] ?? {
                  bg: "bg-gray-100",
                  text: "text-gray-700",
                  icon: <Activity size={12} />,
                };

                return (
                  <div
                    key={log.id}
                    className={`bg-white rounded-xl border transition-all duration-200 shadow-sm cursor-pointer
                      ${expanded
                        ? "border-awb-gold-300 ring-1 ring-awb-gold-200"
                        : "border-gray-200 hover:border-gray-300 hover:shadow"
                      }`}
                    onClick={() => setExpandedId(expanded ? null : log.id)}
                  >
                    {/* Collapsed row */}
                    <div className="flex items-center gap-2 sm:gap-3 px-3 sm:px-4 py-3">
                      <ActionIcon action={log.action} />

                      {/* Agent badge */}
                      <span
                        className={`hidden sm:inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium
                          ${agent.bg} ${agent.text}`}
                      >
                        {agent.icon}
                        {log.agent_name}
                      </span>

                      {/* Action */}
                      <span className="text-sm font-medium text-gray-800 truncate flex-1 min-w-0">
                        {log.action.replace(/_/g, " ")}
                      </span>

                      {/* Decision badge */}
                      {log.decision_reference && (
                        <span
                          className={`hidden sm:inline-block px-2 py-0.5 rounded-md text-[11px] font-semibold ${
                            log.decision_reference === "Approved"
                              ? "bg-green-100 text-green-700"
                              : log.decision_reference === "Rejected"
                              ? "bg-red-100 text-red-700"
                              : "bg-amber-100 text-amber-700"
                          }`}
                        >
                          {log.decision_reference}
                        </span>
                      )}

                      {/* Time */}
                      <span className="text-[11px] text-gray-400 whitespace-nowrap">
                        {time}
                      </span>

                      {expanded ? (
                        <ChevronUp size={14} className="text-gray-400 shrink-0" />
                      ) : (
                        <ChevronDown size={14} className="text-gray-400 shrink-0" />
                      )}
                    </div>

                    {/* Expanded details */}
                    {expanded && (
                      <div className="px-3 sm:px-4 pb-4 pt-1 border-t border-gray-100 space-y-3 animate-in fade-in">
                        {/* Mobile agent badge */}
                        <div className="sm:hidden">
                          <span
                            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium
                              ${agent.bg} ${agent.text}`}
                          >
                            {agent.icon}
                            {log.agent_name}
                          </span>
                        </div>

                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                          {/* Date */}
                          <div>
                            <p className="text-[11px] text-gray-500 uppercase tracking-wider font-medium mb-1">
                              Date & Time
                            </p>
                            <p className="text-sm text-gray-700">
                              {date} at {time}
                            </p>
                          </div>

                          {/* Decision */}
                          {log.decision_reference && (
                            <div>
                              <p className="text-[11px] text-gray-500 uppercase tracking-wider font-medium mb-1">
                                Decision
                              </p>
                              <span
                                className={`inline-block px-2.5 py-1 rounded-lg text-xs font-semibold ${
                                  log.decision_reference === "Approved"
                                    ? "bg-green-100 text-green-700"
                                    : log.decision_reference === "Rejected"
                                    ? "bg-red-100 text-red-700"
                                    : "bg-amber-100 text-amber-700"
                                }`}
                              >
                                {log.decision_reference}
                              </span>
                            </div>
                          )}
                        </div>

                        {/* Input */}
                        {log.input_summary && (
                          <div>
                            <p className="text-[11px] text-gray-500 uppercase tracking-wider font-medium mb-1">
                              Input
                            </p>
                            <div className="bg-gray-50 rounded-lg p-3 text-sm text-gray-700 font-mono leading-relaxed break-all">
                              {log.input_summary}
                            </div>
                          </div>
                        )}

                        {/* Output */}
                        {log.output_summary && (
                          <div>
                            <p className="text-[11px] text-gray-500 uppercase tracking-wider font-medium mb-1">
                              Output
                            </p>
                            <div className="bg-gray-50 rounded-lg p-3 text-sm text-gray-700 font-mono leading-relaxed break-all">
                              {log.output_summary}
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </div>
        )}

        {/* ── Footer count ────────────────────────────────────────────── */}
        {!loading && filtered.length > 0 && (
          <p className="text-center text-xs text-gray-400 pb-4">
            Showing {filtered.length} of {logs.length} log entries
          </p>
        )}
      </div>
    </div>
  );
}
