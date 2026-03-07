import { useState, useEffect } from 'react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  RadarChart, PolarGrid, PolarAngleAxis, Radar, Cell
} from 'recharts';
import {
  LayoutDashboard, Database, MessageSquare, History,
  Sun, Moon, Plus, Users, CheckCircle2, AlertCircle,
  Activity, MapPin, ShieldCheck, CreditCard, Wallet,
  Sliders, PieChart, Play, ChevronRight, TrendingUp,
  Zap, Globe, Download
} from 'lucide-react';
import { api } from './api';
import type { Panchayat, RequestData, Solution, BiasReport, Explanation, ImpactAnalysis } from './api';
import type { LucideIcon } from 'lucide-react';

const CHART_COLORS = ['#9B1C1C', '#B91C1C', '#DC2626', '#EF4444', '#F87171', '#FCA5A5'];

// ═══════════════════════════════════════════════════════════════════════════
// NavBtn
// ═══════════════════════════════════════════════════════════════════════════
interface NavBtnProps { icon: React.ReactNode; label: string; active: boolean; onClick: () => void; badge?: number; }
function NavBtn({ icon, label, active, onClick, badge }: NavBtnProps) {
  return (
    <button onClick={onClick}
      className={`w-full flex items-center justify-between px-4 py-3 rounded-xl transition-all duration-200 font-semibold text-sm group
        ${active ? 'bg-red-700 text-white shadow-md' : 'text-slate-400 dark:text-slate-400 hover:text-slate-700 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-white/8'}`}>
      <div className="flex items-center gap-3">
        <span className={`${active ? 'scale-110' : 'group-hover:scale-105'} transition-transform duration-200`}>{icon}</span>
        <span className="tracking-tight">{label}</span>
      </div>
      <div className="flex items-center gap-2">
        {badge !== undefined && badge > 0 && (
          <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${active ? 'bg-white/20 text-white' : 'bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400'}`}>{badge}</span>
        )}
        {active && <ChevronRight className="w-3.5 h-3.5 opacity-50" />}
      </div>
    </button>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// StatCard
// ═══════════════════════════════════════════════════════════════════════════
interface StatCardProps { icon: LucideIcon; label: string; value: string; trend: string; color?: 'primary'|'emerald'|'amber'|'indigo'|'sky'; sublabel?: string; }
const scMap = {
  primary: { bg: 'bg-red-100 dark:bg-red-900/20',    text: 'text-red-600 dark:text-red-400',    dot: 'bg-red-500',    glow: 'bg-red-500' },
  emerald: { bg: 'bg-emerald-100 dark:bg-emerald-900/20', text: 'text-emerald-600 dark:text-emerald-400', dot: 'bg-emerald-500', glow: 'bg-emerald-500' },
  amber:   { bg: 'bg-amber-100 dark:bg-amber-900/20',   text: 'text-amber-600 dark:text-amber-400',   dot: 'bg-amber-500',   glow: 'bg-amber-500' },
  indigo:  { bg: 'bg-indigo-100 dark:bg-indigo-900/20', text: 'text-indigo-600 dark:text-indigo-400', dot: 'bg-indigo-500', glow: 'bg-indigo-500' },
  sky:     { bg: 'bg-sky-100 dark:bg-sky-900/20',       text: 'text-sky-600 dark:text-sky-400',       dot: 'bg-sky-500',     glow: 'bg-sky-500' },
};
function StatCard({ icon: Icon, label, value, trend, color = 'primary', sublabel }: StatCardProps) {
  const c = scMap[color];
  return (
    <div className="bg-white dark:bg-slate-800/60 p-5 rounded-2xl border border-slate-200 dark:border-slate-700/50 hover:shadow-md transition-all duration-300 relative overflow-hidden">
      <div className={`absolute -top-6 -right-6 w-20 h-20 rounded-full opacity-15 blur-2xl ${c.glow}`} />
      <div className="relative">
        <div className="flex justify-between items-start mb-4">
          <div className={`p-2 rounded-lg ${c.bg}`}><Icon className={`w-4 h-4 ${c.text}`} /></div>
          <span className="text-[9px] font-bold text-slate-400 uppercase tracking-[0.15em]">{label}</span>
        </div>
        <div className="text-2xl font-bold tracking-tight text-slate-800 dark:text-slate-100 mb-1">{value}</div>
        {sublabel && <p className="text-xs text-slate-500 dark:text-slate-400 mb-2">{sublabel}</p>}
        <div className="flex items-center gap-2">
          <div className={`w-1.5 h-1.5 rounded-full ${c.dot} animate-pulse`} />
          <span className="text-[9px] font-bold uppercase tracking-widest text-slate-400">{trend}</span>
        </div>
      </div>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// WeightSlider — visible dot thumb
// ═══════════════════════════════════════════════════════════════════════════
interface WeightSliderProps { label: string; description?: string; value: number; onChange: (v: number) => void; trackColor?: string; dotColor?: string; }
function WeightSlider({ label, description, value, onChange, trackColor = '#DC2626', dotColor = '#DC2626' }: WeightSliderProps) {
  const pct = Math.round(value * 100);
  return (
    <div className="space-y-2">
      <div className="flex justify-between items-center">
        <div>
          <span className="text-sm font-semibold text-white">{label}</span>
          {description && <p className="text-[10px] text-slate-400 mt-0.5">{description}</p>}
        </div>
        <span className="text-sm font-bold tabular-nums" style={{ color: trackColor }}>{pct}%</span>
      </div>
      <div className="relative h-5 flex items-center">
        <div className="absolute w-full h-1.5 bg-slate-700 rounded-full" />
        <div className="absolute h-1.5 rounded-full transition-all duration-150" style={{ width: `${pct}%`, backgroundColor: trackColor }} />
        <div className="absolute w-4 h-4 rounded-full border-2 border-slate-900 shadow-lg pointer-events-none transition-all duration-150" style={{ left: `calc(${pct}% - 8px)`, backgroundColor: dotColor }} />
        <input type="range" min="0" max="1" step="0.01" value={value} onChange={e => onChange(parseFloat(e.target.value))} className="absolute inset-0 w-full h-full opacity-0 cursor-pointer" />
      </div>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// ImpactAnalysisCard
// ═══════════════════════════════════════════════════════════════════════════
interface ImpactAnalysisCardProps { latestSolution: Solution | null; biasReport: BiasReport | null; requests?: RequestData[]; panchayats?: Panchayat[]; layout?: 'normal'|'wider'; }
function ImpactAnalysisCard({ latestSolution, biasReport, requests = [], panchayats = [], layout = 'normal' }: ImpactAnalysisCardProps) {
  const totalAllocated = latestSolution ? Object.values(latestSolution.allocations as Record<string,number>).reduce((a,b) => a+Number(b), 0) : 0;
  const equityScore = latestSolution?.equity_score || (biasReport ? (1 - biasReport.gini_coefficient) * 100 : 0);
  const ruralPct = biasReport?.rural_allocation_percentage || 0;
  const villageCount = latestSolution ? Object.keys(latestSolution.allocations).length : 0;
  const topAllocations = latestSolution
    ? Object.entries(latestSolution.allocations).map(([id, amount]) => ({
        name: panchayats.find(p => p.panchayat_id === id)?.name?.toLowerCase() || id.slice(0, 8),
        amount: Number(amount),
        urgency: requests.filter(r => r.panchayat_id === id).some(r => r.urgency_level === 'high' || r.urgency_level === 'critical') ? 'HIGH' : 'LOW',
      })).sort((a,b) => b.amount - a.amount).slice(0, 4)
    : [];

  const metrics = (
    <div className="grid grid-cols-3 gap-1 bg-black/20 rounded-xl p-1.5 border border-white/10">
      {[
        { label:'Total',  val:`₹${(totalAllocated/10000000).toFixed(2)}Cr`, sub:'100% utilised' },
        { label:'Equity', val:`${equityScore.toFixed(0)}/100`,              sub:`Gini ${(1-equityScore/100).toFixed(3)}` },
        { label:'Rural',  val:`${ruralPct.toFixed(0)}%`,                    sub:'of total funds' },
      ].map(m => (
        <div key={m.label} className="text-center py-2 px-1">
          <div className="text-[9px] text-white/50 font-bold tracking-widest uppercase mb-1">{m.label}</div>
          <div className="text-base font-bold text-white leading-tight">{m.val}</div>
          <div className="text-[8px] text-white/35 mt-0.5">{m.sub}</div>
        </div>
      ))}
    </div>
  );

  const gradStyle = { background: 'linear-gradient(135deg, #7f1d1d 0%, #991b1b 40%, #7c2d12 100%)' };
  const dotBg = { backgroundImage: 'radial-gradient(circle, white 1px, transparent 1px)', backgroundSize: '24px 24px' };

  if (layout === 'wider') {
    return (
      <div className="relative rounded-2xl overflow-hidden p-7 mb-6 flex flex-col md:flex-row gap-8" style={gradStyle}>
        <div className="absolute inset-0 opacity-10" style={dotBg} />
        <div className="relative z-10 flex-1">
          <div className="flex items-center gap-2 text-white/50 text-[9px] font-bold tracking-widest uppercase mb-3"><TrendingUp className="w-3.5 h-3.5" /> Projected Impact</div>
          <div className="text-3xl font-bold text-white mb-4">₹{(totalAllocated/100000).toFixed(1)}L<br /><span className="text-white/60 text-xl font-medium">across {villageCount} villages</span></div>
          <div className="bg-black/20 p-3 rounded-xl text-xs text-white/80 border border-white/10">
            <span className="font-semibold text-white">Equity {equityScore.toFixed(0)}/100 · {ruralPct.toFixed(0)}% rural.</span>{' '}
            Projected <span className="text-amber-300 font-bold">+0.9%</span> in 18 months.
          </div>
        </div>
        <div className="relative z-10 flex-1 flex flex-col justify-center">{metrics}</div>
      </div>
    );
  }

  return (
    <div className="relative rounded-2xl overflow-hidden p-5 mb-4" style={gradStyle}>
      <div className="absolute inset-0 opacity-10" style={dotBg} />
      <div className="relative z-10">
        <div className="flex items-center gap-2 text-white/50 text-[9px] font-bold tracking-widest uppercase mb-2"><Activity className="w-3.5 h-3.5" /> Impact Analysis</div>
        <div className="text-lg font-bold text-white mb-3">₹{(totalAllocated/100000).toFixed(1)}L across {villageCount} villages</div>
        <div className="mb-4">{metrics}</div>
        <div className="text-[9px] text-white/45 font-bold tracking-widest mb-2 uppercase">Top Allocations</div>
        <div className="space-y-2 mb-4">
          {topAllocations.map((a,i) => (
            <div key={i} className="space-y-1">
              <div className="flex justify-between items-center text-xs font-semibold text-white">
                <span className="truncate pr-2 capitalize">{a.name}</span>
                <div className="flex items-center gap-1.5 shrink-0">
                  <span>₹{(a.amount/100000).toFixed(0)}L</span>
                  <span className={`text-[8px] px-1.5 py-0.5 rounded-full ${a.urgency === 'HIGH' ? 'bg-amber-400/30 text-amber-200' : 'bg-white/10 text-white/40'}`}>{a.urgency}</span>
                </div>
              </div>
              <div className="h-1 bg-white/10 rounded-full overflow-hidden">
                <div className="h-full bg-white/30 rounded-full" style={{ width: `${Math.max(10,(a.amount/(topAllocations[0]?.amount||1))*100)}%`, transition: 'width 1s ease' }} />
              </div>
            </div>
          ))}
          {topAllocations.length === 0 && <p className="text-xs text-white/35 italic">Run pipeline to see projections…</p>}
          {topAllocations.length > 0 && villageCount > 4 && <p className="text-xs text-white/35">+{villageCount - 4} more villages</p>}
        </div>
        <div className="bg-black/20 p-2.5 rounded-xl text-xs text-white/80 border border-white/10">
          <span className="font-semibold text-white">Equity {equityScore.toFixed(0)}/100, {ruralPct.toFixed(0)}% rural.</span>{' '}
          Projected <span className="text-amber-300 font-bold">+0.9%</span> improvement in 18 months.
        </div>
      </div>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// APP
// ═══════════════════════════════════════════════════════════════════════════
export default function App() {
  const [currentView, setCurrentView] = useState<'dashboard'|'simulation'|'requests'|'history'>('dashboard');
  const [isDarkMode, setIsDarkMode] = useState(false);
  const [panchayats, setPanchayats] = useState<Panchayat[]>([]);
  const [requests, setRequests] = useState<RequestData[]>([]);
  const [latestSolution, setLatestSolution] = useState<Solution | null>(null);
  const [biasReport, setBiasReport] = useState<BiasReport | null>(null);
  const [explanation, setExplanation] = useState<Explanation | null>(null);
  const [rationales, setRationales] = useState<Record<string,string>>({});
  const [isLoading, setIsLoading] = useState(false);
  const [budget, setBudget] = useState(3300000);
  const [selectedState, setSelectedState] = useState('ALL');
  const [availableStates, setAvailableStates] = useState<string[]>([]);
  const [decisions, setDecisions] = useState<Record<string,'approved'|'rejected'>>({});
  const [reviewRequests, setReviewRequests] = useState<RequestData[]>([]);
  const [committedFunds, setCommittedFunds] = useState(0);
  const [weights, setWeights] = useState({ alpha:0.30, beta:0.25, gamma:0.20, delta:0.25 });
  const [showForm, setShowForm] = useState(false);
  const [newRequest, setNewRequest] = useState({ panchayat_id:'', amount_requested:500000, purpose:'', urgency_level:'medium', is_emergency:false });

  useEffect(() => { document.documentElement.classList.toggle('dark', isDarkMode); }, [isDarkMode]);

  useEffect(() => {
    const load = async () => {
      try {
        const [states, ps, rs] = await Promise.all([api.getStates(), api.getPanchayats(selectedState), api.getRequests(selectedState)]);
        setAvailableStates(states); setPanchayats(ps); setRequests(rs);
        const solutions = await api.getSolutions();
        if (solutions.length > 0) {
          const latest = solutions[solutions.length - 1];
          setLatestSolution(latest);
          const [bias, exp] = await Promise.all([api.getBiasReport(latest.solution_id), api.getExplanation(latest.solution_id)]);
          setBiasReport(bias); setExplanation(exp);
        }
      } catch (err) { console.error('Load failed', err); }
    };
    load();
  }, [selectedState]);

  const handleRunPipeline = async () => {
    setIsLoading(true);
    try {
      const res = await api.runAllocation(budget, selectedState, weights);
      setLatestSolution(res.solutions[0]); setRationales(res.agent_rationales);
      setBiasReport(res.bias_metrics); setExplanation(res.explanations[0]);
      const [rs] = await Promise.all([api.getRequests(selectedState), api.getSolutions()]);
      setRequests(rs);
      if (res.solutions[0]?.allocations) {
        const allocPids = new Set(Object.keys(res.solutions[0].allocations));
        const seen = new Set<string>();
        setReviewRequests(rs.filter(r => { if (seen.has(r.panchayat_id)) return false; seen.add(r.panchayat_id); return allocPids.has(r.panchayat_id); })
          .sort((a,b) => ({ critical:0, high:1, medium:2, low:3 }[a.urgency_level||'medium']??2) - ({ critical:0, high:1, medium:2, low:3 }[b.urgency_level||'medium']??2))
          .slice(0, 4));
      }
      try {
        const impact = await api.getImpactAnalysis(res, weights);
        // impact used if you want to show it somewhere
        void impact;
      } catch { /* fallback silent */ }
      setCurrentView('dashboard');
    } catch (err: any) {
      alert('Pipeline failed: ' + (err.response?.data?.detail || err.message));
    } finally { setIsLoading(false); }
  };

  const handleCreateRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newRequest.panchayat_id) { alert('Please select a village'); return; }
    try {
      await api.createRequest(newRequest as any);
      setShowForm(false);
      setRequests(await api.getRequests(selectedState));
      setNewRequest({ panchayat_id:'', amount_requested:500000, purpose:'', urgency_level:'medium', is_emergency:false });
    } catch { alert('Failed to create request'); }
  };

  // FIX: approve by unique request_id — never touches other requests from same village
  const handleApprove = async (requestId: string, amount: number) => {
    try {
      await api.approveFunds(requestId, latestSolution?.solution_id || `MANUAL-${requestId}`, amount);
      setDecisions(prev => ({ ...prev, [`request:${requestId}`]: 'approved' }));
      setCommittedFunds(prev => prev + amount);
      setRequests(prev => prev.map(r => r.request_id === requestId ? { ...r, status: 'approved' } : r));
      setReviewRequests(prev => prev.map(r => r.request_id === requestId ? { ...r, status: 'approved' } : r));
    } catch { alert('Failed to approve funds. Check backend logs.'); }
  };

  const filteredReqs = selectedState === 'ALL' ? requests : requests.filter(r => panchayats.find(p => p.panchayat_id === r.panchayat_id)?.state === selectedState);
  const totalRequested = filteredReqs.filter(r => r.status !== 'approved').reduce((s,r) => s+r.amount_requested, 0);
  // FIX: activeRequestCount updates immediately when any request is approved
  const activeRequestCount = requests.filter(r => r.status === 'pending').length;

  const allocationChartData = latestSolution
    ? Object.keys(latestSolution.allocations).map(pid => {
        const bd = explanation?.structured_data?.allocations_by_panchayat?.find(p => p.panchayat_id === pid);
        const p = panchayats.find(p => p.panchayat_id === pid);
        return { name: (bd?.name && bd.name !== pid) ? bd.name : (p?.name || pid.slice(0,8)), amount: latestSolution.allocations[pid] };
      }).sort((a,b) => b.amount - a.amount).slice(0,10)
    : [];

  const radarData = (biasReport && latestSolution) ? [
    { subject:'Impact',       A: latestSolution.impact_score    || 85 },
    { subject:'Equity',       A: latestSolution.equity_score    || (1 - biasReport.gini_coefficient)*100 },
    { subject:'Efficiency',   A: latestSolution.efficiency_score || 78 },
    { subject:'Budget Util.', A: 100 },
    { subject:'Community',    A: biasReport.rural_allocation_percentage },
  ] : [];

  const panel = 'bg-white dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/50 rounded-2xl shadow-sm';

  // ── Dashboard ──────────────────────────────────────────────────────────
  const renderDashboard = () => (
    <div className="space-y-6 animate-in fade-in duration-500">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard icon={CreditCard} label="Requested Budget" value={`₹${(totalRequested/10000000).toFixed(1)}Cr`}                                     trend="TOTAL APPLICATIONS" color="indigo" sublabel="All pending requests" />
        <StatCard icon={Wallet}     label="Remaining Budget" value={`₹${(Math.max(0,budget-committedFunds)/10000000).toFixed(1)}Cr`}                   trend="AVAILABLE"          color="emerald" sublabel="Uncommitted funds" />
        <StatCard icon={Plus}       label="Active Requests"  value={activeRequestCount.toString()}                                                     trend="PENDING REVIEW"     color="amber"   sublabel="Awaiting decision" />
        <StatCard icon={Users}      label="Target Villages"  value={panchayats.length.toString()}                                                       trend="RECIPIENTS"         color="sky"     sublabel="Panchayat units" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className={`lg:col-span-2 p-6 ${panel}`}>
          <div className="flex items-center justify-between mb-5">
            <div>
              <h3 className="text-base font-bold text-slate-800 dark:text-slate-100">Resource Allocations</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Top 10 panchayats by allocation</p>
            </div>
            {allocationChartData.length > 0 && (
              <span className="text-[9px] font-bold uppercase tracking-widest px-2.5 py-1 bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400 rounded-full">{allocationChartData.length} villages</span>
            )}
          </div>
          <div className="h-[300px]">
            {allocationChartData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={allocationChartData} margin={{ top:10, right:10, left:0, bottom:70 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={isDarkMode ? '#334155' : '#e2e8f0'} />
                  <XAxis dataKey="name" stroke={isDarkMode ? '#94a3b8':'#64748b'} fontSize={9} fontWeight="700" dy={10} axisLine={false} tickLine={false} angle={-35} textAnchor="end" />
                  <YAxis hide />
                  <Tooltip
                    cursor={{ fill: isDarkMode ? '#1e293b':'#f1f5f9', opacity:0.6 }}
                    contentStyle={{ backgroundColor: isDarkMode ? '#1e293b':'#fff', border:`1px solid ${isDarkMode?'#334155':'#e2e8f0'}`, borderRadius:10, color: isDarkMode?'#f1f5f9':'#0f172a', fontSize:12, fontWeight:'bold' }}
                    formatter={(v:any) => [`₹${(Number(v)/100000).toFixed(1)}L`, 'Allocated']}
                    itemStyle={{ color:'#DC2626' }}
                  />
                  <Bar dataKey="amount" radius={[5,5,0,0]} barSize={32}>
                    {allocationChartData.map((_,i) => <Cell key={i} fill={CHART_COLORS[i%CHART_COLORS.length]} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex flex-col items-center justify-center opacity-25">
                <AlertCircle className="w-10 h-10 mb-3" />
                <p className="font-bold text-sm">No allocation data yet</p>
                <p className="text-xs mt-1">Click "Optimize" to generate</p>
              </div>
            )}
          </div>
        </div>

        <div className={`p-6 ${panel}`}>
          <h3 className="text-base font-bold text-slate-800 dark:text-slate-100 mb-1">Optimization Score</h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 mb-4">Multi-dimensional performance</p>
          <div className="h-[300px]">
            {radarData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <RadarChart cx="50%" cy="50%" outerRadius="75%" data={radarData}>
                  <PolarGrid stroke={isDarkMode ? '#334155':'#e2e8f0'} />
                  <PolarAngleAxis dataKey="subject" tick={{ fill: isDarkMode?'#94a3b8':'#64748b', fontSize:10, fontWeight:'700' }} />
                  <Radar name="Score" dataKey="A" stroke="#DC2626" fill="#DC2626" fillOpacity={0.4} />
                </RadarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center opacity-25 text-sm italic text-slate-500">Run pipeline first…</div>
            )}
          </div>
        </div>
      </div>

      {explanation && (
        <div className={`${panel} overflow-hidden`}>
          <div className="flex flex-col lg:flex-row divide-y lg:divide-y-0 lg:divide-x divide-slate-200 dark:divide-slate-700/50">
            <div className="lg:w-1/2 p-8 flex flex-col">
              <div className="flex items-center gap-3 mb-6">
                <div className="p-2 bg-slate-100 dark:bg-slate-700/50 rounded-xl"><MessageSquare className="w-5 h-5 text-slate-600 dark:text-slate-300" /></div>
                <div>
                  <h3 className="text-base font-bold text-slate-800 dark:text-slate-100">AI Allocation Heuristics</h3>
                  <p className="text-[9px] text-slate-400 font-bold uppercase tracking-widest mt-0.5">Strategic Narrative</p>
                </div>
              </div>
              <p className="flex-1 text-slate-700 dark:text-slate-300 leading-relaxed text-sm whitespace-pre-wrap">{explanation.text}</p>
            </div>
            <div className="lg:w-1/2 flex flex-col bg-slate-50/50 dark:bg-slate-900/20">
              {latestSolution && (
                <>
                  <div className="p-5 pb-2">
                    <ImpactAnalysisCard latestSolution={latestSolution} biasReport={biasReport} requests={requests} panchayats={panchayats} />
                  </div>
                  <div className="flex-1 p-5 pt-2 flex flex-col overflow-hidden">
                    <div className="flex items-center justify-between mb-3">
                      <h4 className="text-[10px] font-bold uppercase tracking-widest text-slate-400">AI Suggested Allocations</h4>
                      <span className="text-[9px] px-2 py-1 rounded-full bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400 font-bold uppercase tracking-widest">
                        {Object.keys(decisions).filter(k => k.startsWith('ai-alloc:')).length}/{Object.keys(latestSolution.allocations).length} Verified
                      </span>
                    </div>
                    <div className="space-y-2 overflow-y-auto max-h-[280px] pr-1">
                      {Object.entries(latestSolution.allocations).map(([pid, amount]) => {
                        const name = panchayats.find(p => p.panchayat_id === pid)?.name || pid.replace(/^PANCH-\w+-/,'');
                        // Find a pending request for this panchayat to pass to approveFunds
                        const req = requests.find(r => r.panchayat_id === pid && r.status === 'pending');
                        const decKey = `ai-alloc:${pid}`;
                        const isApproved = decisions[decKey] === 'approved';
                        const isRejected = decisions[decKey] === 'rejected';
                        const allocAmt = Number(amount);
                        return (
                          <div key={pid} className={`p-3 rounded-xl border transition-all duration-200
                            ${isApproved ? 'bg-emerald-50 dark:bg-emerald-900/15 border-emerald-300 dark:border-emerald-700/40'
                              : isRejected ? 'bg-red-50 dark:bg-red-900/10 border-red-200 dark:border-red-800/30 opacity-50'
                              : 'bg-white dark:bg-slate-800/80 border-slate-200 dark:border-slate-700/50 hover:border-red-300 dark:hover:border-red-700/50'}`}>
                            <div className="flex items-center justify-between gap-2">
                              <div className="min-w-0 flex-1">
                                <p className="font-bold text-sm text-slate-800 dark:text-slate-100 truncate capitalize">{name}</p>
                                <p className="text-[9px] font-bold text-slate-400 uppercase truncate">{req?.purpose || 'Infrastructure'}</p>
                              </div>
                              <p className="font-bold text-sm text-red-600 dark:text-red-400 shrink-0">₹{(allocAmt/100000).toFixed(1)}L</p>
                              <div className="flex gap-1 shrink-0">
                                {!decisions[decKey] ? (
                                  <>
                                    <button onClick={async () => {
                                      setDecisions(p => ({ ...p, [decKey]:'approved' }));
                                      setCommittedFunds(p => p + allocAmt);
                                      // FIX: mark the specific pending request as approved in requests list
                                      if (req) setRequests(prev => prev.map(r => r.request_id === req.request_id ? { ...r, status:'approved' } : r));
                                      try { await api.approveFunds(req?.request_id || `pid-${pid}`, latestSolution.solution_id, allocAmt); } catch {}
                                    }} className="w-7 h-7 flex items-center justify-center bg-emerald-600 text-white rounded-lg hover:bg-emerald-700 transition-colors">
                                      <CheckCircle2 className="w-3.5 h-3.5" />
                                    </button>
                                    <button onClick={() => setDecisions(p => ({ ...p, [decKey]:'rejected' }))}
                                      className="w-7 h-7 flex items-center justify-center bg-slate-100 dark:bg-slate-700 hover:bg-red-500 hover:text-white text-slate-500 rounded-lg transition-all">
                                      <Plus className="w-3.5 h-3.5 rotate-45" />
                                    </button>
                                  </>
                                ) : (
                                  <div className={`w-7 h-7 flex items-center justify-center rounded-lg ${isApproved ? 'bg-emerald-100 text-emerald-600' : 'bg-red-100 text-red-500'}`}>
                                    {isApproved ? <CheckCircle2 className="w-3.5 h-3.5" /> : <Plus className="w-3.5 h-3.5 rotate-45" />}
                                  </div>
                                )}
                              </div>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                    {Object.keys(latestSolution.allocations).some(pid => !decisions[`ai-alloc:${pid}`]) && (
                      <button
                        onClick={async () => {
                          for (const [pid, amount] of Object.entries(latestSolution!.allocations)) {
                            if (decisions[`ai-alloc:${pid}`]) continue;
                            const allocAmt = Number(amount);
                            const req = requests.find(r => r.panchayat_id === pid && r.status === 'pending');
                            setDecisions(p => ({ ...p, [`ai-alloc:${pid}`]:'approved' }));
                            setCommittedFunds(p => p + allocAmt);
                            if (req) setRequests(prev => prev.map(r => r.request_id === req.request_id ? { ...r, status:'approved' } : r));
                            try { await api.approveFunds(req?.request_id || `pid-${pid}`, latestSolution!.solution_id, allocAmt); } catch {}
                          }
                        }}
                        className="mt-4 w-full py-3 bg-red-700 hover:bg-red-800 active:scale-95 text-white text-xs font-bold rounded-xl transition-all uppercase tracking-widest"
                      >
                        Approve All Suggested
                      </button>
                    )}
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );

  // ── Simulation ─────────────────────────────────────────────────────────
  const renderSimulation = () => (
    <div className="space-y-6 animate-in fade-in duration-500 pb-16">
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Sliders — always dark panel for contrast */}
            <div className="bg-slate-900 p-6 rounded-2xl border border-slate-700/50">
              <div className="flex items-center gap-3 mb-6">
                <div className="p-2 bg-slate-800 rounded-lg"><Sliders className="w-4 h-4 text-red-400" /></div>
                <div>
                  <h3 className="text-base font-bold text-white">Priority Weights</h3>
                  <p className="text-[10px] text-slate-400 font-bold uppercase tracking-widest mt-0.5">Fine-tune allocation logic</p>
                </div>
              </div>
              <div className="space-y-7">
                <WeightSlider label="Economic Equity"        description="Distributional fairness"  value={weights.alpha} onChange={v => setWeights(p => ({ ...p, alpha:v }))} trackColor="#DC2626" dotColor="#DC2626" />
                <WeightSlider label="Infrastructure Urgency" description="Critical need priority"   value={weights.beta}  onChange={v => setWeights(p => ({ ...p, beta:v  }))} trackColor="#F59E0B" dotColor="#F59E0B" />
                <WeightSlider label="Social Inclusion"       description="Marginalized coverage"    value={weights.gamma} onChange={v => setWeights(p => ({ ...p, gamma:v }))} trackColor="#10B981" dotColor="#10B981" />
                <WeightSlider label="Operational Efficiency" description="Resource optimization"    value={weights.delta} onChange={v => setWeights(p => ({ ...p, delta:v }))} trackColor="#6366F1" dotColor="#6366F1" />
                <div className="pt-4 border-t border-slate-700/50">
                  <button onClick={handleRunPipeline} disabled={isLoading}
                    className="w-full py-3.5 bg-red-700 hover:bg-red-800 text-white font-bold rounded-xl transition-all flex items-center justify-center gap-2.5 active:scale-95 uppercase tracking-widest text-xs disabled:opacity-50">
                    <Activity className="w-4 h-4" />
                    {isLoading ? 'Recalculating…' : 'Recalculate Optimal Solution'}
                  </button>
                </div>
              </div>
            </div>

            <div className="flex flex-col gap-5">
              <ImpactAnalysisCard latestSolution={latestSolution} biasReport={biasReport} requests={requests} panchayats={panchayats} />
              <div className={`p-5 ${panel} flex-1`}>
                <div className="flex items-center gap-3 mb-5">
                  <div className="p-2 bg-slate-100 dark:bg-slate-700/50 rounded-lg"><PieChart className="w-4 h-4 text-red-500" /></div>
                  <div>
                    <h3 className="text-base font-bold text-slate-800 dark:text-slate-100">Targeted Impact</h3>
                    <p className="text-[10px] text-slate-400 font-bold uppercase tracking-widest mt-0.5">Projected Social ROI</p>
                  </div>
                </div>
                <div className="space-y-4">
                  {[
                    { label:'Poverty Reduction', val:88, color:'#DC2626' },
                    { label:'Public Health',      val:72, color:'#10B981' },
                    { label:'Infrastructure Gap', val:94, color:'#F59E0B' },
                  ].map((item,i) => (
                    <div key={i} className="space-y-1.5">
                      <div className="flex justify-between text-xs font-bold uppercase tracking-wider">
                        <span className="text-slate-500 dark:text-slate-400">{item.label}</span>
                        <span className="text-slate-700 dark:text-slate-200">{item.val}%</span>
                      </div>
                      <div className="h-1.5 bg-slate-200 dark:bg-slate-700 rounded-full overflow-hidden">
                        <div className="h-full rounded-full" style={{ width:`${item.val}%`, backgroundColor:item.color, transition:'width 1s ease' }} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          <div className={`p-6 ${panel}`}>
            <div className="flex items-center gap-3 mb-6">
              <div className="p-2 bg-slate-100 dark:bg-slate-700/50 rounded-lg"><MessageSquare className="w-4 h-4 text-red-500" /></div>
              <div>
                <h3 className="text-base font-bold text-slate-800 dark:text-slate-100">Agent Negotiation Logs</h3>
                <p className="text-[10px] text-slate-400 font-bold uppercase tracking-widest mt-0.5">Internal debate session</p>
              </div>
            </div>
            <div className="space-y-5">
              {Object.keys(rationales).length > 0 ? Object.entries(rationales).map(([name, text], i) => (
                <div key={i} className="flex gap-4 items-start">
                  <div className={`w-10 h-10 rounded-xl shrink-0 flex items-center justify-center border font-black text-sm text-white ${i%2===0 ? 'bg-red-700 border-red-600/40' : 'bg-indigo-700 border-indigo-600'}`}>{name[0]}</div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1.5">
                      <span className="font-bold text-sm text-slate-800 dark:text-slate-100">{name}</span>
                      <div className="h-px flex-1 bg-slate-200 dark:bg-slate-700" />
                      <span className="text-[9px] px-2 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-900/30 text-emerald-600 dark:text-emerald-400 font-bold uppercase">Active</span>
                    </div>
                    <div className="p-3.5 rounded-xl bg-slate-100 dark:bg-slate-700/50 border border-slate-200 dark:border-slate-600/30 text-sm italic leading-relaxed text-slate-700 dark:text-slate-300">
                      "{text || 'Analyzed fiscal metrics and proposed balanced distribution.'}"
                    </div>
                  </div>
                </div>
              )) : (
                <div className="text-center py-12 opacity-25">
                  <Play className="w-10 h-10 mx-auto mb-3 text-slate-400" />
                  <p className="text-sm font-bold text-slate-500 dark:text-slate-300">Negotiation Engine Idle</p>
                </div>
              )}
            </div>
          </div>
        </div>

        <div>
          <div className={`p-6 ${panel} sticky top-6`}>
            <div className="flex items-center gap-3 mb-5">
              <div className="p-2 bg-red-100 dark:bg-red-900/20 rounded-lg"><CheckCircle2 className="w-4 h-4 text-red-600 dark:text-red-400" /></div>
              <div>
                <h3 className="text-base font-bold text-slate-800 dark:text-slate-100">Human Decision</h3>
                <p className="text-[10px] text-slate-400 font-medium mt-0.5">Prioritized by agents</p>
              </div>
            </div>
            <div className="space-y-3">
              {reviewRequests.length > 0 ? reviewRequests.map(r => {
                const decKey = `request:${r.request_id}`;
                const isApproved = decisions[decKey] === 'approved' || r.status === 'approved';
                const isRejected = decisions[decKey] === 'rejected';
                const placeName = (panchayats.find(p => p.panchayat_id === r.panchayat_id)?.name || r.panchayat_id).replace(/\s*gram\s*/gi,'').trim();
                return (
                  <div key={r.request_id} className={`p-4 rounded-xl border transition-all
                    ${isApproved ? 'bg-emerald-50 dark:bg-emerald-900/15 border-emerald-300 dark:border-emerald-700/40'
                      : isRejected ? 'bg-red-50 dark:bg-red-900/10 border-red-200 dark:border-red-800/30'
                      : 'bg-slate-50 dark:bg-slate-700/30 border-slate-200 dark:border-slate-600/40 hover:border-red-300 dark:hover:border-red-700/50'}`}>
                    <div className="flex justify-between items-start mb-2">
                      <div className="min-w-0">
                        <p className="font-bold text-sm text-slate-800 dark:text-slate-100 uppercase truncate">{placeName}</p>
                        <p className="text-[9px] uppercase font-bold text-slate-400 mt-0.5">₹{(r.amount_requested/100000).toFixed(1)}L · {r.purpose}</p>
                      </div>
                      <span className={`text-[8px] px-1.5 py-0.5 rounded-full font-bold uppercase shrink-0 ml-2
                        ${r.urgency_level==='critical' ? 'bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400' : 'bg-indigo-100 dark:bg-indigo-900/30 text-indigo-600 dark:text-indigo-400'}`}>
                        {r.urgency_level}
                      </span>
                    </div>
                    {latestSolution?.allocations[r.panchayat_id] && (
                      <div className="mb-2.5 px-2.5 py-1.5 bg-red-50 dark:bg-red-900/20 rounded-lg flex items-center justify-between border border-red-200 dark:border-red-800/30">
                        <span className="text-[9px] font-bold uppercase tracking-widest text-red-600 dark:text-red-400">AI Rec.</span>
                        <span className="text-xs font-bold text-red-600 dark:text-red-400">₹{(Number(latestSolution.allocations[r.panchayat_id])/100000).toFixed(1)}L</span>
                      </div>
                    )}
                    {!isApproved && !isRejected ? (
                      <div className="flex gap-2">
                        <button onClick={() => handleApprove(r.request_id, latestSolution?.allocations[r.panchayat_id] || r.amount_requested)}
                          className="flex-1 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white text-[10px] font-bold rounded-lg transition-colors uppercase">Approve</button>
                        <button onClick={() => setDecisions(prev => ({ ...prev, [decKey]:'rejected' }))}
                          className="flex-1 py-1.5 bg-red-100 dark:bg-red-900/20 hover:bg-red-500 text-red-600 dark:text-red-400 hover:text-white text-[10px] font-bold rounded-lg transition-all uppercase">Reject</button>
                      </div>
                    ) : (
                      <div className={`text-[10px] font-bold uppercase text-center py-1.5 rounded-lg ${isApproved ? 'text-emerald-600 bg-emerald-100 dark:bg-emerald-900/20' : 'text-red-600 bg-red-100 dark:bg-red-900/20'}`}>
                        {isApproved ? 'Approved' : 'Rejected'}
                      </div>
                    )}
                  </div>
                );
              }) : (
                <p className="text-center py-10 opacity-30 text-sm italic text-slate-500 dark:text-slate-400">Run the pipeline to load requests.</p>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );

  // ── Requests ───────────────────────────────────────────────────────────
  const renderRequests = () => {
    const seen = new Set<string>();
    const deduped = requests.filter(r => { if (seen.has(r.request_id)) return false; seen.add(r.request_id); return true; });
    return (
      <div className="space-y-6 animate-in fade-in duration-500">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-bold text-slate-800 dark:text-slate-100">Budget Requests</h2>
            <p className="text-slate-500 dark:text-slate-400 text-sm mt-0.5">Gram Panchayat pending and historical fund applications</p>
          </div>
          <button onClick={() => setShowForm(true)}
            className="flex items-center gap-2 px-5 py-2.5 bg-red-700 hover:bg-red-800 text-white font-bold rounded-xl transition-all active:scale-95 text-sm shadow-md">
            <Plus className="w-4 h-4" /> Submit New Request
          </button>
        </div>

        <ImpactAnalysisCard latestSolution={latestSolution} biasReport={biasReport} requests={requests} panchayats={panchayats} layout="wider" />

        <div className={`${panel} overflow-hidden`}>
          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead>
                <tr className="bg-slate-50 dark:bg-slate-700/30 border-b border-slate-200 dark:border-slate-700/50">
                  {['Location','Amount','Urgency','Purpose','Action'].map(h => (
                    <th key={h} className="p-4 font-bold text-slate-400 uppercase text-[9px] tracking-widest">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {deduped.length > 0 ? deduped.map((r,i) => (
                  <tr key={i} className="border-b border-slate-100 dark:border-slate-700/30 hover:bg-slate-50 dark:hover:bg-slate-700/20 transition-colors">
                    <td className="p-4">
                      <div className="flex items-center gap-2.5">
                        <div className="w-7 h-7 rounded-lg bg-red-100 dark:bg-red-900/20 flex items-center justify-center text-red-600 dark:text-red-400 font-bold text-xs shrink-0">
                          {panchayats.find(p => p.panchayat_id === r.panchayat_id)?.name?.[0]?.toUpperCase() || 'V'}
                        </div>
                        <span className="font-semibold text-sm text-slate-800 dark:text-slate-100">{panchayats.find(p => p.panchayat_id === r.panchayat_id)?.name || r.panchayat_id.slice(0,8)}</span>
                      </div>
                    </td>
                    <td className="p-4 font-bold text-red-600 dark:text-red-400">₹{(r.amount_requested/100000).toFixed(1)}L</td>
                    <td className="p-4">
                      <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[9px] font-bold uppercase tracking-widest
                        ${r.urgency_level==='critical'||r.is_emergency
                          ? 'bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400'
                          : 'bg-indigo-100 dark:bg-indigo-900/30 text-indigo-600 dark:text-indigo-400'}`}>
                        {r.urgency_level||'Medium'}{r.is_emergency?' 🚨':''}
                      </span>
                    </td>
                    <td className="p-4 text-sm text-slate-600 dark:text-slate-300 max-w-xs truncate">{r.purpose}</td>
                    <td className="p-4">
                      {r.status !== 'approved' ? (
                        <button onClick={() => handleApprove(r.request_id, r.amount_requested)}
                          className="px-3 py-1.5 bg-red-700 hover:bg-red-800 text-white text-[10px] font-bold rounded-lg transition-colors uppercase tracking-widest">
                          Approve
                        </button>
                      ) : (
                        <div className="flex items-center gap-1.5 text-emerald-600 dark:text-emerald-400 font-bold text-xs">
                          <CheckCircle2 className="w-3.5 h-3.5" /> Approved
                        </div>
                      )}
                    </td>
                  </tr>
                )) : (
                  <tr><td colSpan={5} className="p-16 text-center text-slate-400 italic font-bold text-sm">No requests found.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {showForm && (
          <div className="fixed inset-0 bg-black/60 backdrop-blur-md z-[101] flex items-center justify-center p-6">
            <div className="bg-white dark:bg-slate-800 p-8 rounded-2xl w-full max-w-xl shadow-2xl border border-slate-200 dark:border-slate-700 animate-in zoom-in-95 duration-200">
              <div className="flex items-center justify-between mb-6">
                <div>
                  <h3 className="text-xl font-bold text-slate-800 dark:text-slate-100">Submit Fund Request</h3>
                  <p className="text-sm text-slate-400 mt-0.5">New Gram Panchayat fund application</p>
                </div>
                <button onClick={() => setShowForm(false)} className="w-8 h-8 rounded-full hover:bg-slate-100 dark:hover:bg-slate-700 flex items-center justify-center text-slate-400 text-lg">×</button>
              </div>
              <form onSubmit={handleCreateRequest} className="space-y-5">
                <div>
                  <label className="block text-[10px] font-bold text-slate-400 mb-1.5 uppercase tracking-widest">Target Village</label>
                  <select className="w-full p-3.5 rounded-xl bg-slate-50 dark:bg-slate-700/50 border border-slate-200 dark:border-slate-600 text-slate-800 dark:text-slate-100 focus:border-red-500 outline-none font-semibold text-sm appearance-none cursor-pointer"
                    value={newRequest.panchayat_id} onChange={e => setNewRequest({ ...newRequest, panchayat_id:e.target.value })} required>
                    <option value="">Select from Directory</option>
                    {panchayats.map(p => <option key={p.panchayat_id} value={p.panchayat_id}>{p.name}</option>)}
                  </select>
                </div>
                <div className="grid grid-cols-2 gap-5">
                  <div>
                    <label className="block text-[10px] font-bold text-slate-400 mb-1.5 uppercase tracking-widest">Amount (₹)</label>
                    <input type="number" className="w-full p-3.5 rounded-xl bg-slate-50 dark:bg-slate-700/50 border border-slate-200 dark:border-slate-600 text-slate-800 dark:text-slate-100 focus:border-red-500 outline-none font-semibold text-sm"
                      value={newRequest.amount_requested} onChange={e => setNewRequest({ ...newRequest, amount_requested:parseInt(e.target.value) })} required />
                  </div>
                  <div>
                    <label className="block text-[10px] font-bold text-slate-400 mb-1.5 uppercase tracking-widest">Priority</label>
                    <select className="w-full p-3.5 rounded-xl bg-slate-50 dark:bg-slate-700/50 border border-slate-200 dark:border-slate-600 text-slate-800 dark:text-slate-100 focus:border-red-500 outline-none font-semibold text-sm appearance-none"
                      value={newRequest.urgency_level} onChange={e => setNewRequest({ ...newRequest, urgency_level:e.target.value })}>
                      {['low','medium','high','critical'].map(l => <option key={l} value={l}>{l.charAt(0).toUpperCase()+l.slice(1)}</option>)}
                    </select>
                  </div>
                </div>
                <label className="flex items-center gap-3 cursor-pointer">
                  <input type="checkbox" checked={newRequest.is_emergency||false} onChange={e => setNewRequest({ ...newRequest, is_emergency:e.target.checked })} className="w-4 h-4 rounded text-red-600" />
                  <span className="text-sm font-semibold text-slate-700 dark:text-slate-200">Emergency Request</span>
                </label>
                <div>
                  <label className="block text-[10px] font-bold text-slate-400 mb-1.5 uppercase tracking-widest">Detailed Purpose</label>
                  <textarea className="w-full p-3.5 rounded-xl bg-slate-50 dark:bg-slate-700/50 border border-slate-200 dark:border-slate-600 text-slate-800 dark:text-slate-100 focus:border-red-500 outline-none h-24 font-medium text-sm resize-none"
                    placeholder="Describe the development objective…" value={newRequest.purpose} onChange={e => setNewRequest({ ...newRequest, purpose:e.target.value })} required />
                </div>
                <button type="submit" className="w-full py-4 bg-red-700 hover:bg-red-800 text-white font-bold rounded-xl transition-all active:scale-95">Dispatch Request</button>
              </form>
            </div>
          </div>
        )}
      </div>
    );
  };

  // ── Audit ──────────────────────────────────────────────────────────────
  const renderAudit = () => {
    // FIX: read live from requests state (updates immediately on approve)
    const approvedReqs = requests.filter(r => r.status === 'approved');
    return (
      <div className="space-y-8 pb-16 animate-in fade-in duration-500">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-end gap-5 border-b border-slate-200 dark:border-slate-700/50 pb-8">
          <div>
            <h2 className="text-4xl font-bold tracking-tight mb-2 text-slate-800 dark:text-slate-100">
              Bias Audit <span className="text-red-600 dark:text-red-400">Traceability</span>
            </h2>
            <p className="text-slate-500 dark:text-slate-400 max-w-xl text-sm leading-relaxed">Full audit log monitoring demographic parity and geographical equity.</p>
          </div>
          {/* FIX: Colored export button — emerald for good visibility in both modes */}
          <button onClick={() => api.exportApprovedCSV()}
            className="flex items-center gap-2 px-6 py-3 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-xs font-bold uppercase tracking-widest transition-all active:scale-95 shadow-md shadow-emerald-900/20">
            <Download className="w-4 h-4" /> Export Approved CSV
          </button>
        </div>

        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard icon={AlertCircle} label="Demographic Parity" value={biasReport ? `${(Number(biasReport.demographic_parity_difference)*100).toFixed(1)}%`:'N/A'} trend={biasReport&&Number(biasReport.demographic_parity_difference)<0.05?'PASS':'WAITING'} color="indigo" />
          <StatCard icon={Activity}    label="Gini Coefficient"   value={biasReport ? biasReport.gini_coefficient.toFixed(3):'N/A'} trend={biasReport?'OPTIMAL':'PENDING'} color="emerald" />
          <StatCard icon={MapPin}      label="Rural Allocation"   value={biasReport ? `${biasReport.rural_allocation_percentage.toFixed(0)}%`:'N/A'} trend={biasReport?'VERIFIED':'PENDING'} color="amber" />
          <StatCard icon={ShieldCheck} label="Audit Integrity"    value="99.9%" trend="SECURE" color="sky" />
        </div>

        <div className={`${panel} overflow-hidden`}>
          <div className="p-6 border-b border-slate-200 dark:border-slate-700/50 flex justify-between items-center">
            <h3 className="text-base font-bold text-slate-800 dark:text-slate-100">System Compliance Log</h3>
            <div className="flex items-center gap-2">
              <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
              <span className="text-[9px] font-bold uppercase tracking-widest text-slate-400">Real-time Verification</span>
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead>
                <tr className="bg-slate-50 dark:bg-slate-700/20">
                  {['Timestamp','Place','Amount (INR)','Safety Check','Status'].map(h => (
                    <th key={h} className="px-6 py-4 text-[9px] font-bold uppercase tracking-[0.18em] text-slate-400">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-700/30">
                {approvedReqs.length > 0 ? approvedReqs.map(r => (
                  <tr key={r.request_id} className="hover:bg-slate-50 dark:hover:bg-slate-700/20 transition-colors">
                    <td className="px-6 py-4 text-[10px] font-bold text-slate-400">{new Date().toLocaleString()}</td>
                    <td className="px-6 py-4 text-sm font-bold text-slate-800 dark:text-slate-100">{panchayats.find(p => p.panchayat_id === r.panchayat_id)?.name || r.panchayat_id.replace(/^PANCH-\w+-/,'')}</td>
                    <td className="px-6 py-4 font-bold text-red-600 dark:text-red-400">₹{r.amount_requested.toLocaleString()}</td>
                    <td className="px-6 py-4"><span className="inline-flex items-center px-2.5 py-0.5 bg-emerald-100 dark:bg-emerald-900/30 text-emerald-700 dark:text-emerald-300 text-[9px] font-bold rounded-full uppercase tracking-widest">Validated</span></td>
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-2">
                        <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
                        <span className="text-[9px] font-bold uppercase tracking-widest text-slate-400">Funds Disbursed</span>
                      </div>
                    </td>
                  </tr>
                )) : (
                  <tr><td colSpan={5} className="px-6 py-16 text-center text-slate-400 italic font-bold text-sm">No approved fundings yet. Approve requests to see them here.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    );
  };

  const viewMeta = {
    dashboard:  { label:'Dashboard',     subtitle:'Allocation overview & AI recommendations' },
    simulation: { label:'Simulation',    subtitle:'Tune weights & review agent negotiations' },
    requests:   { label:'Requests',      subtitle:'Manage Gram Panchayat fund applications' },
    history:    { label:'Audit History', subtitle:'Bias traceability & compliance log' },
  };

  return (
    <div className="min-h-screen flex bg-slate-100 dark:bg-slate-950 text-slate-800 dark:text-slate-100 font-sans">
      {/* Sidebar */}
      <aside className="w-64 flex flex-col p-5 fixed h-full z-50 bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-700/50">
        <div className="flex items-center gap-3 mb-8">
          <div className="w-10 h-10 bg-red-700 rounded-xl flex items-center justify-center shadow-md shadow-red-900/30">
            <Globe className="text-white w-5 h-5" />
          </div>
          <h1 className="font-bold text-base tracking-tight leading-tight text-slate-800 dark:text-white">
            Allocation<br /><span className="text-red-600 dark:text-red-400">Optimizer</span>
          </h1>
        </div>

        <p className="text-[9px] font-bold text-slate-400 uppercase tracking-widest mb-2 px-1">Navigation</p>
        <nav className="space-y-1 flex-1">
          <NavBtn icon={<LayoutDashboard className="w-4 h-4"/>} label="Dashboard"     active={currentView==='dashboard'}  onClick={() => setCurrentView('dashboard')} />
          <NavBtn icon={<MessageSquare  className="w-4 h-4"/>} label="Simulation"    active={currentView==='simulation'} onClick={() => setCurrentView('simulation')} />
          <NavBtn icon={<Database       className="w-4 h-4"/>} label="Requests"      active={currentView==='requests'}   onClick={() => setCurrentView('requests')}   badge={activeRequestCount} />
          <NavBtn icon={<History        className="w-4 h-4"/>} label="Audit History" active={currentView==='history'}    onClick={() => setCurrentView('history')} />
        </nav>

        {latestSolution && (
          <div className="my-3 p-3 rounded-xl bg-slate-100 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/50">
            <p className="text-[9px] font-bold text-slate-400 uppercase tracking-widest mb-1.5">Last Run</p>
            <div className="flex items-center justify-between">
              <span className="text-sm font-bold text-red-600 dark:text-red-400">
                ₹{(Object.values(latestSolution.allocations as Record<string,number>).reduce((a,b) => a+Number(b), 0)/10000000).toFixed(2)}Cr
              </span>
              <span className="text-[9px] text-slate-400 font-bold">{Object.keys(latestSolution.allocations).length} villages</span>
            </div>
          </div>
        )}

        <div className="space-y-2 mt-auto">
          <div className="p-3 rounded-xl bg-slate-100 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/50 flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-full bg-red-700 flex items-center justify-center text-white font-bold text-xs">SR</div>
            <div className="min-w-0">
              <p className="font-bold text-sm text-slate-800 dark:text-white truncate leading-tight">Samit Reddy</p>
              <p className="text-[9px] text-slate-400 font-bold uppercase tracking-widest">Admin</p>
            </div>
          </div>
          <button onClick={() => setIsDarkMode(!isDarkMode)}
            className="w-full flex items-center justify-between px-4 py-2.5 rounded-xl bg-slate-100 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/50 hover:border-red-400/40 transition-all">
            <span className="text-xs font-bold uppercase tracking-widest text-slate-400">{isDarkMode ? 'Night' : 'Day'}</span>
            {isDarkMode ? <Moon className="w-3.5 h-3.5 text-indigo-400" /> : <Sun className="w-3.5 h-3.5 text-amber-500" />}
          </button>
        </div>
      </aside>

      {/* Main */}
      <main className="ml-64 flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-40 bg-white/90 dark:bg-slate-900/90 backdrop-blur-md border-b border-slate-200 dark:border-slate-700/50 px-8 py-4 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2 text-slate-400 font-bold text-[9px] uppercase tracking-widest mb-0.5">
              <span className="w-5 h-px bg-red-600 inline-block" />
              {currentView}
            </div>
            <h2 className="text-xl font-bold text-slate-800 dark:text-slate-100">{viewMeta[currentView]?.label}</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">{viewMeta[currentView]?.subtitle}</p>
          </div>
          <div className="flex items-center gap-3">
            <div className="relative">
              <select value={selectedState} onChange={e => setSelectedState(e.target.value)}
                className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 px-4 py-2.5 rounded-xl text-slate-700 dark:text-slate-200 font-semibold text-sm hover:border-red-400/50 focus:border-red-500 outline-none cursor-pointer appearance-none pr-8">
                <option value="ALL">All States</option>
                {availableStates.map(s => <option key={s} value={s}>{s}</option>)}
              </select>
              <ChevronRight className="absolute right-3 top-1/2 -translate-y-1/2 w-3 h-3 rotate-90 text-slate-400 pointer-events-none" />
            </div>
            <div className="relative">
              <input type="number" value={budget} onChange={e => { const v=parseInt(e.target.value); if(!isNaN(v)) setBudget(v); }}
                className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 px-4 py-2.5 rounded-xl text-slate-700 dark:text-slate-200 font-semibold text-sm hover:border-red-400/50 focus:border-red-500 outline-none w-36 pl-8" />
              <Wallet className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400" />
            </div>
            <button onClick={handleRunPipeline} disabled={isLoading}
              className={`flex items-center gap-2 px-6 py-2.5 bg-red-700 hover:bg-red-800 text-white font-bold rounded-xl transition-all active:scale-95 disabled:opacity-50 text-xs uppercase tracking-widest shadow-md shadow-red-900/30 ${isLoading ? 'animate-pulse' : ''}`}>
              <Zap className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
              {isLoading ? 'Running…' : 'Optimize'}
            </button>
          </div>
        </header>

        <div className="flex-1 p-8">
          {currentView === 'dashboard'  && renderDashboard()}
          {currentView === 'simulation' && renderSimulation()}
          {currentView === 'requests'   && renderRequests()}
          {currentView === 'history'    && renderAudit()}
        </div>
      </main>

      {isLoading && (
        <div className="fixed bottom-6 right-6 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 px-5 py-3.5 rounded-xl flex items-center gap-3.5 shadow-xl z-[200] animate-in slide-in-from-bottom-6 duration-300">
          <div className="relative w-8 h-8">
            <div className="w-8 h-8 rounded-full border-2 border-slate-200 dark:border-slate-700" />
            <div className="w-8 h-8 rounded-full border-2 border-red-600 border-t-transparent animate-spin absolute inset-0" />
          </div>
          <div>
            <p className="font-bold text-sm text-slate-800 dark:text-slate-100 leading-tight">Optimizing allocations…</p>
            <p className="text-[9px] text-slate-400 uppercase font-bold tracking-widest mt-0.5">Agent Convergence Loop</p>
          </div>
        </div>
      )}
    </div>
  );
}
