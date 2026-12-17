import React, { useState } from 'react';
import { CheckCircle2, Server, X, XCircle } from 'lucide-react';
import { campusFlowApi } from '../api/campusflow';

export default function SettingsModal({
  apiBaseUrl,
  onSaveApiBaseUrl,
  onClose,
}) {
  const [draftUrl, setDraftUrl] = useState(apiBaseUrl);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState(null);

  const handleTest = async () => {
    const cleaned = draftUrl.trim().replace(/\/+$/, '');
    setTesting(true);
    setTestResult(null);
    try {
      const [health, root] = await Promise.all([
        campusFlowApi.getHealth(cleaned),
        campusFlowApi.getRoot(cleaned),
      ]);
      setTestResult({
        ok: true,
        message: `Connected to ${root.service || 'CampusFlow'} (${health.status})`,
      });
    } catch (err) {
      setTestResult({
        ok: false,
        message: err.message || 'Unable to reach backend server',
      });
    } finally {
      setTesting(false);
    }
  };

  const handleSave = (e) => {
    e.preventDefault();
    onSaveApiBaseUrl(draftUrl);
    onClose();
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            marginBottom: 16,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <Server size={18} color="#2563eb" />
            <h2 style={{ margin: 0, fontSize: 16 }}>Backend Connection Settings</h2>
          </div>
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClose}>
            <X size={16} />
          </button>
        </div>

        <form onSubmit={handleSave} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div>
            <label
              style={{
                display: 'block',
                fontSize: 12.5,
                fontWeight: 600,
                color: '#475569',
                marginBottom: 6,
              }}
            >
              FastAPI Base URL
            </label>
            <input
              type="url"
              required
              className="input mono"
              style={{ width: '100%' }}
              value={draftUrl}
              onChange={(e) => setDraftUrl(e.target.value)}
              placeholder="http://127.0.0.1:8001"
            />
            <div style={{ fontSize: 12, color: '#94a3b8', marginTop: 6 }}>
              Start backend with:{' '}
              <code className="mono">uvicorn src.api.main:app --reload --port 8001</code>
            </div>
          </div>

          {testResult && (
            <div className={`banner ${testResult.ok ? 'success' : 'error'}`}>
              <div className="banner-left">
                {testResult.ok ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
                <span>{testResult.message}</span>
              </div>
            </div>
          )}

          <div
            style={{
              background: 'rgba(139, 92, 246, 0.08)',
              border: '1px solid var(--border)',
              borderRadius: 10,
              padding: 12,
              fontSize: 12,
              color: 'var(--text-muted)',
            }}
          >
            <div style={{ fontWeight: 700, marginBottom: 6, color: 'var(--text-main)' }}>
              Integrated API Endpoints
            </div>
            <div className="mono" style={{ display: 'grid', gap: 4 }}>
              <div>GET /health • GET /analytics/summary</div>
              <div>POST /videos/upload • GET /videos • GET /videos/&#123;id&#125;/file</div>
              <div>POST /images/upload • POST /images/upload-batch • GET /images/&#123;id&#125;/annotated</div>
              <div>POST /traffic/process/&#123;id&#125; • POST /traffic/process-image/&#123;id&#125;</div>
              <div>POST /parking/process/&#123;id&#125; • POST /parking/process-image/&#123;id&#125;</div>
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', gap: 10, marginTop: 4 }}>
            <button
              type="button"
              className="btn"
              onClick={handleTest}
              disabled={testing}
            >
              {testing ? 'Testing...' : 'Test Connection'}
            </button>
            <div style={{ display: 'flex', gap: 8 }}>
              <button type="button" className="btn" onClick={onClose}>
                Cancel
              </button>
              <button type="submit" className="btn btn-primary">
                Save & Reconnect
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}
