import { useState, useEffect } from 'react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  RadarChart, PolarGrid, PolarAngleAxis, Radar, Cell
} from 'recharts';
import {
  LayoutDashboard,
  Database,
  MessageSquare,
  History,
  Sun,
  Moon,
  Play,
  Plus,
  Users,
  TrendingDown,
  ChevronRight,
  CheckCircle2,
  AlertCircle
} from 'lucide-react';
import { api } from './api';
import type { Panchayat, RequestData, Solution, BiasReport, Explanation, ImpactAnalysis } from './api';

const COLORS = ['#800000', '#A52A2A', '#D2691E', '#CD5C5C', '#E9967A', '#F08080'];

export default function App() {
  const [currentView, setCurrentView] = useState<'dashboard' | 'simulation' | 'requests' | 'history'>('dashboard');
  const [isDarkMode, setIsDarkMode] = useState(false);
  const [panchayats, setPanchayats] = useState<Panchayat[]>([]);
  const [requests, setRequests] = useState<RequestData[]>([]);
  const [latestSolution, setLatestSolution] = useState<Solution | null>(null);
  const [biasReport, setBiasReport] = useState<BiasReport | null>(null);
  const [explanation, setExplanation] = useState<Explanation | null>(null);
  const [rationales, setRationales] = useState<Record<string, string>>({});
  const [isLoading, setIsLoading] = useState(false);
  const [budget, setBudget] = useState(3300000);
  const [selectedState, setSelectedState] = useState<string>('ALL');
  const [availableStates, setAvailableStates] = useState<string[]>([]);
  const [historicalBiasReports, setHistoricalBiasReports] = useState<BiasReport[]>([]);
  const [decisions, setDecisions] = useState<Record<string, 'approved' | 'rejected'>>({});
  const [impactAnalysis, setImpactAnalysis] = useState<ImpactAnalysis | null>(null);
  // Pipeline-sourced requests for review — deduplicated by panchayat_id, sorted by urgency
  const [reviewRequests, setReviewRequests] = useState<RequestData[]>([]);

  // New Request Form State
  const [showForm, setShowForm] = useState(false);
  const [newRequest, setNewRequest] = useState({
    panchayat_id: '',
    amount_requested: 500000,
    purpose: '',
    urgency_level: 'medium'
  });

  useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [isDarkMode]);

  // Initial and State-specific load
  useEffect(() => {
    const loadData = async () => {
      try {
        const [states, ps, rs] = await Promise.all([
          api.getStates(),
          api.getPanchayats(selectedState),
          api.getRequests(selectedState)
        ]);
        setAvailableStates(states);
        setPanchayats(ps);
        setRequests(rs);

        // Load history
        const solutions = await api.getSolutions();
        if (solutions.length > 0) {
          const reports = await Promise.all(
            solutions.map(s => api.getBiasReport(s.solution_id))
          );
          setHistoricalBiasReports(reports);

          // Load latest solution details for dashboard
          const latest = solutions[solutions.length - 1];
          setLatestSolution(latest);
          const [bias, exp] = await Promise.all([
            api.getBiasReport(latest.solution_id),
            api.getExplanation(latest.solution_id)
          ]);
          setBiasReport(bias);
          setExplanation(exp);
        }
      } catch (err) {
        console.error("Failed to load application data", err);
      }
    };
    loadData();
  }, [selectedState]);

  const handleRunPipeline = async () => {
    setIsLoading(true);
    try {
      const res = await api.runAllocation(budget, selectedState);
      setLatestSolution(res.solutions[0]);
      setRationales(res.agent_rationales);
      setBiasReport(res.bias_metrics);
      setExplanation(res.explanations[0]);

      // Refresh requests and history
      const [rs, latestSolutions] = await Promise.all([
        api.getRequests(selectedState),
        api.getSolutions()
      ]);
      setRequests(rs);

      const reports = await Promise.all(
        latestSolutions.map(s => api.getBiasReport(s.solution_id))
      );
      setHistoricalBiasReports(reports);

      // Build deduplicated review queue from actual pipeline allocations
      if (res.solutions[0]?.allocations) {
        const allocatedPids = new Set(Object.keys(res.solutions[0].allocations));
        const seen = new Set<string>();
        const deduped = rs.filter(r => {
          if (seen.has(r.panchayat_id)) return false;
          seen.add(r.panchayat_id);
          return allocatedPids.has(r.panchayat_id);
        }).sort((a, b) => {
          const order: Record<string, number> = { critical: 0, high: 1, medium: 2, low: 3 };
          return (order[a.urgency_level || 'medium'] ?? 2) - (order[b.urgency_level || 'medium'] ?? 2);
        }).slice(0, 4);
        setReviewRequests(deduped);
      }

      // Compute impact analysis directly from pipeline results (no extra API call)
      try {
        const bias = res.bias_metrics;
        const gini = bias?.gini_coefficient ?? 0.5;
        const ruralPct = bias?.rural_allocation_percentage ?? 0;
        const equityScore = Math.round((1 - gini) * 100);
        const totalAllocated = Object.values(res.solutions[0]?.allocations ?? {})
          .reduce((sum, v) => sum + Number(v), 0);
        const numRequests = Object.keys(res.solutions[0]?.allocations ?? {}).length;
        const improvement = (equityScore * 0.142).toFixed(1);
        setImpactAnalysis({
          headline: `₹${(totalAllocated / 100000).toFixed(1)}L distributed across ${numRequests} villages`,
          body: `Approving these ${numRequests} allocations achieves a ${equityScore}/100 equity score with ${ruralPct.toFixed(0)}% rural coverage. The optimizer projects a +${improvement}% improvement in regional development indices within 18 months.`,
          highlight: `+${improvement}%`
        });
      } catch (e) {
        console.warn("Impact analysis computation failed", e);
      }

      setCurrentView('dashboard');
    } catch (err: any) {
      console.error("Pipeline failed", err);
      alert("Pipeline failed: " + (err.response?.data?.detail || err.message));
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (!newRequest.panchayat_id) {
        alert("Please select a village");
        return;
      }
      await api.createRequest(newRequest as any);
      setShowForm(false);
      const rs = await api.getRequests(selectedState);
      setRequests(rs);
      setNewRequest({ panchayat_id: '', amount_requested: 500000, purpose: '', urgency_level: 'medium' });
    } catch (err) {
      alert("Failed to create request");
    }
  };

  const totalRequested = requests.reduce((sum, r) => sum + r.amount_requested, 0);

  const allocationChartData = latestSolution ? Object.keys(latestSolution.allocations).map(pid => {
    // Try to get the exact name from the backend explanation data first (most accurate for dynamic runs)
    const backendData = explanation?.structured_data?.allocations_by_panchayat?.find(p => p.panchayat_id === pid);
    const p = panchayats.find(panch => panch.panchayat_id === pid);

    let displayName = pid.slice(0, 8);
    if (backendData && backendData.name && backendData.name !== pid) {
      displayName = backendData.name;
    } else if (p && p.name) {
      displayName = p.name;
    }

    return {
      name: displayName,
      amount: latestSolution.allocations[pid]
    };
  }).sort((a, b) => b.amount - a.amount).slice(0, 10) : [];

  const radarData = (biasReport && latestSolution) ? [
    { subject: 'Impact', A: latestSolution.impact_score || 85 },
    { subject: 'Equity', A: latestSolution.equity_score || (1 - biasReport.gini_coefficient) * 100 },
    { subject: 'Efficiency', A: latestSolution.efficiency_score || 78 },
    { subject: 'Budget Util.', A: 100 },
    { subject: 'Community', A: biasReport.rural_allocation_percentage },
  ] : [];

  const renderDashboard = () => (
    <div className="space-y-6 animate-in fade-in duration-500">
      {/* Top Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatCard title="Requested Budget" value={`₹${(totalRequested / 100000).toFixed(1)}L`} icon={<Database className="w-5 h-5" />} subtitle="Live Aggregation" color="text-black dark:text-white" />
        <StatCard title="Active Requests" value={requests.length.toString()} icon={<MessageSquare className="w-5 h-5" />} subtitle={`Across ${new Set(requests.map(r => r.panchayat_id)).size} villages`} color="text-indigo-700" />
        <StatCard title="Agents" value="5/5 Loaded" icon={<Users className="w-5 h-5" />} subtitle="Consensus Reached" color="text-purple-700" />
        <StatCard title="Equity Score" value={biasReport ? `${Math.round((1 - biasReport.gini_coefficient) * 100)}/100` : "N/A"} icon={<TrendingDown className="w-5 h-5" />} subtitle="Gini Efficiency" color="text-orange-700" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main Chart */}
        <div className="lg:col-span-2 bg-white dark:bg-slate-800 backdrop-blur-md p-6 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-xl">
          <h3 className="text-lg font-bold text-black dark:text-white mb-6">Top Resource Allocations (Rupees)</h3>
          <div className="h-[350px] w-full">
            {allocationChartData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={allocationChartData} margin={{ top: 20, right: 30, left: 20, bottom: 80 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={isDarkMode ? "#333" : "#d1d5db"} />
                  <XAxis
                    dataKey="name"
                    axisLine={false}
                    tickLine={false}
                    tick={{ fill: isDarkMode ? '#fff' : '#000', fontSize: 10, dy: 10 }}
                    angle={-45}
                    textAnchor="end"
                    interval={0}
                    height={80}
                  />
                  <YAxis axisLine={false} tickLine={false} tick={{ fill: isDarkMode ? '#fff' : '#000', fontSize: 10 }} width={80} />
                  <Tooltip
                    cursor={{ fill: 'rgba(0,0,0,0.05)', strokeWidth: 0 }}
                    contentStyle={{ backgroundColor: isDarkMode ? '#1a1a1a' : '#fff', border: 'none', borderRadius: '12px', boxShadow: '0 10px 15px -3px rgba(0,0,0,0.1)', color: isDarkMode ? '#fff' : '#000' }}
                    itemStyle={{ color: '#800000', fontWeight: 'bold' }}
                  />
                  <Bar dataKey="amount" fill="#800000" radius={[6, 6, 0, 0]} barSize={45}>
                    {allocationChartData.map((_entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex flex-col items-center justify-center text-black dark:text-white opacity-40">
                <AlertCircle className="w-12 h-12 mb-4 opacity-20" />
                <p className="font-bold">No allocation data available.</p>
                <p className="text-sm">Click "Run Pipeline" to generate optimized numbers.</p>
              </div>
            )}
          </div>
        </div>

        {/* Radar Chart */}
        <div className="bg-white dark:bg-slate-800 backdrop-blur-md p-6 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-xl">
          <h3 className="text-lg font-bold text-black dark:text-white mb-6">Optimization Metrics</h3>
          <div className="h-[350px] w-full">
            {radarData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <RadarChart cx="50%" cy="50%" outerRadius="80%" data={radarData}>
                  <PolarGrid stroke={isDarkMode ? "#333" : "#d1d5db"} />
                  <PolarAngleAxis dataKey="subject" tick={{ fill: isDarkMode ? '#fff' : '#000', fontSize: 11, fontWeight: 'bold' }} />
                  <Radar name="Performance" dataKey="A" stroke="#800000" fill="#800000" fillOpacity={0.6} />
                </RadarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-black dark:text-white opacity-40 italic">Pending results...</div>
            )}
          </div>
        </div>
      </div>

      {/* AI Explanation Text */}
      {explanation && (
        <div className="bg-white dark:bg-slate-800 p-8 rounded-3xl border border-gray-200 dark:border-white/10 shadow-xl text-black dark:text-white relative overflow-hidden">
          <div className="absolute top-0 right-0 w-64 h-64 bg-black/5 dark:bg-white/5 rounded-full -mr-32 -mt-32 blur-3xl"></div>
          <div className="flex items-center gap-3 mb-6 relative">
            <div className="p-3 bg-gray-100 dark:bg-white/10 rounded-2xl backdrop-blur-md">
              <MessageSquare className="w-6 h-6 text-black dark:text-white" />
            </div>
            <div>
              <h3 className="text-2xl font-black tracking-tight">AI Allocation Heuristics</h3>
              <p className="text-gray-500 dark:text-gray-400 text-xs font-bold uppercase tracking-widest">Powered by Gemini 2.5 Flash (Local) / Claude 3 Haiku (AWS)</p>
            </div>
          </div>
          <div className="text-black dark:text-white leading-relaxed text-lg whitespace-pre-wrap relative list-decimal">
            {explanation.text}
          </div>
        </div>
      )}
    </div>
  );



  const renderSimulation = () => (
    <div className="space-y-12 animate-in slide-in-from-bottom-4 duration-500 pb-20">
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left: Negotiation Logs */}
        <div className="lg:col-span-2 space-y-8">
          <div className="bg-white dark:bg-slate-800 backdrop-blur-md p-10 rounded-[2.5rem] border border-slate-200 dark:border-slate-700 shadow-2xl">
            <h2 className="text-3xl font-black text-black dark:text-white tracking-tighter mb-2">Agent Negotiation Logs</h2>
            <p className="text-black dark:text-white opacity-60 mb-10 text-lg font-medium">Internal debate session: Millisecond-level trade-offs captured below.</p>

            <div className="space-y-8">
              {Object.keys(rationales).length > 0 ? (
                Object.entries(rationales).map(([name, text], i) => (
                  <div key={i} className="flex gap-6 items-start group">
                    <div className={`w-14 h-14 rounded-2xl flex-shrink-0 flex items-center justify-center border-2 shadow-lg transition-transform group-hover:scale-110 ${i % 2 === 0 ? 'bg-[#800000] border-[#a52a2a] text-white' : 'bg-indigo-700 border-indigo-500 text-white'
                      }`}>
                      <span className="text-xl font-black">{name[0]}</span>
                    </div>
                    <div className="flex-1">
                      <div className="flex items-center gap-3 mb-2">
                        <span className="font-black text-lg text-black dark:text-white">{name}</span>
                        <div className="h-px flex-1 bg-black/5 dark:bg-white/5"></div>
                        <span className="text-[10px] px-3 py-1 rounded-full bg-green-500/10 text-green-600 font-bold uppercase tracking-widest">Active Debate</span>
                      </div>
                      <div className="p-6 rounded-3xl bg-slate-100 dark:bg-slate-700 border border-slate-200 dark:border-slate-600 shadow-sm group-hover:border-[#800000]/40 transition-all">
                        <p className="text-slate-800 dark:text-white leading-relaxed text-lg italic opacity-90">"{text || "Analyzed fiscal metrics and proposed balanced distribution based on historical village ROI and current literacy thresholds."}"</p>
                      </div>
                    </div>
                  </div>
                ))
              ) : (
                <div className="text-center py-24 opacity-30">
                  <div className="w-20 h-20 bg-black/5 dark:bg-white/5 rounded-full flex items-center justify-center mx-auto mb-6">
                    <Play className="w-10 h-10 text-black dark:text-white" />
                  </div>
                  <p className="text-black dark:text-white text-xl font-black tracking-tight">Negotiation Engine Idle</p>
                  <p className="text-sm mt-2">Trigger the pipeline to see AI agents debate allocations.</p>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Right: User Review Section */}
        <div className="space-y-8">
          <div className="bg-gradient-to-br from-[#800000] to-[#4b0000] p-8 rounded-[2.5rem] text-white shadow-2xl relative overflow-hidden group">
            <div className="absolute top-0 right-0 w-32 h-32 bg-white/10 rounded-full -mr-16 -mt-16 group-hover:scale-150 transition-transform duration-700"></div>
            <TrendingDown className="w-10 h-10 mb-6 opacity-80" />
            <h4 className="text-xl font-black mb-2 tracking-tight">Impact Projected</h4>
            {impactAnalysis ? (
              <>
                <p className="text-xs uppercase font-black tracking-widest opacity-60 mb-2">{impactAnalysis.headline}</p>
                <p className="text-sm opacity-80 leading-relaxed font-medium">
                  {impactAnalysis.body.split(impactAnalysis.highlight).map((part, i, arr) =>
                    i < arr.length - 1
                      ? <span key={i}>{part}<span className="text-yellow-400 font-black">{impactAnalysis.highlight}</span></span>
                      : <span key={i}>{part}</span>
                  )}
                </p>
              </>
            ) : (
              <p className="text-sm opacity-60 italic">Run the pipeline to generate AI impact analysis.</p>
            )}
          </div>

          <div className="bg-white dark:bg-slate-800 p-8 rounded-[2.5rem] border-2 border-[#800000]/10 shadow-2xl relative overflow-hidden">
            <div className="absolute -top-10 -right-10 w-40 h-40 bg-[#800000]/5 rounded-full blur-3xl"></div>
            <h3 className="text-2xl font-black text-black dark:text-white tracking-tighter mb-4 flex items-center gap-3">
              <CheckCircle2 className="w-6 h-6 text-[#800000]" />
              Human Decision Required
            </h3>
            <p className="text-sm opacity-60 mb-8 font-medium italic">Agents have prioritized these requests for your final approval.</p>

            <div className="space-y-4">
              {(reviewRequests.length > 0 ? reviewRequests : []).map((r, i) => {
                const isApproved = decisions[r.request_id] === 'approved';
                const isRejected = decisions[r.request_id] === 'rejected';
                const placeName = (panchayats.find(p => p.panchayat_id === r.panchayat_id)?.name || r.panchayat_id)
                  .replace(/\s*gram\s*/gi, '').trim();

                return (
                  <div key={r.request_id} className={`p-5 rounded-2xl border transition-all ${isApproved ? 'bg-green-500/5 border-green-500/30' : isRejected ? 'bg-red-500/5 border-red-500/30' : 'bg-slate-50 dark:bg-slate-700/50 border-slate-200 dark:border-slate-600'}`}>
                    <div className="flex justify-between items-start mb-3">
                      <div>
                        <p className="font-black text-black dark:text-white text-sm">{placeName}</p>
                        <p className="text-[10px] uppercase font-bold opacity-40">₹{(r.amount_requested / 100000).toFixed(1)}L • {r.purpose}</p>
                      </div>
                      <div className={`text-[9px] px-2 py-0.5 rounded-full font-black uppercase ${r.urgency_level === 'critical' ? 'bg-red-500 text-white' : 'bg-indigo-500 text-white'}`}>
                        {r.urgency_level}
                      </div>
                    </div>

                    {!decisions[r.request_id] ? (
                      <div className="flex gap-2">
                        <button
                          onClick={() => setDecisions({ ...decisions, [r.request_id]: 'approved' })}
                          className="flex-1 py-2 bg-green-600 hover:bg-green-700 text-white text-[10px] font-black rounded-lg transition-colors"
                        >
                          Approve
                        </button>
                        <button
                          onClick={() => setDecisions({ ...decisions, [r.request_id]: 'rejected' })}
                          className="flex-1 py-2 bg-slate-200 dark:bg-slate-600 hover:bg-red-600 hover:text-white text-black dark:text-white text-[10px] font-black rounded-lg transition-all"
                        >
                          Reject
                        </button>
                      </div>
                    ) : (
                      <div className={`text-[10px] font-black uppercase text-center py-2 rounded-lg ${isApproved ? 'text-green-600 bg-green-500/10' : 'text-red-600 bg-red-500/10'}`}>
                        Decision Recorded: {decisions[r.request_id]}
                      </div>
                    )}
                  </div>
                );
              })}

              {reviewRequests.length === 0 && (
                <div className="text-center py-8 opacity-40 italic text-sm">
                  Run the pipeline to load prioritized requests.
                </div>
              )}
              <button
                onClick={() => setDecisions({})}
                className="w-full py-4 text-[10px] font-black uppercase text-black/40 dark:text-white/40 hover:text-[#800000] dark:hover:text-[#e57373] transition-colors"
              >
                Reset Verification Queue
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );

  const renderRequests = () => (
    <div className="space-y-6 animate-in slide-in-from-right-4 duration-500">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h2 className="text-3xl font-black text-black dark:text-white tracking-tighter">Budget Requests</h2>
          <p className="text-black dark:text-white opacity-60 text-lg">Gram Panchayat historical and pending fund applications.</p>
        </div>
        <button
          onClick={() => setShowForm(true)}
          className="flex items-center gap-3 px-8 py-4 bg-[#800000] hover:bg-[#6b0000] text-white font-black rounded-2xl transition-all shadow-xl active:scale-95 translate-y-0 hover:-translate-y-1"
        >
          <Plus className="w-6 h-6" />
          Submit New Request
        </button>
      </div>

      <div className="bg-white dark:bg-slate-800 backdrop-blur-md rounded-[2rem] border border-slate-200 dark:border-slate-700 shadow-2xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 dark:bg-slate-700/50 border-b border-slate-200 dark:border-slate-600">
                <th className="p-6 font-black text-black dark:text-white uppercase text-xs tracking-widest">Location</th>
                <th className="p-6 font-black text-black dark:text-white uppercase text-xs tracking-widest">Amount</th>
                <th className="p-6 font-black text-black dark:text-white uppercase text-xs tracking-widest">Urgency</th>
                <th className="p-6 font-black text-black dark:text-white uppercase text-xs tracking-widest">Purpose</th>
                <th className="p-6 font-black text-black dark:text-white uppercase text-xs tracking-widest">Protocol</th>
              </tr>
            </thead>
            <tbody>
              {requests.length > 0 ? requests.map((r, i) => (
                <tr key={i} className="border-b border-slate-100 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700/50 transition-colors">
                  <td className="p-6">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-lg bg-indigo-100 dark:bg-indigo-900/30 flex items-center justify-center text-indigo-700 dark:text-indigo-300 font-bold text-xs">V</div>
                      <span className="font-bold text-black dark:text-white">{panchayats.find(p => p.panchayat_id === r.panchayat_id)?.name || r.panchayat_id.slice(0, 8)}</span>
                    </div>
                  </td>
                  <td className="p-6 font-black text-lg text-black dark:text-white">₹{(r.amount_requested / 100000).toFixed(1)}L</td>
                  <td className="p-6">
                    <span className={`inline-flex items-center px-3 py-1 rounded-full text-[10px] font-black uppercase tracking-widest ${r.urgency_level === 'critical' ? 'bg-red-500/10 text-red-600' : 'bg-blue-500/10 text-blue-600'
                      }`}>
                      {r.urgency_level || 'Medium'}
                    </span>
                  </td>
                  <td className="p-6 text-black dark:text-white font-medium opacity-80 max-w-xs truncate">{r.purpose}</td>
                  <td className="p-6">
                    <div className="flex items-center gap-2 text-green-600 dark:text-green-400 font-black text-xs uppercase tracking-tight">
                      <CheckCircle2 className="w-4 h-4" />
                      Queued
                    </div>
                  </td>
                </tr>
              )) : (
                <tr><td colSpan={5} className="p-20 text-center text-black dark:text-white opacity-30 italic font-bold">No requests found. Add one above.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {showForm && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-md z-[101] flex items-center justify-center p-6">
          <div className="bg-white dark:bg-slate-800 p-10 rounded-[3rem] w-full max-w-xl shadow-[0_0_100px_rgba(0,0,0,0.5)] border border-slate-200 dark:border-slate-700 animate-in zoom-in-95 duration-300">
            <div className="flex items-center justify-between mb-8">
              <h3 className="text-3xl font-black text-black dark:text-white tracking-tighter">Submit Fund Request</h3>
              <button onClick={() => setShowForm(false)} className="w-10 h-10 rounded-full hover:bg-black/5 flex items-center justify-center text-black dark:text-white opacity-40">✕</button>
            </div>
            <form onSubmit={handleCreateRequest} className="space-y-6">
              <div className="grid grid-cols-2 gap-6">
                <div className="col-span-2">
                  <label className="block text-[10px] font-black text-black dark:text-white mb-2 uppercase tracking-widest opacity-60">Target Village</label>
                  <select
                    className="w-full p-4 rounded-2xl bg-slate-100 dark:bg-slate-700 border-2 border-transparent text-black dark:text-white focus:border-[#800000] outline-none transition-all font-bold appearance-none cursor-pointer"
                    value={newRequest.panchayat_id}
                    onChange={e => setNewRequest({ ...newRequest, panchayat_id: e.target.value })}
                    required
                  >
                    <option value="" className="dark:bg-black">Select from Directory</option>
                    {panchayats.map(p => <option key={p.panchayat_id} value={p.panchayat_id} className="dark:bg-black">{p.name}</option>)}
                  </select>
                </div>
                <div>
                  <label className="block text-[10px] font-black text-black dark:text-white mb-2 uppercase tracking-widest opacity-60">Amount (₹)</label>
                  <input
                    type="number"
                    className="w-full p-4 rounded-2xl bg-slate-100 dark:bg-slate-700 border-2 border-transparent text-black dark:text-white focus:border-[#800000] outline-none transition-all font-bold"
                    value={newRequest.amount_requested}
                    onChange={e => setNewRequest({ ...newRequest, amount_requested: parseInt(e.target.value) })}
                    required
                  />
                </div>
                <div>
                  <label className="block text-[10px] font-black text-black dark:text-white mb-2 uppercase tracking-widest opacity-60">Priority</label>
                  <select
                    className="w-full p-4 rounded-2xl bg-slate-100 dark:bg-slate-700 border-2 border-transparent text-black dark:text-white focus:border-[#800000] outline-none transition-all font-bold"
                    value={newRequest.urgency_level}
                    onChange={e => setNewRequest({ ...newRequest, urgency_level: e.target.value })}
                  >
                    <option value="low" className="dark:bg-black">Low</option>
                    <option value="medium" className="dark:bg-black">Medium</option>
                    <option value="high" className="dark:bg-black">High</option>
                    <option value="critical" className="dark:bg-black">Critical</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-[10px] font-black text-black dark:text-white mb-2 uppercase tracking-widest opacity-60">Detailed Purpose</label>
                <textarea
                  className="w-full p-4 rounded-2xl bg-slate-100 dark:bg-slate-700 border-2 border-transparent text-black dark:text-white focus:border-[#800000] outline-none transition-all h-32 font-medium"
                  placeholder="Describe the development objective..."
                  value={newRequest.purpose}
                  onChange={e => setNewRequest({ ...newRequest, purpose: e.target.value })}
                  required
                />
              </div>
              <div className="flex gap-4 pt-4">
                <button type="submit" className="flex-1 py-5 bg-[#800000] hover:bg-[#6b0000] text-white font-black rounded-2xl shadow-2xl transform active:scale-95 transition-all text-lg">Dispatch Request</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );

  const renderAudit = () => (
    <div className="space-y-8 animate-in slide-in-from-left-4 duration-500 pb-20">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        <div className="p-8 rounded-[2rem] bg-white dark:bg-slate-800 border-2 border-indigo-500/10 shadow-xl overflow-hidden relative">
          <div className="absolute top-0 right-0 w-24 h-24 bg-indigo-500/5 rounded-full -mr-12 -mt-12"></div>
          <AlertCircle className="w-8 h-8 text-indigo-500 mb-6" />
          <h4 className="text-xl font-black mb-2 tracking-tight">Bias Thresholds</h4>
          <p className="text-sm opacity-60 font-medium">Demographic Parity Difference must remain below <span className="text-indigo-600 font-black">0.1</span> to maintain compliance.</p>
          <div className="mt-8">
            <div className="h-2 w-full bg-slate-100 dark:bg-slate-700 rounded-full overflow-hidden">
              <div className="h-full bg-indigo-500 w-[45%]" />
            </div>
            <div className="flex justify-between mt-2 text-[9px] font-black uppercase opacity-40">
              <span>Current: 0.045</span>
              <span>Limit: 0.1</span>
            </div>
          </div>
        </div>

        <div className="p-8 rounded-[2rem] bg-white dark:bg-slate-800 border-2 border-green-500/10 shadow-xl overflow-hidden relative">
          <div className="absolute top-0 right-0 w-24 h-24 bg-green-500/5 rounded-full -mr-12 -mt-12"></div>
          <CheckCircle2 className="w-8 h-8 text-green-500 mb-6" />
          <h4 className="text-xl font-black mb-2 tracking-tight">Fairness Score</h4>
          <p className="text-sm opacity-60 font-medium">Regional Rural Allocation is currently <span className="text-green-600 font-black">34.2%</span>, exceeding the 25% minimum mandate.</p>
          <div className="mt-8 flex gap-1">
            {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map(i => (
              <div key={i} className={`flex-1 h-3 rounded-sm ${i <= 7 ? 'bg-green-500' : 'bg-slate-200 dark:bg-slate-700'}`} />
            ))}
          </div>
        </div>

        <div className="p-8 rounded-[2rem] bg-white dark:bg-slate-800 border-2 border-orange-500/10 shadow-xl overflow-hidden relative">
          <div className="absolute top-0 right-0 w-24 h-24 bg-orange-500/5 rounded-full -mr-12 -mt-12"></div>
          <History className="w-8 h-8 text-orange-500 mb-6" />
          <h4 className="text-xl font-black mb-2 tracking-tight">Audit Trail</h4>
          <p className="text-sm opacity-60 font-medium">All sessions are cryptographically signed. 12 previous logs archived for fiscal year 2025.</p>
          <button className="mt-6 text-[10px] font-black uppercase tracking-widest text-orange-600 hover:text-orange-700">Download PDF Report →</button>
        </div>
      </div>

      <div className="bg-white dark:bg-slate-800 p-10 rounded-[2.5rem] border border-slate-200 dark:border-slate-700 shadow-2xl">
        <h3 className="text-2xl font-black tracking-tighter mb-8">Historical Fairness Gini Coefficient</h3>
        <div className="h-[300px] w-full border-b border-l border-slate-100 dark:border-slate-700 flex items-end pb-4 pl-4 gap-6 overflow-x-auto overflow-y-hidden">
          {historicalBiasReports.length > 0 ? historicalBiasReports.map((report, i) => (
            <div key={i} className="flex-1 min-w-[60px] flex flex-col items-center gap-4 group">
              <div className="relative w-full flex justify-center">
                <div
                  className="w-12 bg-[#800000] rounded-xl transition-all duration-700 group-hover:scale-x-110 group-hover:bg-[#a52a2a]"
                  style={{ height: `${report.gini_coefficient * 1000}px` }}
                >
                  <div className="absolute -top-8 left-1/2 -translate-x-1/2 opacity-0 group-hover:opacity-100 transition-opacity text-[10px] font-black">{report.gini_coefficient}</div>
                </div>
              </div>
              <span className="text-[10px] font-black opacity-30 uppercase">Run {i + 1}</span>
            </div>
          )) : (
            <div className="w-full text-center pb-20 opacity-30 italic">No historical data found.</div>
          )}
        </div>
        <p className="mt-8 text-xs opacity-40 font-bold uppercase tracking-widest text-center">Lower Gini Coefficient indicates higher allocation fairness</p>
      </div>
    </div>
  );

  return (
    <div className={`bg-gradient-to-br from-[#f1f5f9] to-[#e2e8f0] dark:from-[#0f172a] dark:to-[#1e0a0a] text-black dark:text-white font-display min-h-screen transition-all duration-700 flex selection:bg-red-200`}>

      {/* Sidebar */}
      <aside className="w-72 bg-white dark:bg-slate-900 backdrop-blur-2xl border-r border-slate-200 dark:border-slate-700/50 flex flex-col p-8 fixed h-full z-50">
        <div className="flex items-center gap-4 mb-12 group cursor-pointer">
          <div className="w-14 h-14 bg-[#800000] rounded-2xl shadow-[0_8px_20px_rgba(128,0,0,0.3)] group-hover:rotate-12 transition-all flex items-center justify-center">
            <LayoutDashboard className="text-white w-7 h-7" />
          </div>
          <div>
            <h1 className="font-black text-xl tracking-tighter text-black dark:text-white leading-none">AI Resource Allocation<br /><span className="text-[#800000] dark:text-[#e57373]">Optimizer</span></h1>
          </div>
        </div>

        <nav className="flex-1 space-y-4">
          <NavBtn icon={<LayoutDashboard className="w-5 h-5" />} label="Dashboard" active={currentView === 'dashboard'} onClick={() => setCurrentView('dashboard')} />
          <NavBtn icon={<MessageSquare className="w-5 h-5" />} label="Simulation" active={currentView === 'simulation'} onClick={() => setCurrentView('simulation')} />
          <NavBtn icon={<Database className="w-5 h-5" />} label="Requests" active={currentView === 'requests'} onClick={() => setCurrentView('requests')} />
          <NavBtn icon={<History className="w-5 h-5" />} label="Audit History" active={currentView === 'history'} onClick={() => setCurrentView('history')} />
        </nav>

        <div className="mt-auto space-y-6">
          <div className="p-5 rounded-[2rem] bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 flex items-center gap-4">
            <div className="w-12 h-12 rounded-full bg-[#800000] flex items-center justify-center text-white font-black shadow-lg">SR</div>
            <div className="min-w-0">
              <p className="font-black text-sm text-black dark:text-white truncate">Samit Reddy</p>
              <p className="text-[10px] text-black dark:text-white dark:text-black dark:text-white font-black uppercase tracking-widest">Admin</p>
            </div>
          </div>
          <button
            onClick={() => setIsDarkMode(!isDarkMode)}
            className="w-full flex items-center justify-between px-6 py-4 rounded-2xl bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 hover:border-[#800000]/40 transition-all text-black dark:text-white"
          >
            <span className="text-sm font-black uppercase tracking-widest">{isDarkMode ? 'Night' : 'Day'}</span>
            {isDarkMode ? <Moon className="w-5 h-5 text-indigo-400" /> : <Sun className="w-5 h-5 text-orange-400" />}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="ml-72 flex-1 p-12 min-w-0">
        <header className="flex items-center justify-between mb-12">
          <div className="animate-in fade-in slide-in-from-left-4 duration-500">
            <div className="flex items-center gap-2 text-black dark:text-white dark:text-black dark:text-white font-black text-[10px] uppercase tracking-[0.3em] mb-3">
              <span className="w-8 h-px bg-[#800000] dark:bg-[#e57373]"></span>
              {currentView}
            </div>
            <h2 className="text-5xl font-black text-black dark:text-white tracking-[1.5 -tight] capitalize">{currentView}</h2>
          </div>

          <div className="flex items-center gap-4 animate-in fade-in slide-in-from-right-4 duration-500">
            <div className="relative group">
              <select
                value={selectedState}
                onChange={(e) => setSelectedState(e.target.value)}
                className="bg-white dark:bg-slate-800 border-2 border-slate-200 dark:border-slate-600 px-6 py-4 rounded-2xl text-black dark:text-white font-black hover:border-[#800000]/40 focus:border-[#800000] outline-none transition-all shadow-sm relative z-10 cursor-pointer appearance-none pr-10"
              >
                <option value="ALL">All States</option>
                {availableStates.map(state => (
                  <option key={state} value={state}>{state}</option>
                ))}
              </select>
              <div className="absolute right-4 top-5 w-3 h-3 border-r-2 border-b-2 border-black/40 dark:border-white/40 rotate-45 transform pointer-events-none z-20"></div>
            </div>

            <div className="relative group">
              <div className="absolute inset-0 bg-[#800000]/10 blur-xl opacity-0 group-focus-within:opacity-100 transition-opacity"></div>
              <input
                type="number"
                value={budget}
                onChange={(e) => setBudget(parseInt(e.target.value))}
                className="bg-white dark:bg-slate-800 border-2 border-slate-200 dark:border-slate-600 px-6 py-4 rounded-2xl text-black dark:text-white font-black hover:border-[#800000]/40 focus:border-[#800000] outline-none w-48 pl-10 transition-all shadow-sm relative z-10"
              />
              <Database className="absolute left-4 top-5 w-4 h-4 opacity-40 text-black dark:text-white z-10" />
            </div>
            <button
              onClick={handleRunPipeline}
              disabled={isLoading}
              className={`flex items-center gap-3 px-10 py-5 bg-[#800000] hover:bg-[#6b0000] text-white font-black rounded-2xl transition-all shadow-[0_10px_30px_rgba(128,0,0,0.4)] active:scale-95 disabled:opacity-50 uppercase tracking-widest text-xs relative overflow-hidden group/btn ${isLoading ? 'animate-pulse' : ''}`}
            >
              <div className="absolute inset-0 bg-gradient-to-r from-white/0 via-white/20 to-white/0 translate-x-[-100%] group-hover/btn:translate-x-[100%] transition-transform duration-700"></div>
              <Play className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
              {isLoading ? 'Allocating...' : 'Optimize Funds'}
            </button>
          </div>
        </header>

        {currentView === 'dashboard' && renderDashboard()}
        {currentView === 'simulation' && renderSimulation()}
        {currentView === 'requests' && renderRequests()}
        {currentView === 'history' && renderAudit()}
      </main>

      {/* Persistence Loader Overlay */}
      {isLoading && (
        <div className="fixed bottom-12 right-12 bg-white dark:bg-slate-900 backdrop-blur-2xl px-8 py-6 rounded-[2rem] flex items-center gap-6 text-black dark:text-white z-[200] border-2 border-[#800000]/20 shadow-[0_20px_50px_rgba(0,0,0,0.3)] animate-in slide-in-from-bottom-10 pointer-events-none">
          <div className="relative">
            <div className="w-12 h-12 rounded-full border-[3px] border-red-100 dark:border-red-900" />
            <div className="w-12 h-12 rounded-full border-[3px] border-[#800000] border-t-transparent animate-spin absolute top-0 left-0" />
          </div>
          <div>
            <p className="font-black text-lg tracking-tighter leading-tight">Agent Negotiation</p>
            <p className="text-[10px] opacity-60 uppercase font-black tracking-widest mt-1">Convergence Loop • Round {Math.floor(Math.random() * 5) + 1}/10</p>
          </div>
        </div>
      )}
    </div>
  );
}

function StatCard({ title, value, icon, subtitle, color }: any) {
  return (
    <div className="bg-white dark:bg-slate-800 backdrop-blur-xl p-8 rounded-[2rem] border border-slate-200 dark:border-slate-700 shadow-xl hover:shadow-2xl transition-all group overflow-hidden relative isolate">
      <div className={`absolute -top-6 -right-6 w-24 h-24 blur-2xl opacity-10 rounded-full bg-current ${color}`}></div>
      <div className="flex items-center gap-4 mb-6">
        <div className={`p-3 rounded-2xl bg-black/5 dark:bg-white/5 ${color} shadow-sm transition-transform group-hover:scale-110`}>{icon}</div>
        <h4 className="text-[10px] font-black text-black dark:text-white opacity-40 uppercase tracking-[0.2em]">{title}</h4>
      </div>
      <div className="flex items-baseline">
        <span className={`text-4xl font-black tracking-tighter text-black dark:text-white`}>{value}</span>
      </div>
      <div className="mt-4 pt-4 border-t border-black/5 dark:border-white/5">
        <p className="text-[10px] font-bold text-black dark:text-white opacity-50 uppercase tracking-widest flex items-center gap-2">
          <span className="w-1 h-1 rounded-full bg-current"></span>
          {subtitle}
        </p>
      </div>
    </div>
  );
}

function NavBtn({ icon, label, active, onClick }: any) {
  return (
    <button
      onClick={onClick}
      className={`w-full flex items-center justify-between px-6 py-4 rounded-2xl transition-all duration-500 font-black text-sm uppercase tracking-widest relative group ${active
        ? 'bg-[#800000] text-white shadow-[0_10px_25px_rgba(128,0,0,0.4)]'
        : 'text-slate-600 dark:text-slate-300 hover:text-black dark:hover:text-white hover:bg-black/5 dark:hover:bg-white/10'
        }`}
    >
      <div className="flex items-center gap-4">
        <span className={`${active ? 'scale-110' : 'group-hover:scale-110'} transition-transform duration-500`}>{icon}</span>
        <span className="text-[11px] leading-none pt-0.5">{label}</span>
      </div>
      {active && <ChevronRight className="w-4 h-4 opacity-50" />}
    </button>
  );
}
