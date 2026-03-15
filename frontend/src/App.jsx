import React, { useState, useEffect } from 'react';
import { uploadFile, connectDb, getAnomalies, performRowAction, aiCompleteRow } from './api';

function App() {
  const [tableInfo, setTableInfo] = useState(null);
  const [anomalies, setAnomalies] = useState([]);
  const [selectedAnomaly, setSelectedAnomaly] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [history, setHistory] = useState([]);
  const [activeTab, setActiveTab] = useState('upload'); // 'upload', 'db', 'history'

  // DB Connection Form
  const [dbUri, setDbUri] = useState('');
  const [dbTable, setDbTable] = useState('');

  useEffect(() => {
    if (activeTab === 'history') {
      loadHistory();
    }
  }, [activeTab]);

  const loadHistory = async () => {
    try {
      setLoading(true);
      const data = await listSessions();
      setHistory(data);
    } catch (err) {
      setError("Failed to load history: " + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    const file = e.target.file.files[0];
    if (!file) return;
    try {
      setLoading(true); setError(null);
      const data = await uploadFile(file);
      setTableInfo(data);
      await fetchAnomalies(data.table_id);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleDbConnect = async (e) => {
    e.preventDefault();
    try {
      setLoading(true); setError(null);
      const data = await connectDb(dbUri, dbTable);
      setTableInfo(data);
      await fetchAnomalies(data.table_id);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const fetchAnomalies = async (tableId) => {
    try {
      const data = await getAnomalies(tableId);
      const anos = data.anomalies || [];
      setAnomalies(anos);
      if (anos.length > 0) {
        setSelectedAnomaly(anos[0]);
      }
    } catch (err) {
      setError('Failed to fetch anomalies: ' + err.message);
    }
  };

  const resolveAnomaly = (rowId) => {
    const remaining = anomalies.filter(a => a.row_id !== rowId);
    setAnomalies(remaining);
    if (remaining.length > 0) {
      const index = anomalies.findIndex(a => a.row_id === rowId);
      const nextAnomaly = remaining[index] || remaining[remaining.length - 1];
      setSelectedAnomaly(nextAnomaly);
    } else {
      setSelectedAnomaly(null);
    }
  };

  return (
    <div className="container animate-fade">
      <header style={{ marginBottom: '2rem', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end' }}>
        <div>
          <h1 className="title" style={{ textAlign: 'left', marginBottom: '0.2rem' }}>Data Integrity Shield AI</h1>
          <p style={{ color: 'var(--text-secondary)' }}>Automated anomaly detection and AI-assisted data correction.</p>
        </div>
        {tableInfo && (
          <button className="btn" onClick={() => { setTableInfo(null); setAnomalies([]); setSelectedAnomaly(null) }}>
            Start New Scan
          </button>
        )}
      </header>

      {!tableInfo ? (
        <div className="glass-panel" style={{ maxWidth: '600px', margin: '2rem auto' }}>
          {loading && (
            <div className="loader-overlay animate-fade">
              <div className="spinner"></div>
              <div className="loader-text animate-pulse">Processing Data...</div>
            </div>
          )}
          <div style={{ display: 'flex', gap: '1rem', marginBottom: '2rem' }}>
            <button
              className={`btn ${activeTab === 'upload' ? 'btn-primary' : ''}`}
              onClick={() => setActiveTab('upload')}
              style={{ flex: 1 }}
            >
              Upload
            </button>
            <button
              className={`btn ${activeTab === 'db' ? 'btn-primary' : ''}`}
              onClick={() => setActiveTab('db')}
              style={{ flex: 1 }}
            >
              DB Sync
            </button>
            <button
              className={`btn ${activeTab === 'history' ? 'btn-primary' : ''}`}
              onClick={() => setActiveTab('history')}
              style={{ flex: 1 }}
            >
              History
            </button>
          </div>

          {activeTab === 'upload' && (
            <form onSubmit={handleUpload}>
              <h2 className="subtitle">Import Local File</h2>
              <input type="file" name="file" accept=".csv,.tsv,.xlsx,.xls,.txt" style={{ marginBottom: '1.5rem' }} />
              <button className="btn btn-primary" type="submit" disabled={loading} style={{ width: '100%' }}>
                Start Intelligence Scan
              </button>
            </form>
          )}

          {activeTab === 'db' && (
            <form onSubmit={handleDbConnect}>
              <h2 className="subtitle">Database Connection</h2>
              <input type="text" placeholder="SQLAlchemy URI" value={dbUri} onChange={(e) => setDbUri(e.target.value)} required style={{ marginBottom: '1rem' }} />
              <input type="text" placeholder="Table Name" value={dbTable} onChange={(e) => setDbTable(e.target.value)} required style={{ marginBottom: '1.5rem' }} />
              <button className="btn btn-primary" type="submit" disabled={loading} style={{ width: '100%' }}>
                Fetch & Analyze
              </button>
            </form>
          )}

          {activeTab === 'history' && (
            <div>
              <h2 className="subtitle">Recent Sessions</h2>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.8rem' }}>
                {history.map(session => (
                  <div key={session.id} className="suggestion-item" onClick={() => {
                    setTableInfo({ table_id: session.id, filename: session.filename, columns: session.columns, rows: session.total_rows });
                    fetchAnomalies(session.id);
                  }}>
                    <div className="id-tag">{new Date(session.created_at).toLocaleString()}</div>
                    <div className="reason">{session.filename}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '0.4rem' }}>
                      {session.total_rows} rows • {session.columns.length} columns
                    </div>
                  </div>
                ))}
                {history.length === 0 && !loading && (
                  <p style={{ textAlign: 'center', color: 'var(--text-secondary)' }}>No previous sessions found.</p>
                )}
              </div>
            </div>
          )}

          {error && <div style={{ color: 'var(--danger-color)', marginTop: '1.5rem', padding: '1rem', background: 'rgba(239, 68, 68, 0.1)', borderRadius: '12px', border: '1px solid rgba(239, 68, 68, 0.2)' }}>{error}</div>}
        </div>
      ) : (
        <div>
          <div className="mini-stats">
            <div className="stat-card">
              <span className="stat-label">Total Rows Scan</span>
              <span className="stat-value">{tableInfo.rows}</span>
            </div>
            <div className="stat-card">
              <span className="stat-label">Issues Found</span>
              <span className="stat-value" style={{ color: 'var(--warning-color)' }}>{anomalies.length}</span>
            </div>
            <div className="stat-card">
              <span className="stat-label">Accuracy Score</span>
              <span className="stat-value" style={{ color: 'var(--success-color)' }}>{Math.max(0, 100 - (anomalies.length / tableInfo.rows * 100)).toFixed(1)}%</span>
            </div>
          </div>

          <div className="app-layout">
            <aside className="sidebar-suggestions">
              <h3 style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: '1rem', letterSpacing: '0.05em' }}>
                AI Recommendations Queue
              </h3>
              {anomalies.map((ano, idx) => (
                <div
                  key={`${ano.row_id}-${idx}`}
                  className={`suggestion-item animate-fade ${selectedAnomaly?.row_id === ano.row_id ? 'active' : ''}`}
                  onClick={() => setSelectedAnomaly(ano)}
                >
                  <div className="id-tag">Anomaly ID: {ano.row_id}</div>
                  <div className="reason">{ano.reason}</div>
                </div>
              ))}
              {anomalies.length === 0 && (
                <div style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-secondary)' }}>
                  All clear! No issues found.
                </div>
              )}
            </aside>

            <main className="analysis-canvas">
              {selectedAnomaly ? (
                <AnomalyReview
                  tableId={tableInfo.table_id}
                  anomaly={selectedAnomaly}
                  columns={tableInfo.columns}
                  onResolved={resolveAnomaly}
                />
              ) : (
                <div className="glass-panel flex-center" style={{ height: '100%', flexDirection: 'column', gap: '1rem' }}>
                  <div style={{ fontSize: '3rem' }}>🎉</div>
                  <h2 className="subtitle">Review Cycle Complete</h2>
                  <p style={{ color: 'var(--text-secondary)' }}>Your data is now clean and verified.</p>
                </div>
              )}
            </main>
          </div>
        </div>
      )}
    </div>
  );
}

function AnomalyReview({ tableId, anomaly, columns, onResolved }) {
  const [data, setData] = useState(anomaly.data);
  const [aiData, setAiData] = useState(null);
  const [thought, setThought] = useState('');
  const [loading, setLoading] = useState(false);
  const [mode, setMode] = useState('view'); // view, edit

  // Reset state when anomaly changes
  useEffect(() => {
    setData(anomaly.data);
    setAiData(null);
    setThought('');
    setMode('view');
    triggerAiAnalysis();
  }, [anomaly]);

  const triggerAiAnalysis = async () => {
    try {
      setLoading(true);
      const resp = await aiCompleteRow(tableId, anomaly.row_id);
      setAiData(resp.suggested_data);
      setThought(resp.thought);
    } catch (err) {
      console.error('AI Analysis failed:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleAction = async (action, finalData = null) => {
    try {
      setLoading(true);
      await performRowAction(tableId, anomaly.row_id, action, finalData);
      onResolved(anomaly.row_id);
    } catch (err) {
      alert('Action error: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const applyAiSuggestion = () => {
    if (aiData) {
      setData(aiData);
      setMode('edit');
    }
  };

  const displayColumns = Array.from(new Set([...columns, ...Object.keys(data)]));

  return (
    <div className="animate-fade">
      <div className="ai-reasoning-box">
        <div className="ai-reasoning-title">
          <span className={loading ? "animate-pulse" : ""}>🤖</span> AI Reasoning & Analysis
        </div>
        {loading && !thought ? (
          <div className="ai-reasoning-text" style={{ opacity: 0.6 }}>
            Processing data features... Calculating correction probability...
          </div>
        ) : (
          <div className="ai-reasoning-text">
            {thought || "The system is evaluating the data structure for this specific record."}
          </div>
        )}
      </div>

      <div className="glass-panel">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
          <div>
            <h3 className="subtitle" style={{ margin: 0 }}>Record Workspace</h3>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Modify values directly or use AI suggested corrections.</p>
          </div>
          <div style={{ display: 'flex', gap: '0.5rem' }}>
            <button className="btn btn-primary" onClick={applyAiSuggestion} disabled={!aiData || loading}>
              ✨ Auto-Apply AI
            </button>
            <button className="btn" onClick={() => setMode(mode === 'view' ? 'edit' : 'view')}>
              {mode === 'view' ? '✏️ Edit Mode' : '👁️ View Mode'}
            </button>
          </div>
        </div>

        <div className="table-container">
          <table>
            <thead>
              <tr>
                {displayColumns.map(c => <th key={c}>{c}</th>)}
              </tr>
            </thead>
            <tbody>
              <tr>
                {displayColumns.map(col => {
                  const isChanged = data[col] !== anomaly.data[col];
                  const isNew = !columns.includes(col);
                  return (
                    <td key={col}>
                      {mode === 'edit' ? (
                        <input
                          type="text"
                          value={data[col] === null || data[col] === undefined ? '' : data[col]}
                          onChange={(e) => setData({ ...data, [col]: e.target.value })}
                          style={{
                            borderBottom: isChanged ? '2px solid var(--success-color)' : '1px solid var(--border-color)',
                            background: isChanged ? 'rgba(16, 185, 129, 0.05)' : 'transparent',
                            color: isChanged ? 'var(--success-color)' : (isNew ? 'var(--primary-color)' : 'inherit')
                          }}
                        />
                      ) : (
                        <span style={{
                          color: data[col] === null ? 'var(--danger-color)' : (isChanged ? 'var(--success-color)' : (isNew ? 'var(--primary-color)' : 'inherit')),
                          fontWeight: isChanged ? '600' : 'normal'
                        }}>
                          {data[col] !== null && data[col] !== undefined ? String(data[col]) : 'NULL/EMPTY'}
                        </span>
                      )}
                    </td>
                  );
                })}
              </tr>
            </tbody>
          </table>
        </div>

        <div className="action-bar" style={{ marginTop: '2.5rem', justifyContent: 'flex-end', borderTop: '1px solid var(--border-color)', paddingTop: '1.5rem' }}>
          <button className="btn" onClick={() => handleAction('ignore')} disabled={loading}>
            Skip Logic
          </button>
          <button className="btn btn-danger" onClick={() => handleAction('delete')} disabled={loading}>
            Discard Row
          </button>
          {(mode === 'edit' || data !== anomaly.data) && (
            <button className="btn btn-success" onClick={() => handleAction('update', data)} disabled={loading} style={{ paddingLeft: '2.5rem', paddingRight: '2.5rem' }}>
              Finalize Correction
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;
