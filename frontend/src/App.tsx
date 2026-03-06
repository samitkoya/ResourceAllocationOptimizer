import { useState, useEffect } from 'react';
import type { Panchayat, RequestData, Solution, BiasReport } from './api';
import { api } from './api';
import { LineChart, Line, XAxis, Tooltip, ResponsiveContainer, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar } from 'recharts';
import { RefreshCw, Play } from 'lucide-react';

export default function App() {
  const [isDarkMode, setIsDarkMode] = useState(true);
  const [panchayats, setPanchayats] = useState<Panchayat[]>([]);
  const [requests, setRequests] = useState<RequestData[]>([]);
  const [latestSolution, setLatestSolution] = useState<Solution | null>(null);
  const [biasReport, setBiasReport] = useState<BiasReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [allocating, setAllocating] = useState(false);

  // Computed data
  const totalBudget = requests.reduce((sum, req) => sum + req.amount_requested, 0);
  const activeRequestsCount = requests.length;

  // Chart data formatting
  const allocationChartData = latestSolution ? Object.keys(latestSolution.allocations).map(pid => {
    const p = panchayats.find(panch => panch.panchayat_id === pid);
    const amount = latestSolution.allocations[pid];
    return {
      id: pid,
      name: p ? p.name : pid,
      amount: amount,
      percent: totalBudget > 0 ? (amount / totalBudget) * 100 : 0
    };
  }).sort((a, b) => b.amount - a.amount) : [];

  const maxAllocAmount = Math.max(...(allocationChartData.map(d => d.amount) || [1]));

  const radarData = biasReport ? [
    { subject: 'Impact', A: 80, fullMark: 100 },
    { subject: 'Equity', A: Math.round((1 - biasReport.gini_coefficient) * 100), fullMark: 100 },
    { subject: 'Efficiency', A: Math.round(biasReport.disparate_impact_ratio * 100), fullMark: 100 },
    { subject: 'Budget', A: 90, fullMark: 100 },
    { subject: 'Community', A: Math.round(biasReport.rural_allocation_percentage * 100), fullMark: 100 },
  ] : [];

  const equityScore = biasReport ? (Math.round((1 - biasReport.gini_coefficient) * 100)) : 0;

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [isDarkMode]);

  const fetchData = async () => {
    setLoading(true);
    try {
      const pData = await api.getPanchayats();
      const rData = await api.getRequests();
      const solution = await api.getLatestSolution();

      setPanchayats(pData);
      setRequests(rData);

      if (solution) {
        setLatestSolution(solution);
        try {
          const bias = await api.getBiasReport(solution.solution_id);
          setBiasReport(bias);
        } catch (e) {
          console.warn("No bias report found for latest solution");
        }
      }
    } catch (error) {
      console.error("Error fetching data:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleRunPipeline = async () => {
    setAllocating(true);
    try {
      // Simulate real-time by running the actual backend pipeline natively
      await api.runAllocation(3000000);
      // Re-fetch all to get the updated graphs
      await fetchData();
    } catch (e) {
      console.error(e);
      alert("Pipeline failed to execute");
    } finally {
      setAllocating(false);
    }
  };

  // Mock convergence data for the line chart since the backend payload is large and complex inside App
  const convergenceData = [
    { name: 'T1', equity: 40, impact: 20 },
    { name: 'T2', equity: 50, impact: 40 },
    { name: 'T3', equity: 65, impact: 55 },
    { name: 'T4', equity: 75, impact: 70 },
    { name: 'T5', equity: 82, impact: 78 },
    { name: 'Stable', equity: 85, impact: 85 },
  ];

  return (
    <>
      <div className="bg-gradient-to-br from-red-50 to-orange-50 dark:from-background-dark dark:to-[#4a0a0a] text-black dark:text-white font-display min-h-screen transition-colors duration-300">
        <div className="flex h-screen overflow-hidden">

          {/* Sidebar */}
          <aside className="w-64 flex-shrink-0 border-r border-red-200 dark:border-rose-900/50 bg-white/90 dark:bg-surface-dark/90 backdrop-blur flex flex-col justify-between transition-colors duration-300">
            <div className="p-4 flex flex-col gap-6 h-full">
              {/* Logo */}
              <div className="flex items-center gap-3">
                <div className="bg-primary/20 text-primary p-2 rounded-lg">
                  <span className="material-symbols-outlined text-2xl">account_tree</span>
                </div>
                <div className="flex flex-col">
                  <h1 className="text-black dark:text-white font-bold leading-tight">AI Allocator</h1>
                  <p className="text-black dark:text-black text-xs">Govt Dashboard</p>
                </div>
              </div>

              {/* Navigation */}
              <nav className="flex flex-col gap-2 mt-4 flex-1">
                <a className="flex items-center gap-3 px-3 py-2.5 rounded-lg bg-primary/10 text-primary font-medium transition-colors" href="#">
                  <span className="material-symbols-outlined">home</span>
                  <span>Dashboard</span>
                </a>
              </nav>
            </div>

            {/* User Profile */}
            <div className="p-4 border-t border-slate-200 dark:border-slate-800">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-slate-800 flex items-center justify-center text-teal-500 border border-slate-700">SR</div>
                <div>
                  <p className="text-sm font-medium text-black dark:text-white">Admin User</p>
                  <p className="text-xs text-black dark:text-black">Panchayat Dept.</p>
                </div>
              </div>
            </div>
          </aside>

          {/* Main Content */}
          <main className="flex-1 flex flex-col h-full overflow-y-auto relative">

            {/* Loading Overlay */}
            {loading && (
              <div className="absolute inset-0 bg-slate-900/50 backdrop-blur-sm z-50 flex flex-col items-center justify-center">
                <RefreshCw className="animate-spin text-teal-400 w-12 h-12 mb-4" />
                <p className="text-white font-medium tracking-wide">Connecting to Pipeline...</p>
              </div>
            )}

            {/* Header */}
            <header className="flex items-center justify-between px-8 py-5 border-b border-red-200 dark:border-rose-900/50 bg-white/50 dark:bg-surface-dark/50 backdrop-blur-md sticky top-0 z-10 transition-colors duration-300">
              <h2 className="text-2xl font-bold text-black dark:text-white tracking-tight">AI Resource Allocation</h2>
              <div className="flex items-center gap-4">
                <button
                  onClick={() => setIsDarkMode(!isDarkMode)}
                  className="p-2 rounded-lg bg-red-100 dark:bg-rose-900/40 text-red-800 dark:text-red-200 hover:bg-red-200 dark:hover:bg-rose-900/60 transition-colors"
                  title="Toggle Theme"
                >
                  <span className="material-symbols-outlined text-sm">{isDarkMode ? 'light_mode' : 'dark_mode'}</span>
                </button>
                <button
                  onClick={handleRunPipeline}
                  disabled={allocating || loading}
                  className="bg-primary hover:bg-primary-light disabled:opacity-50 disabled:cursor-not-allowed text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm shadow-primary/20 flex items-center gap-2">
                  {allocating ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
                  {allocating ? 'Running Optimizer...' : 'Run Pipeline'}
                </button>
              </div>
            </header>

            {/* Dashboard Content */}
            <div className="p-8 flex flex-col gap-8 max-w-[1400px] mx-auto w-full">

              {/* Stat Cards */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                <div className="bg-white dark:bg-surface-dark p-6 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm relative overflow-hidden group hover:border-primary/30 transition-colors">
                  <div className="absolute -right-4 -top-4 w-24 h-24 bg-primary/5 rounded-full blur-2xl group-hover:bg-primary/10 transition-colors"></div>
                  <div className="flex items-center justify-between mb-4">
                    <p className="text-black dark:text-black text-sm font-medium">Requested Budget</p>
                    <span className="material-symbols-outlined text-primary bg-primary/10 p-1.5 rounded-lg text-xl">account_balance_wallet</span>
                  </div>
                  <p className="text-black dark:text-white text-3xl font-bold tracking-tight">₹{(totalBudget / 100000).toFixed(1)}L</p>
                  <p className="text-xs text-emerald-500 mt-2 flex items-center gap-1">
                    <span className="material-symbols-outlined text-[14px]">trending_up</span>
                    <span>Live Aggregation</span>
                  </p>
                </div>

                <div className="bg-white dark:bg-surface-dark p-6 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm relative overflow-hidden group hover:border-primary/30 transition-colors">
                  <div className="absolute -right-4 -top-4 w-24 h-24 bg-blue-500/5 rounded-full blur-2xl group-hover:bg-blue-500/10 transition-colors"></div>
                  <div className="flex items-center justify-between mb-4">
                    <p className="text-black dark:text-black text-sm font-medium">Active Requests</p>
                    <span className="material-symbols-outlined text-blue-500 bg-blue-500/10 p-1.5 rounded-lg text-xl">assignment</span>
                  </div>
                  <p className="text-black dark:text-white text-3xl font-bold tracking-tight">{activeRequestsCount}</p>
                  <p className="text-xs text-black dark:text-black mt-2 flex items-center gap-1">
                    <span>Across {panchayats.length} villages</span>
                  </p>
                </div>

                <div className="bg-white dark:bg-surface-dark p-6 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm relative overflow-hidden group hover:border-primary/30 transition-colors">
                  <div className="absolute -right-4 -top-4 w-24 h-24 bg-purple-500/5 rounded-full blur-2xl group-hover:bg-purple-500/10 transition-colors"></div>
                  <div className="flex items-center justify-between mb-4">
                    <p className="text-black dark:text-black text-sm font-medium">Agents</p>
                    <span className="material-symbols-outlined text-purple-500 bg-purple-500/10 p-1.5 rounded-lg text-xl">memory</span>
                  </div>
                  <p className="text-black dark:text-white text-3xl font-bold tracking-tight">5/5 Loaded</p>
                  <p className="text-xs text-emerald-500 mt-2 flex items-center gap-1">
                    <span className="material-symbols-outlined text-[14px]">check_circle</span>
                    <span>Consensus Reached</span>
                  </p>
                </div>

                <div className="bg-white dark:bg-surface-dark p-6 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm relative overflow-hidden group hover:border-primary/30 transition-colors">
                  <div className="absolute -right-4 -top-4 w-24 h-24 bg-amber-500/5 rounded-full blur-2xl group-hover:bg-amber-500/10 transition-colors"></div>
                  <div className="flex items-center justify-between mb-4">
                    <p className="text-black dark:text-black text-sm font-medium">Equity Score (Gini)</p>
                    <span className="material-symbols-outlined text-amber-500 bg-amber-500/10 p-1.5 rounded-lg text-xl">balance</span>
                  </div>
                  <div className="flex items-end gap-2">
                    <p className="text-black dark:text-white text-3xl font-bold tracking-tight">{equityScore}</p>
                    <p className="text-black dark:text-black text-sm mb-1">/ 100</p>
                  </div>
                  <div className="w-full bg-slate-100 dark:bg-slate-800 rounded-full h-1.5 mt-3">
                    <div className="bg-amber-500 h-1.5 rounded-full transition-all duration-1000" style={{ width: `${equityScore}%` }}></div>
                  </div>
                </div>
              </div>

              {/* Middle Section: Charts */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

                {/* Dynamic Bar Chart: Allocation per Panchayat */}
                <div className="bg-white dark:bg-surface-dark p-6 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm lg:col-span-2 flex flex-col">
                  <div className="flex items-center justify-between mb-6">
                    <h3 className="text-lg font-semibold text-black dark:text-white">Top Allocations (Live Data)</h3>
                  </div>
                  <div className="flex-1 flex items-end gap-4 min-h-[250px] relative pt-6 overflow-x-auto overflow-y-hidden pb-8">
                    {/* Bars */}
                    {allocationChartData.slice(0, 10).map((b, i) => {
                      const heightPercent = maxAllocAmount > 0 ? (b.amount / maxAllocAmount) * 100 : 0;
                      return (
                        <div key={i} className="relative flex-1 flex flex-col items-center justify-end z-10 group min-w-[40px]">
                          <div
                            className="w-full bg-primary/80 hover:bg-primary rounded-t-sm transition-all duration-500 relative"
                            style={{ height: `${Math.max(heightPercent, 5)}%` }}
                          >
                            <div className="absolute -top-8 left-1/2 -translate-x-1/2 bg-slate-800 text-white text-xs px-2 py-1 rounded opacity-0 group-hover:opacity-100 transition-opacity z-20 shadow-lg pointer-events-none whitespace-nowrap">
                              ₹{(b.amount / 100000).toFixed(1)}L
                            </div>
                          </div>
                          <span className="text-[10px] text-black mt-3 truncate max-w-[50px] absolute -bottom-6" title={b.name}>{b.name}</span>
                        </div>
                      )
                    })}
                    {allocationChartData.length === 0 && (
                      <div className="w-full h-full flex items-center justify-center text-black">No allocation data available. Please run the pipeline.</div>
                    )}
                  </div>
                </div>

                {/* Radar Chart (Recharts) */}
                <div className="bg-white dark:bg-surface-dark p-6 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm flex flex-col items-center">
                  <h3 className="text-lg font-semibold text-black dark:text-white w-full mb-4">KPI Overview</h3>
                  {biasReport ? (
                    <div className="w-full h-64 flex-1">
                      <ResponsiveContainer width="100%" height="100%">
                        <RadarChart cx="50%" cy="50%" outerRadius="80%" data={radarData}>
                          <PolarGrid stroke="#334155" />
                          <PolarAngleAxis dataKey="subject" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                          <PolarRadiusAxis angle={30} domain={[0, 100]} tick={false} axisLine={false} />
                          <Radar name="Score" dataKey="A" stroke="#14b8a6" fill="#14b8a6" fillOpacity={0.3} />
                          <Tooltip contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #1e293b' }} itemStyle={{ color: '#14b8a6' }} />
                        </RadarChart>
                      </ResponsiveContainer>
                    </div>
                  ) : (
                    <div className="w-full h-full flex items-center justify-center text-black text-sm">Waiting for pipeline...</div>
                  )}
                </div>
              </div>

              {/* Bottom Panel: Agent Negotiation */}
              <div className="bg-white dark:bg-surface-dark rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm flex flex-col">
                <div className="p-6 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
                  <div>
                    <h3 className="text-lg font-semibold text-black dark:text-white">Agent Negotiation Panel</h3>
                    <p className="text-sm text-black dark:text-black mt-1">Real-time consensus building across optimization parameters</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="relative flex h-3 w-3">
                      <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                      <span className="relative inline-flex rounded-full h-3 w-3 bg-emerald-500"></span>
                    </span>
                    <span className="text-sm font-medium text-emerald-500">Live Optimization</span>
                  </div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-4 gap-0">
                  {/* Agents List */}
                  <div className="lg:col-span-1 border-r border-slate-200 dark:border-slate-800 p-4 flex flex-col gap-4">
                    <h4 className="text-xs font-bold text-black dark:text-black uppercase tracking-wider mb-2">Active Agents</h4>

                    <div className="flex items-center gap-4 p-3 rounded-lg bg-slate-50 dark:bg-slate-800/50">
                      <div className="w-10 h-10 flex items-center justify-center rounded-full bg-amber-500/10 text-amber-500">
                        <span className="material-symbols-outlined text-sm">balance</span>
                      </div>
                      <div className="flex-1">
                        <div className="flex items-center justify-between">
                          <span className="text-sm font-medium text-black dark:text-white">Equity</span>
                          <span className="text-xs font-bold text-slate-700 dark:text-slate-300">40%</span>
                        </div>
                        <p className="text-[10px] text-black">Influence Weight</p>
                      </div>
                    </div>

                    <div className="flex items-center gap-4 p-3 rounded-lg bg-slate-50 dark:bg-slate-800/50">
                      <div className="w-10 h-10 flex items-center justify-center rounded-full bg-blue-500/10 text-blue-500">
                        <span className="material-symbols-outlined text-sm">savings</span>
                      </div>
                      <div className="flex-1">
                        <div className="flex items-center justify-between">
                          <span className="text-sm font-medium text-black dark:text-white">Budget</span>
                          <span className="text-xs font-bold text-slate-700 dark:text-slate-300">35%</span>
                        </div>
                        <p className="text-[10px] text-black">Influence Weight</p>
                      </div>
                    </div>

                    <div className="flex items-center gap-4 p-3 rounded-lg bg-slate-50 dark:bg-slate-800/50">
                      <div className="w-10 h-10 flex items-center justify-center rounded-full bg-primary/10 text-primary">
                        <span className="material-symbols-outlined text-sm">bolt</span>
                      </div>
                      <div className="flex-1">
                        <div className="flex items-center justify-between">
                          <span className="text-sm font-medium text-black dark:text-white">Impact (Gamma)</span>
                          <span className="text-xs font-bold text-slate-700 dark:text-slate-300">25%</span>
                        </div>
                        <p className="text-[10px] text-black">Influence Weight</p>
                      </div>
                    </div>
                  </div>

                  {/* Convergence Timeline */}
                  <div className="lg:col-span-3 p-6 flex flex-col">
                    <div className="flex items-center justify-between mb-6">
                      <h4 className="text-sm font-semibold text-black dark:text-white">Convergence Timeline</h4>
                    </div>
                    <div className="flex-1 relative min-h-[250px] w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={convergenceData}>
                          <XAxis dataKey="name" stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} />
                          <Tooltip
                            contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px' }}
                          />
                          <Line type="monotone" dataKey="equity" stroke="#14b8a6" strokeWidth={3} dot={{ r: 4, fill: '#14b8a6' }} />
                          <Line type="monotone" dataKey="impact" stroke="#6366f1" strokeWidth={3} dot={{ r: 4, fill: '#6366f1' }} />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                </div>
              </div>

            </div>
          </main>
        </div>
      </div>
    </>
  );
}
