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
import type { Panchayat, RequestData, Solution, BiasReport, Explanation, AllocationPayload } from './api';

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

  useEffect(() => {
    loadInitialData();
  }, []);

  useEffect(() => {
    loadStateData();
  }, [selectedState]);

  const loadStateData = async () => {
    try {
      const [ps, rs] = await Promise.all([
        api.getPanchayats(selectedState),
        api.getRequests(selectedState)
      ]);
      setPanchayats(ps);
      setRequests(rs);
    } catch (err) {
      console.error("Failed to load state specific data", err);
    }
  };

  const loadInitialData = async () => {
    try {
      const [ps, rs, states] = await Promise.all([
        api.getPanchayats(selectedState),
        api.getRequests(selectedState),
        api.getStates()
      ]);
      setPanchayats(ps);
      setRequests(rs);
      setAvailableStates(states);

      const sol = await api.getLatestSolution();
      if (sol) {
        setLatestSolution(sol);
        try {
          const [bias, exp] = await Promise.all([
            api.getBiasReport(sol.solution_id),
            api.getExplanation(sol.solution_id)
          ]);
          setBiasReport(bias);
          setExplanation(exp);
        } catch (e) {
          console.warn("Could not load metrics for latest solution", e);
        }
      }
    } catch (err) {
      console.error("Failed to load initial data", err);
    }
  };

  const handleRunPipeline = async () => {
    setIsLoading(true);
    try {
      const data: AllocationPayload = await api.runAllocation(budget, selectedState);
      setLatestSolution(data.solutions[0]);
      setBiasReport(data.bias_metrics);
      setExplanation(data.explanations[0]);
      setRationales(data.agent_rationales);
      // Refresh requests
      const rs = await api.getRequests(selectedState);
      setRequests(rs);
      setCurrentView('dashboard');
    } catch (err) {
      console.error("Pipeline failed", err);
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
    const p = panchayats.find(panch => panch.panchayat_id === pid);
    return {
      name: p ? p.name : pid.slice(0, 8),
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
                <BarChart data={allocationChartData}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={isDarkMode ? "#333" : "#d1d5db"} />
                  <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: isDarkMode ? '#fff' : '#000', fontSize: 10 }} />
                  <YAxis axisLine={false} tickLine={false} tick={{ fill: isDarkMode ? '#fff' : '#000', fontSize: 10 }} />
                  <Tooltip
                    cursor={{ fill: 'rgba(0,0,0,0.05)' }}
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
    <div className="space-y-6 animate-in slide-in-from-bottom-4 duration-500">
      <div className="max-w-4xl">
        <div className="bg-white dark:bg-slate-800 backdrop-blur-md p-10 rounded-[2.5rem] border border-slate-200 dark:border-slate-700 shadow-2xl">
          <h2 className="text-3xl font-black text-black dark:text-white tracking-tighter mb-2">Agent Negotiation Logs</h2>
          <p className="text-black dark:text-white opacity-60 mb-10 text-lg">Cross-agent debate rationales captured during the consensus phase.</p>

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
        {currentView === 'history' && (
          <div className="h-[60vh] flex flex-col items-center justify-center text-center opacity-30 text-black dark:text-white select-none">
            <div className="w-32 h-32 bg-black/5 dark:bg-white/5 rounded-full flex items-center justify-center mb-8">
              <History className="w-16 h-16" />
            </div>
            <p className="text-3xl font-black tracking-tight">Audit Archive Locked</p>
            <p className="mt-4 text-lg font-medium">Historical trace logs will populate here after the first 5 optimized runs.</p>
          </div>
        )}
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
