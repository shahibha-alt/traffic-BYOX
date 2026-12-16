import React from 'react';
import {
  Activity,
  ArrowDownLeft,
  ArrowUpRight,
  Car,
  Cpu,
  Film,
  Loader2,
  Play,
  RefreshCw,
  ShieldAlert,
} from 'lucide-react';
import { ClassificationBreakdown } from './Charts';
import { evaluateBackendTrafficWithByox } from '../utils/byoxEngine';
import {
  congestionBadgeClass,
  engineLabel,
  formatDateTime,
} from '../utils/formatters';

export default function TrafficView({
  videos,
  selectedVideoId,
  onSelectVideo,
  onRunTraffic,
  processingId,
  localPreviewUrls,
}) {
  const trafficVideos = videos.filter((v) => v.category === 'traffic');
  const activeVideo =
    trafficVideos.find((v) => v.id === selectedVideoId) || trafficVideos[0] || null;
  const analytics = activeVideo?.traffic_analytics || null;
  const byoxAssessment = evaluateBackendTrafficWithByox(analytics);
  const isProcessing = activeVideo && processingId === activeVideo.id;

  const incoming = analytics?.incoming_count || 0;
  const outgoing = analytics?.outgoing_count || 0;
  const flowTotal = incoming + outgoing;
  const inPct = flowTotal > 0 ? Math.round((incoming / flowTotal) * 100) : 50;
  const outPct = flowTotal > 0 ? 100 - inPct : 50;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      {/* Video Selector Bar */}
      <div
        className="card"
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 14,
          flexWrap: 'wrap',
          padding: '14px 18px',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
          <span style={{ fontSize: 13, fontWeight: 600, color: '#475569' }}>
            Traffic Video:
          </span>
          <select
            className="select"
            value={activeVideo?.id || ''}
            onChange={(e) => onSelectVideo(Number(e.target.value))}
            disabled={trafficVideos.length === 0}
            style={{ minWidth: 260 }}
          >
            {trafficVideos.length === 0 ? (
              <option value="">No traffic videos uploaded yet</option>
            ) : (
              trafficVideos.map((v) => (
                <option key={v.id} value={v.id}>
                  #{v.id} — {v.filename} ({v.status})
                </option>
              ))
            )}
          </select>

          {activeVideo && (
            <span className={`badge badge-${activeVideo.status}`}>
              {activeVideo.status}
            </span>
          )}
        </div>

        {activeVideo && (
          <button
            type="button"
            className="btn btn-primary"
            disabled={isProcessing}
            onClick={() => onRunTraffic(activeVideo.id)}
          >
            {isProcessing ? (
              <>
                <Loader2 size={15} className="spin" />
                Processing Traffic...
              </>
            ) : analytics ? (
              <>
                <RefreshCw size={15} />
                Re-run Traffic Analysis
              </>
            ) : (
              <>
                <Play size={15} />
                Run Traffic Analysis
              </>
            )}
          </button>
        )}
      </div>

      {!activeVideo ? (
        <div className="card empty-state">
          <Car size={36} color="#94a3b8" />
          <h3>No Traffic Videos Available</h3>
          <p>
            Upload a traffic recording from the Video Acquisition tab or switch to Demo
            Preview mode to inspect vehicle tracking and congestion analytics.
          </p>
        </div>
      ) : !analytics ? (
        <div className="card empty-state">
          <Activity size={36} color="#2563eb" />
          <h3>Ready to Process: {activeVideo.filename}</h3>
          <p>
            This video is stored at <code className="mono">{activeVideo.file_path}</code>.
            Run the YOLO + ByteTrack pipeline to extract vehicle counts, direction flow,
            classification, and congestion level.
          </p>
          <button
            type="button"
            className="btn btn-primary"
            disabled={isProcessing}
            onClick={() => onRunTraffic(activeVideo.id)}
          >
            {isProcessing ? (
              <>
                <Loader2 size={15} className="spin" />
                Analyzing Frames...
              </>
            ) : (
              <>
                <Play size={15} />
                Run Traffic Analysis Now
              </>
            )}
          </button>
        </div>
      ) : (
        <>
          {/* KPI Row */}
          <div className="kpi-grid">
            <div className="kpi-card">
              <div className="kpi-top">
                <span>Unique Vehicles</span>
                <div className="kpi-icon" style={{ background: '#eff6ff', color: '#2563eb' }}>
                  <Car size={18} />
                </div>
              </div>
              <div className="kpi-value">{analytics.total_unique_vehicles}</div>
              <div className="kpi-foot">Distinct ByteTrack IDs across video</div>
            </div>

            <div className="kpi-card">
              <div className="kpi-top">
                <span>Incoming / Outgoing</span>
                <div className="kpi-icon" style={{ background: '#ecfeff', color: '#0284c7' }}>
                  <ArrowDownLeft size={18} />
                </div>
              </div>
              <div className="kpi-value">
                {analytics.incoming_count}{' '}
                <span style={{ fontSize: 18, color: '#94a3b8', fontWeight: 500 }}>/</span>{' '}
                {analytics.outgoing_count}
              </div>
              <div className="kpi-foot">Midline crossing directional counts</div>
            </div>

            <div className="kpi-card">
              <div className="kpi-top">
                <span>Traffic Density</span>
                <div className="kpi-icon" style={{ background: '#fffbeb', color: '#d97706' }}>
                  <Activity size={18} />
                </div>
              </div>
              <div className="kpi-value">{analytics.traffic_density}</div>
              <div className="kpi-foot">Avg vehicles per sampled frame</div>
            </div>

            <div className="kpi-card">
              <div className="kpi-top">
                <span>Congestion Level</span>
                <div className="kpi-icon" style={{ background: '#f8fafc', color: '#334155' }}>
                  <Cpu size={18} />
                </div>
              </div>
              <div style={{ paddingTop: 4 }}>
                <span
                  className={congestionBadgeClass(analytics.congestion_level)}
                  style={{ fontSize: 16, padding: '6px 14px' }}
                >
                  {analytics.congestion_level}
                </span>
              </div>
              <div className="kpi-foot">
                Engine: <code className="mono">{engineLabel(analytics.engine)}</code>
              </div>
            </div>
          </div>

          <div className="grid-asymmetric">
            {/* Classification Breakdown */}
            <div className="card">
              <div className="card-header">
                <div>
                  <h2 className="card-title">Vehicle Classification</h2>
                  <p className="card-subtitle">
                    Unique tracked vehicles grouped by COCO vehicle category
                  </p>
                </div>
                <span className="badge badge-engine">{analytics.frames_processed} frames</span>
              </div>
              <ClassificationBreakdown classification={analytics.vehicle_classification} />
            </div>

            {/* Directional Flow & Congestion Thresholds */}
            <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
              <div>
                <div className="card-header" style={{ marginBottom: 10 }}>
                  <div>
                    <h2 className="card-title">Directional Midline Flow</h2>
                    <p className="card-subtitle">
                      Vehicles crossing frame midline downward (in) vs upward (out)
                    </p>
                  </div>
                </div>

                <div
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    marginBottom: 8,
                    fontSize: 13,
                    fontWeight: 600,
                  }}
                >
                  <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, color: '#1d4ed8' }}>
                    <ArrowDownLeft size={15} /> Incoming: {incoming} ({inPct}%)
                  </span>
                  <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, color: '#0284c7' }}>
                    Outgoing: {outgoing} ({outPct}%) <ArrowUpRight size={15} />
                  </span>
                </div>
                <div className="flow-bar">
                  <div className="flow-in" style={{ width: `${inPct}%` }} />
                  <div className="flow-out" style={{ width: `${outPct}%` }} />
                </div>
              </div>

              <div
                style={{
                  background: '#f8fafc',
                  border: '1px solid #e2e8f0',
                  borderRadius: 10,
                  padding: 14,
                }}
              >
                <div style={{ fontSize: 12.5, fontWeight: 700, marginBottom: 8 }}>
                  Congestion Classification Thresholds
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 6, fontSize: 12.5 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span>
                      <span className="badge badge-low">Low</span>
                    </span>
                    <span className="mono" style={{ color: '#475569' }}>
                      density &lt; 3.0 vehicles/frame
                    </span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span>
                      <span className="badge badge-moderate">Moderate</span>
                    </span>
                    <span className="mono" style={{ color: '#475569' }}>
                      3.0 ≤ density &lt; 8.0
                    </span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span>
                      <span className="badge badge-high">High</span>
                    </span>
                    <span className="mono" style={{ color: '#475569' }}>
                      density ≥ 8.0 vehicles/frame
                    </span>
                  </div>
                </div>
              </div>

              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  fontSize: 12,
                  color: '#64748b',
                  borderTop: '1px solid #e2e8f0',
                  paddingTop: 12,
                }}
              >
                <span>
                  <Film size={13} style={{ verticalAlign: 'text-bottom', marginRight: 5 }} />
                  {activeVideo.file_path}
                </span>
                <span>Processed {formatDateTime(analytics.processed_at)}</span>
              </div>
            </div>
          </div>

          {byoxAssessment && (
            <div className="card">
              <div className="card-header">
                <div>
                  <h2 className="card-title">
                    Type-One Gate Decision Assessment (BYOX Model)
                  </h2>
                  <p className="card-subtitle">
                    Derived PCU demand, Congestion Index (0–1), and Atria Main Gate action
                  </p>
                </div>
                <span className="badge badge-engine">
                  {byoxAssessment.decision.priority} PRIORITY
                </span>
              </div>

              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
                  gap: 14,
                  alignItems: 'center',
                }}
              >
                <div
                  style={{
                    background: '#0b1220',
                    color: '#f8fafc',
                    borderRadius: 10,
                    padding: 14,
                    gridColumn: 'span 2',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
                    <ShieldAlert size={16} color="#38bdf8" />
                    <code className="mono" style={{ fontSize: 12.5, color: '#38bdf8', fontWeight: 600 }}>
                      {byoxAssessment.decision.action_code}
                    </code>
                  </div>
                  <div style={{ fontSize: 13.5, fontWeight: 500 }}>
                    {byoxAssessment.decision.summary}
                  </div>
                </div>

                <div
                  style={{
                    background: '#f8fafc',
                    border: '1px solid #e2e8f0',
                    borderRadius: 10,
                    padding: 12,
                  }}
                >
                  <div style={{ fontSize: 11.5, color: '#64748b', fontWeight: 600 }}>
                    BYOX Congestion Index
                  </div>
                  <div className="mono" style={{ fontSize: 20, fontWeight: 700, marginTop: 4 }}>
                    {byoxAssessment.metrics.congestion_index?.toFixed(3)}{' '}
                    <span style={{ fontSize: 12.5, color: '#475569' }}>
                      ({byoxAssessment.metrics.level})
                    </span>
                  </div>
                </div>

                <div
                  style={{
                    background: '#f8fafc',
                    border: '1px solid #e2e8f0',
                    borderRadius: 10,
                    padding: 12,
                  }}
                >
                  <div style={{ fontSize: 11.5, color: '#64748b', fontWeight: 600 }}>
                    Est. Demand / Queue
                  </div>
                  <div className="mono" style={{ fontSize: 18, fontWeight: 700, marginTop: 4 }}>
                    {byoxAssessment.metrics.weighted_demand_pcu} /{' '}
                    {byoxAssessment.estimatedQueuePcu} PCU
                  </div>
                </div>
              </div>
            </div>
          )}

          {localPreviewUrls[activeVideo.id] && (
            <div className="card">
              <div className="card-header">
                <div>
                  <h2 className="card-title">Uploaded Footage Preview</h2>
                  <p className="card-subtitle">Local browser playback of {activeVideo.filename}</p>
                </div>
              </div>
              <video
                controls
                src={localPreviewUrls[activeVideo.id]}
                style={{
                  width: '100%',
                  maxHeight: 380,
                  borderRadius: 10,
                  background: '#0b1220',
                }}
              />
            </div>
          )}
        </>
      )}
    </div>
  );
}
