const API_BASE = 'http://localhost:8000/api';

export const uploadFile = async (file) => {
    const formData = new FormData();
    formData.append('file', file);
    const res = await fetch(`${API_BASE}/upload`, {
        method: 'POST',
        body: formData,
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
};

export const connectDb = async (uri, tableName) => {
    const res = await fetch(`${API_BASE}/connect`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ uri, table_name: tableName }),
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
};

export const getAnomalies = async (tableId) => {
    const res = await fetch(`${API_BASE}/tables/${tableId}/anomalies`);
    if (!res.ok) throw new Error(await res.text());
    return res.json();
};

export const performRowAction = async (tableId, rowId, action, newData = null) => {
    const res = await fetch(`${API_BASE}/tables/${tableId}/rows/${rowId}/action`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action, new_data: newData }),
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
};

export const aiCompleteRow = async (tableId, rowId) => {
    const res = await fetch(`${API_BASE}/tables/${tableId}/rows/${rowId}/ai_complete`, {
        method: 'POST',
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
};

export const listSessions = async () => {
    const res = await fetch(`${API_BASE}/sessions`);
    if (!res.ok) throw new Error(await res.text());
    return res.json();
};
