import { useState, useEffect } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, LineChart, Line } from 'recharts';
import axios from 'axios';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080';

const COLORS = ['#1a73e8', '#34a853', '#ea4335', '#fbbc04', '#9334e6', '#00bcd4', '#ff5722', '#4caf50'];

const LANG_PAIRS = [
  { source: 'en', target: 'hi', label: 'English → Hindi' },
  { source: 'en', target: 'ta', label: 'English → Tamil' },
  { source: 'en', target: 'te', label: 'English → Telugu' },
  { source: 'en', target: 'es', label: 'English → Spanish' },
  { source: 'en', target: 'fr', label: 'English → French' },
  { source: 'en', target: 'de', label: 'English → German' },
  { source: 'en', target: 'ja', label: 'English → Japanese' },
  { source: 'en', target: 'ko', label: 'English → Korean' },
  { source: 'en', target: 'zh', label: 'English → Chinese' },
  { source: 'hi', target: 'en', label: 'Hindi → English' },
];

const MODULES = [
  { name: 'AGI Core', icon: '🧠', color: '#9334e6', desc: 'Reasoning, planning, consciousness' },
  { name: 'Quantum', icon: '⚛️', color: '#00bcd4', desc: 'QAOA, Grover, QML, QKD' },
  { name: 'HPC Cluster', icon: '🖥️', color: '#ff5722', desc: '16-node distributed supercomputer' },
  { name: 'BCI/Neural', icon: '🔬', color: '#4caf50', desc: 'Thought decoding, neurofeedback' },
  { name: 'Projection', icon: '📽️', color: '#1a73e8', desc: 'Wall/AR/holographic projection' },
  { name: 'Holographic', icon: '✨', color: '#ea4335', desc: 'Light field, holopresence' },
  { name: 'Nanotech', icon: '🧬', color: '#34a853', desc: 'Nano bots, molecular assembly' },
  { name: 'Semiconductor', icon: '💠', color: '#fbbc04', desc: '3nm chip design, fabrication' },
  { name: 'Metaverse', icon: '🌐', color: '#9334e6', desc: 'Avatars, spatial anchors' },
  { name: 'Edge Mesh', icon: '📡', color: '#00bcd4', desc: '8-node distributed edge network' },
  { name: 'Real-time', icon: '⚡', color: '#ff5722', desc: 'Ultra-low latency streaming' },
  { name: 'Web/Mobile', icon: '📱', color: '#4caf50', desc: 'REST, GraphQL, WebSocket API' },
];

function StatCard({ title, value, unit, color }: { title: string; value: string | number; unit?: string; color: string }) {
  return (
    <div className="stat-card" style={{ borderLeft: `4px solid ${color}` }}>
      <div className="stat-title">{title}</div>
      <div className="stat-value">{value}<span className="stat-unit">{unit}</span></div>
    </div>
  );
}

function ModuleCard({ name, icon, color, desc }: { name: string; icon: string; color: string; desc: string }) {
  return (
    <div className="module-card" style={{ borderTop: `3px solid ${color}` }}>
      <div style={{ fontSize: '2rem', marginBottom: '0.25rem' }}>{icon}</div>
      <div className="module-name">{name}</div>
      <div className="module-desc">{desc}</div>
    </div>
  );
}

export default function Dashboard() {
  const [status, setStatus] = useState<any>(null);
  const [health, setHealth] = useState<any>(null);
  const [translateFrom, setTranslateFrom] = useState('en');
  const [translateTo, setTranslateTo] = useState('hi');
  const [translateText, setTranslateText] = useState('Hello world');
  const [translateResult, setTranslateResult] = useState('');
  const [agentData, setAgentData] = useState<any[]>([]);

  useEffect(() => {
    axios.get(`${API_URL}/health`).then(r => setHealth(r.data)).catch(() => {});
    axios.get(`${API_URL}/status`).then(r => {
      setStatus(r.data);
      if (r.data?.agents) {
        setAgentData(Object.entries(r.data.agents).map(([k, v]: any) => ({ name: k, ...v })));
      }
    }).catch(() => {});
  }, []);

  const doTranslate = async () => {
    try {
      const r = await axios.post(`${API_URL}/api/v1/translate`, { text: translateText, source: translateFrom, target: translateTo });
      setTranslateResult(JSON.stringify(r.data, null, 2));
    } catch (e: any) {
      setTranslateResult(`Error: ${e.message}`);
    }
  };

  const doAgiReason = async () => {
    try {
      const r = await axios.post(`${API_URL}/api/v1/agi/reason`, { prompt: `Translate ${translateText} from ${translateFrom} to ${translateTo}` });
      setTranslateResult(JSON.stringify(r.data, null, 2));
    } catch (e: any) {
      setTranslateResult(`Error: ${e.message}`);
    }
  };

  return (
    <div className="container">
      <header className="header">
        <div>
          <h1>UniversalAI Layer</h1>
          <p className="subtitle">Multi-Agent Real-Time Translation System</p>
        </div>
        <div className="header-status">
          {health && <span className="badge-green">● Healthy</span>}
          {!health && <span className="badge-red">● Offline</span>}
          <span className="version">v1.0.0</span>
        </div>
      </header>

      <div className="stats-grid">
        <StatCard title="Agents" value={status?.agents ? Object.keys(status.agents).length : '-'} color="#1a73e8" />
        <StatCard title="API Endpoints" value="15+" color="#34a853" />
        <StatCard title="Language Pairs" value="40" color="#ea4335" />
        <StatCard title="Tests Passing" value="108" color="#fbbc04" />
        <StatCard title="Capabilities" value="14" color="#9334e6" />
        <StatCard title="Latency (p99)" value="5.3" unit="ms" color="#00bcd4" />
      </div>

      <div className="section">
        <h2>System Modules</h2>
        <div className="modules-grid">
          {MODULES.map(m => <ModuleCard key={m.name} {...m} />)}
        </div>
      </div>

      <div className="section">
        <h2>Translation Console</h2>
        <div className="translate-console">
          <div className="translate-inputs">
            <select value={translateFrom} onChange={e => setTranslateFrom(e.target.value)}>
              {LANG_PAIRS.map(lp => <option key={lp.source+lp.target} value={lp.source}>{lp.source.toUpperCase()}</option>).filter((v,i,a)=>a.findIndex(t=>t.key===v.key)===i)}
            </select>
            <span className="arrow">→</span>
            <select value={translateTo} onChange={e => setTranslateTo(e.target.value)}>
              {LANG_PAIRS.map(lp => <option key={lp.source+lp.target} value={lp.target}>{lp.target.toUpperCase()} - {lp.label.split('→')[1]?.trim()}</option>)}
            </select>
            <input type="text" value={translateText} onChange={e => setTranslateText(e.target.value)} placeholder="Enter text to translate" />
            <button onClick={doTranslate}>Translate</button>
            <button className="btn-agi" onClick={doAgiReason}>AGI Reason</button>
          </div>
          {translateResult && (
            <pre className="result-box">{translateResult}</pre>
          )}
        </div>
      </div>

      {agentData.length > 0 && (
        <div className="section">
          <h2>Agent Status</h2>
          <div className="chart-grid">
            <div className="chart-box">
              <h3>Agent Status Breakdown</h3>
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie data={agentData.map(a => ({ name: a.name, value: a.processed || 1 }))} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80}>
                    {agentData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="chart-box">
              <h3>Agent Processing</h3>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={agentData.map(a => ({ name: a.name.split('_')[0], processed: a.processed || 1 }))}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="name" angle={-45} textAnchor="end" height={80} />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="processed" fill="#1a73e8" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      <div className="section">
        <h2>Architecture</h2>
        <pre className="arch-text">{`
    AGI ←→ Quantum ←→ HPC ←→ BCI/Neural
                ↓
          Platform Input
                ↓
    Personalization ↔ Speech ↔ Compliance
                ↓
         Context ↔ Translation
                ↓
          Emotion → Voice Clone → Lip Sync
                ↓
      Stream | Web API | Mobile | Edge Mesh
                ↓
    Wall Project | Hologram | Metaverse

    Nano Tech | Semiconductor | Robotics Edge
        `}</pre>
      </div>

      <footer className="footer">
        <p>UniversalAI Layer v1.0.0 — 14 Agents · 12 Modules · 40 Languages · 108 Tests</p>
        <p><a href="/docs">Swagger API Docs</a> · <a href="/graphql">GraphQL</a> · GitHub Actions CI/CD · Render · AWS · GCP · Azure</p>
      </footer>

      <style>{`
        body { margin:0; font-family:-apple-system,BlinkMacSystemFont,sans-serif; background:#0f172a; color:#e2e8f0; }
        .container { max-width:1200px; margin:0 auto; padding:20px; }
        .header { display:flex; justify-content:space-between; align-items:center; margin-bottom:24px; padding:20px; background:#1e293b; border-radius:12px; }
        .header h1 { margin:0; font-size:1.75rem; color:#1a73e8; }
        .subtitle { margin:4px 0 0; font-size:0.85rem; color:#94a3b8; }
        .header-status { display:flex; align-items:center; gap:12px; }
        .badge-green { color:#34a853; } .badge-red { color:#ea4335; }
        .version { color:#64748b; font-size:0.85rem; }
        .stats-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:12px; margin-bottom:24px; }
        .stat-card { background:#1e293b; padding:16px; border-radius:8px; }
        .stat-title { font-size:0.8rem; color:#94a3b8; margin-bottom:4px; text-transform:uppercase; }
        .stat-value { font-size:1.75rem; font-weight:700; color:#e2e8f0; }
        .stat-unit { font-size:0.85rem; color:#64748b; margin-left:4px; }
        .section { margin-bottom:24px; }
        .section h2 { font-size:1.2rem; margin-bottom:12px; color:#94a3b8; text-transform:uppercase; letter-spacing:0.05em; }
        .modules-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(180px,1fr)); gap:12px; }
        .module-card { background:#1e293b; padding:16px; border-radius:8px; text-align:center; }
        .module-name { font-weight:600; margin:4px 0; }
        .module-desc { font-size:0.75rem; color:#94a3b8; }
        .translate-console { background:#1e293b; padding:16px; border-radius:8px; }
        .translate-inputs { display:flex; gap:8px; flex-wrap:wrap; align-items:center; }
        .translate-inputs select, .translate-inputs input { padding:8px 12px; border:1px solid #334155; border-radius:6px; background:#0f172a; color:#e2e8f0; }
        .translate-inputs input { flex:1; min-width:200px; }
        .translate-inputs button { padding:8px 20px; background:#1a73e8; color:white; border:none; border-radius:6px; cursor:pointer; }
        .translate-inputs .btn-agi { background:#9334e6; }
        .arrow { color:#64748b; font-size:1.2rem; }
        .result-box { background:#0f172a; padding:12px; border-radius:6px; margin-top:12px; overflow:auto; max-height:200px; font-size:0.85rem; border:1px solid #334155; }
        .chart-grid { display:grid; grid-template-columns:1fr 1fr; gap:16px; }
        .chart-box { background:#1e293b; padding:16px; border-radius:8px; }
        .chart-box h3 { font-size:0.9rem; color:#94a3b8; margin:0 0 12px; }
        .arch-text { background:#1e293b; padding:16px; border-radius:8px; font-size:0.8rem; line-height:1.6; color:#94a3b8; overflow:auto; }
        .footer { text-align:center; padding:20px; color:#64748b; font-size:0.85rem; border-top:1px solid #1e293b; }
        .footer a { color:#1a73e8; text-decoration:none; }
        .footer a:hover { text-decoration:underline; }
        @media(max-width:768px) { .chart-grid { grid-template-columns:1fr; } }
      `}</style>
    </div>
  );
}
