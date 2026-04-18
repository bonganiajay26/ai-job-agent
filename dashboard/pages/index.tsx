import { useEffect, useState } from "react";
import axios from "axios";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  LineChart, Line, PieChart, Pie, Cell, Legend,
} from "recharts";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
const COLORS = ["#6366f1", "#22c55e", "#ef4444", "#f59e0b", "#3b82f6"];

interface Analytics {
  total_applications: number;
  status_breakdown: Record<string, number>;
  interview_rate: number;
  rejection_rate: number;
  response_rate: number;
  avg_match_score: number;
  avg_response_days: number | null;
  platform_performance: Record<string, { total: number; interviews: number; rate: number }>;
  applications_timeline: Record<string, number>;
}

interface Application {
  job_id: string;
  company: string;
  title: string;
  platform: string;
  status: string;
  match_score: number;
  applied_at: string;
  ats_score: number;
}

export default function Dashboard() {
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [applications, setApplications] = useState<Application[]>([]);
  const [loading, setLoading] = useState(true);
  const [pipelineRunning, setPipelineRunning] = useState(false);

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  const fetchData = async () => {
    try {
      const [analyticsRes, appsRes] = await Promise.all([
        axios.get(`${API}/applications/analytics/summary`),
        axios.get(`${API}/applications?limit=20`),
      ]);
      setAnalytics(analyticsRes.data);
      setApplications(appsRes.data);
    } catch (e) {
      console.error("Failed to fetch data", e);
    } finally {
      setLoading(false);
    }
  };

  const startPipeline = async () => {
    setPipelineRunning(true);
    try {
      await axios.post(`${API}/pipeline/start`, {
        search_terms: ["Software Engineer", "Python Developer", "Backend Engineer"],
        locations: ["Remote"],
        min_match_score: 0.70,
        max_jobs: 50,
      });
      alert("Pipeline started! Applications will appear within minutes.");
    } catch (e) {
      alert("Failed to start pipeline. Check API connection.");
    } finally {
      setPipelineRunning(false);
    }
  };

  const statusColor: Record<string, string> = {
    applied: "bg-blue-100 text-blue-800",
    interview: "bg-green-100 text-green-800",
    rejected: "bg-red-100 text-red-800",
    offer: "bg-yellow-100 text-yellow-800",
    withdrawn: "bg-gray-100 text-gray-800",
  };

  const timelineData = analytics
    ? Object.entries(analytics.applications_timeline).map(([date, count]) => ({ date, count }))
    : [];

  const statusData = analytics
    ? Object.entries(analytics.status_breakdown).map(([name, value]) => ({ name, value }))
    : [];

  const platformData = analytics
    ? Object.entries(analytics.platform_performance).map(([platform, stats]) => ({
        platform,
        total: stats.total,
        interviews: stats.interviews,
        rate: Math.round(stats.rate * 100),
      }))
    : [];

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-950 flex items-center justify-center">
        <div className="text-indigo-400 text-xl animate-pulse">Loading dashboard...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 p-6">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-white">AI Job Agent</h1>
          <p className="text-gray-400 mt-1">Autonomous job application dashboard</p>
        </div>
        <button
          onClick={startPipeline}
          disabled={pipelineRunning}
          className="bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white font-semibold px-6 py-3 rounded-lg transition-colors"
        >
          {pipelineRunning ? "Running..." : "▶ Run Pipeline"}
        </button>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        {[
          { label: "Total Applications", value: analytics?.total_applications ?? 0, color: "text-indigo-400" },
          { label: "Interview Rate", value: `${((analytics?.interview_rate ?? 0) * 100).toFixed(1)}%`, color: "text-green-400" },
          { label: "Avg Match Score", value: `${((analytics?.avg_match_score ?? 0) * 100).toFixed(0)}%`, color: "text-yellow-400" },
          { label: "Avg Response (days)", value: analytics?.avg_response_days?.toFixed(1) ?? "—", color: "text-blue-400" },
        ].map((kpi) => (
          <div key={kpi.label} className="bg-gray-900 rounded-xl p-5 border border-gray-800">
            <p className="text-gray-400 text-sm mb-1">{kpi.label}</p>
            <p className={`text-3xl font-bold ${kpi.color}`}>{kpi.value}</p>
          </div>
        ))}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        {/* Timeline */}
        <div className="md:col-span-2 bg-gray-900 rounded-xl p-5 border border-gray-800">
          <h2 className="text-lg font-semibold mb-4">Applications (Last 30 Days)</h2>
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={timelineData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="date" tick={{ fill: "#9ca3af", fontSize: 11 }} />
              <YAxis tick={{ fill: "#9ca3af", fontSize: 11 }} />
              <Tooltip contentStyle={{ backgroundColor: "#1f2937", border: "none" }} />
              <Line type="monotone" dataKey="count" stroke="#6366f1" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Status Pie */}
        <div className="bg-gray-900 rounded-xl p-5 border border-gray-800">
          <h2 className="text-lg font-semibold mb-4">Status Breakdown</h2>
          <ResponsiveContainer width="100%" height={200}>
            <PieChart>
              <Pie data={statusData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={70}>
                {statusData.map((_, index) => (
                  <Cell key={index} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Legend />
              <Tooltip contentStyle={{ backgroundColor: "#1f2937", border: "none" }} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Platform Performance */}
      {platformData.length > 0 && (
        <div className="bg-gray-900 rounded-xl p-5 border border-gray-800 mb-8">
          <h2 className="text-lg font-semibold mb-4">Platform Performance (Interview Rate %)</h2>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={platformData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="platform" tick={{ fill: "#9ca3af", fontSize: 12 }} />
              <YAxis tick={{ fill: "#9ca3af", fontSize: 12 }} />
              <Tooltip contentStyle={{ backgroundColor: "#1f2937", border: "none" }} />
              <Bar dataKey="rate" fill="#6366f1" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Recent Applications Table */}
      <div className="bg-gray-900 rounded-xl border border-gray-800">
        <div className="p-5 border-b border-gray-800">
          <h2 className="text-lg font-semibold">Recent Applications</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="text-gray-400 text-sm border-b border-gray-800">
                <th className="text-left p-4">Company</th>
                <th className="text-left p-4">Role</th>
                <th className="text-left p-4">Platform</th>
                <th className="text-left p-4">Match</th>
                <th className="text-left p-4">ATS</th>
                <th className="text-left p-4">Status</th>
                <th className="text-left p-4">Applied</th>
              </tr>
            </thead>
            <tbody>
              {applications.map((app) => (
                <tr key={app.job_id} className="border-b border-gray-800 hover:bg-gray-800 transition-colors">
                  <td className="p-4 font-medium">{app.company}</td>
                  <td className="p-4 text-gray-300">{app.title}</td>
                  <td className="p-4 text-gray-400 capitalize">{app.platform}</td>
                  <td className="p-4">
                    <span className="text-yellow-400">{Math.round(app.match_score * 100)}%</span>
                  </td>
                  <td className="p-4">
                    <span className={app.ats_score >= 70 ? "text-green-400" : "text-red-400"}>
                      {app.ats_score ?? "—"}
                    </span>
                  </td>
                  <td className="p-4">
                    <span className={`px-2 py-1 rounded-full text-xs font-medium ${statusColor[app.status] || "bg-gray-700 text-gray-300"}`}>
                      {app.status}
                    </span>
                  </td>
                  <td className="p-4 text-gray-400 text-sm">
                    {new Date(app.applied_at).toLocaleDateString()}
                  </td>
                </tr>
              ))}
              {applications.length === 0 && (
                <tr>
                  <td colSpan={7} className="p-8 text-center text-gray-500">
                    No applications yet — upload your resume and start the pipeline.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
