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
import { campusFlowApi } from '../api/campusflow';
import AnnotatedImageCanvas from './AnnotatedImageCanvas';
import { ClassificationBreakdown } from './Charts';
import SimulationChart from './SimulationChart';
import { evaluateBackendTrafficWithByox } from '../utils/byoxEngine';
import { buildMediaItems } from '../utils/mediaItems';
import {
  congestionBadgeClass,
  engineLabel,
  formatDateTime,
} from '../utils/formatters';

export default function TrafficView({
  videos = [],
  images = [],
  apiBaseUrl,
  selectedMediaKey,
  onSelectMedia,
  onRunTraffic,
  onProcessImage,
  onPreviewImage,
  processingId,
  processingImageId,
  localPreviewUrls = {},
  localImageUrls = {},
  isDemoMode = false,
}) {
  const allItems = buildMediaItems(videos, images);
  const sortedItems = [...allItems].sort((a, b) => {
    const aScore = (a.traffic_analytics ? 2 : 0) + (a.category === 'traffic' ? 1 : 0);
    const bScore = (b.traffic_analytics ? 2 : 0) + (b.category === 'traffic' ? 1 : 0);
    return bScore - aScore;
  });

  const activeItem =
    sortedItems.find((item) => item.mediaKey === selectedMediaKey) ||
    sortedItems[0] ||
    null;
  const analytics = activeItem?.traffic_analytics || null;
  const byoxAssessment = evaluateBackendTrafficWithByox(analytics);
  const isImage = activeItem?.mediaType === 'image';
  const isProcessing = activeItem
    ? isImage
      ? processingImageId === activeItem.id
      : processingId === activeItem.id
    : false;

  const runAnalysis = () => {
    if (!activeItem) return;
    if (activeItem.mediaType === 'image') {
      onProcessImage(activeItem.id);
    } else {
      onRunTraffic(activeItem.id);
    }
  };

  const previewImageSrc =
    activeItem && isImage
      ? localImageUrls[activeItem.id] ||
        (!isDemoMode ? campusFlowApi.getImageFileUrl(activeItem.id, apiBaseUrl) : '')
      : '';

  const previewVideoSrc =
    activeItem && !isImage
      ? localPreviewUrls[activeItem.id] ||
        (!isDemoMode ? campusFlowApi.getVideoFileUrl(activeItem.id, apiBaseUrl) : '')
      : '';

  const videoTimelineSteps =
    !isImage && Array.isArray(analytics?.timeline) && analytics.timeline.length > 1
      ? analytics.timeline.map((pt, idx) => ({
          minute_offset: idx,
          clock_time: `${pt.timestamp_sec}s`,
          congestion_index: Number(pt.congestion_index || 0),
          queue_pcu: Number(pt.queue_length_pcu || 0),
        }))
      : null;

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
            Traffic Media:
          </span>
          <select
            className="select"
            value={activeItem?.mediaKey || ''}
            onChange={(e) => onSelectMedia(e.target.value)}
            disabled={sortedItems.length === 0}
            style={{ minWidth: 280 }}
          >
            {sortedItems.length === 0 ? (
              <option value="">No videos or images uploaded yet</option>
            ) : (
              sortedItems.map((item) => (
                <option key={item.mediaKey} value={item.mediaKey}>
                  [{item.mediaType === 'image' ? 'Image' : 'Video'}] {item.filename} ({item.status})
                </option>
              ))
            )}
          </select>

          {activeItem && (
            <>
              <span className={`badge badge-${activeItem.category}`}>
                {activeItem.category}
              </span>
              <span className={`badge badge-${activeItem.status}`}>
                {activeItem.status}
              </span>
            </>
          )}
        </div>

        {activeItem && (
          <button
            type="button"
            className="btn btn-primary"
            disabled={isProcessing}
            onClick={runAnalysis}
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

      {!activeItem ? (
        <div className="card empty-state">
          <Car size={36} color="#94a3b8" />
          <h3>No Uploads Available Yet</h3>
          <p>
            Upload any video or image from Media Acquisition (or enable Demo Preview) to
            inspect vehicle detection, classification charts, and BYOX congestion graphs.
          </p>
        </div>
      ) : !analytics ? (
        <div className="card empty-state">
          <Activity size={36} color="#2563eb" />
          <h3>Ready to Process: {activeItem.filename}</h3>
          <p>
            Stored at <code className="mono">{activeItem.file_path}</code>. Run AI detection
            to populate vehicle counts, classification charts, and congestion graphs.
          </p>
          <button
            type="button"
            className="btn btn-primary"
            disabled={isProcessing}
            onClick={runAnalysis}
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
                <span>{isImage ? 'Detected Vehicles' : 'Unique Vehicles'}</span>
                <div className="kpi-icon" style={{ background: '#eff6ff', color: '#2563eb' }}>
                  <Car size={18} />
                </div>
              </div>
              <div className="kpi-value">{analytics.total_unique_vehicles}</div>
              <div className="kpi-foot">
                {isImage ? 'Counted in uploaded snapshot' : 'Distinct tracked IDs across video'}
              </div>
            </div>

            <div className="kpi-card">
              <div className="kpi-top">
                <span>{isImage ? 'Est. Queue Length' : 'Incoming / Outgoing'}</span>
                <div className="kpi-icon" style={{ background: '#ecfeff', color: '#0284c7' }}>
                  <ArrowDownLeft size={18} />
                </div>
              </div>
              <div className="kpi-value">
                {isImage ? (
                  <>
                    {byoxAssessment?.estimatedQueuePcu ?? 0}{' '}
                    <span style={{ fontSize: 16, fontWeight: 500 }}>PCU</span>
                  </>
                ) : (
                  <>
                    {analytics.incoming_count}{' '}
                    <span style={{ fontSize: 18, color: '#94a3b8', fontWeight: 500 }}>/</span>{' '}
                    {analytics.outgoing_count}
                  </>
                )}
              </div>
              <div className="kpi-foot">
                {isImage
                  ? `${analytics.queue_length_meters ?? 0} m estimated queue`
                  : 'Midline crossing directional counts'}
              </div>
            </div>

            <div className="kpi-card">
              <div className="kpi-top">
                <span>PCU Traffic Load</span>
                <div className="kpi-icon" style={{ background: '#fffbeb', color: '#d97706' }}>
                  <Activity size={18} />
                </div>
              </div>
              <div className="kpi-value">
                {analytics.weighted_demand_pcu ?? analytics.traffic_density}
              </div>
              <div className="kpi-foot">
                CI: {Number(byoxAssessment?.metrics?.congestion_index ?? 0).toFixed(3)} (0–1 scale)
              </div>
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
                <div style={{ fontSize: 12.5, fontWeight: 700, marginBottom: 8, color: '#0f172a' }}>
                  Congestion Classification Thresholds (BYOX CI)
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 6, fontSize: 12.5 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span>
                      <span className="badge badge-low">Free Flow</span>
                    </span>
                    <span className="mono" style={{ color: '#475569' }}>
                      CI 0.00 – 0.30
                    </span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span>
                      <span className="badge badge-moderate">Moderate</span>
                    </span>
                    <span className="mono" style={{ color: '#475569' }}>
                      CI 0.31 – 0.55
                    </span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span>
                      <span className="badge badge-high">Heavy / Severe</span>
                    </span>
                    <span className="mono" style={{ color: '#475569' }}>
                      CI 0.56 – 1.00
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
                  {activeItem.file_path}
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
                  <div className="mono" style={{ fontSize: 20, fontWeight: 700, marginTop: 4, color: '#0f172a' }}>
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
                  <div className="mono" style={{ fontSize: 18, fontWeight: 700, marginTop: 4, color: '#0f172a' }}>
                    {byoxAssessment.metrics.weighted_demand_pcu} /{' '}
                    {byoxAssessment.estimatedQueuePcu} PCU
                  </div>
                  {byoxAssessment.queueMeters !== null && (
                    <div style={{ fontSize: 11, color: '#475569', marginTop: 2 }}>
                      ~{byoxAssessment.queueVehicles} veh • {byoxAssessment.queueMeters} m
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}

          {videoTimelineSteps && (
            <div className="card">
              <div className="card-header">
                <div>
                  <h2 className="card-title">Computed Video Congestion &amp; Queue Timeline</h2>
                  <p className="card-subtitle">
                    Actual sampled-frame Congestion Index and queue length across {activeItem.filename}
                  </p>
                </div>
                <span className="badge source-pill">Actual Computed</span>
              </div>
              <SimulationChart steps={videoTimelineSteps} />
            </div>
          )}

          {!isImage && previewVideoSrc && (
            <div className="card">
              <div className="card-header">
                <div>
                  <h2 className="card-title">Uploaded Footage Preview</h2>
                  <p className="card-subtitle">Playback of {activeItem.filename}</p>
                </div>
              </div>
              <video
                controls
                src={previewVideoSrc}
                style={{
                  width: '100%',
                  maxHeight: 380,
                  borderRadius: 10,
                  background: '#0b1220',
                }}
              />
            </div>
          )}

          {isImage && previewImageSrc && (
            <div className="card">
              <div className="card-header">
                <div>
                  <h2 className="card-title">Vehicle Detection Bounding Boxes</h2>
                  <p className="card-subtitle">
                    {activeItem.filename} • {(analytics.detections || []).length} detected vehicles
                  </p>
                </div>
                <span className="badge source-pill">Actual Computed</span>
              </div>
              <AnnotatedImageCanvas
                src={previewImageSrc}
                alt={activeItem.filename}
                detections={analytics.detections || []}
                imageWidth={analytics.image_width}
                imageHeight={analytics.image_height}
                maxHeight={460}
                onExpand={onPreviewImage ? () => onPreviewImage(activeItem) : undefined}
              />
            </div>
          )}
        </>
      )}
    </div>
  );
}
