import React, { useEffect } from 'react';
import { ExternalLink, Loader2, Play, RefreshCw, X } from 'lucide-react';
import AnnotatedImageCanvas from './AnnotatedImageCanvas';
import { campusFlowApi } from '../api/campusflow';
import { evaluateBackendTrafficWithByox } from '../utils/byoxEngine';
import { congestionBadgeClass, engineLabel, formatDateTime } from '../utils/formatters';

export default function ImageLightboxModal({
  image,
  imageSrc,
  apiBaseUrl,
  isDemoMode,
  isProcessing,
  onProcessImage,
  onClose,
}) {
  useEffect(() => {
    const onKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [onClose]);

  if (!image) return null;

  const analytics = image.traffic_analytics;
  const byox = evaluateBackendTrafficWithByox(analytics);
  const detections = analytics?.detections || [];
  const annotatedUrl = !isDemoMode
    ? campusFlowApi.getAnnotatedImageUrl(image.image_id, apiBaseUrl)
    : '';

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal-card lightbox-modal"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="card-header" style={{ marginBottom: 14 }}>
          <div>
            <h2 className="card-title">{image.filename}</h2>
            <p className="card-subtitle">
              Uploaded {formatDateTime(image.uploaded_at)} • Category: {image.category} •{' '}
              {detections.length} bounding box{detections.length === 1 ? '' : 'es'}
            </p>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <button
              type="button"
              className="btn btn-primary btn-sm"
              disabled={isProcessing}
              onClick={() => onProcessImage(image.image_id)}
            >
              {isProcessing ? (
                <>
                  <Loader2 size={13} className="spin" />
                  Detecting...
                </>
              ) : analytics ? (
                <>
                  <RefreshCw size={13} />
                  Re-run Detection
                </>
              ) : (
                <>
                  <Play size={13} />
                  Run Detection
                </>
              )}
            </button>
            {annotatedUrl && analytics && (
              <a
                href={annotatedUrl}
                target="_blank"
                rel="noreferrer"
                className="btn btn-sm"
                style={{ textDecoration: 'none' }}
              >
                <ExternalLink size={13} />
                Open Annotated JPG
              </a>
            )}
            <button type="button" className="btn btn-ghost btn-sm" onClick={onClose}>
              <X size={16} />
            </button>
          </div>
        </div>

        <div className="lightbox-body">
          <div className="lightbox-image-pane">
            {imageSrc ? (
              <AnnotatedImageCanvas
                src={imageSrc}
                alt={image.filename}
                detections={detections}
                imageWidth={analytics?.image_width}
                imageHeight={analytics?.image_height}
                maxHeight={520}
              />
            ) : (
              <div className="empty-state">Image preview unavailable</div>
            )}
          </div>

          <div className="lightbox-analytics-pane">
            {!analytics ? (
              <div className="empty-state" style={{ padding: '32px 14px' }}>
                <h3>No Analytics Yet</h3>
                <p>Click Run Detection above to detect vehicles and draw bounding boxes.</p>
              </div>
            ) : (
              <>
                <div className="lightbox-metrics-grid">
                  <div className="metric-box">
                    <div className="metric-label">Vehicles Detected</div>
                    <div className="metric-val">{analytics.total_vehicles}</div>
                  </div>
                  <div className="metric-box">
                    <div className="metric-label">Congestion Index</div>
                    <div className="metric-val">
                      {Number(
                        analytics.congestion_index ??
                          byox?.metrics?.congestion_index ??
                          0,
                      ).toFixed(3)}
                    </div>
                  </div>
                  <div className="metric-box">
                    <div className="metric-label">PCU Demand</div>
                    <div className="metric-val">
                      {analytics.weighted_demand_pcu ??
                        byox?.metrics?.weighted_demand_pcu ??
                        0}
                    </div>
                  </div>
                  <div className="metric-box">
                    <div className="metric-label">Est. Queue Length</div>
                    <div className="metric-val">
                      {analytics.queue_length_pcu ?? byox?.estimatedQueuePcu ?? 0} PCU
                      {analytics.queue_length_meters ? (
                        <span style={{ fontSize: 11, color: 'var(--text-muted)', display: 'block' }}>
                          ~{analytics.queue_length_meters} m
                        </span>
                      ) : null}
                    </div>
                  </div>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                  <span className={congestionBadgeClass(analytics.congestion_level)}>
                    {analytics.congestion_level}
                  </span>
                  <span className="badge badge-engine">{engineLabel(analytics.engine)}</span>
                  <span className="badge source-pill">Actual Computed</span>
                </div>

                <div className="metric-box">
                  <div className="metric-label" style={{ marginBottom: 8 }}>
                    Class Breakdown
                  </div>
                  <div className="mono" style={{ fontSize: 12, display: 'grid', gap: 4 }}>
                    <div>Cars: {analytics.vehicle_classification?.cars ?? 0}</div>
                    <div>Motorcycles / 2W: {analytics.vehicle_classification?.motorcycles ?? 0}</div>
                    <div>Buses: {analytics.vehicle_classification?.buses ?? 0}</div>
                    <div>Trucks: {analytics.vehicle_classification?.trucks ?? 0}</div>
                  </div>
                </div>

                {byox && (
                  <div className="metric-box">
                    <div className="metric-label" style={{ marginBottom: 4 }}>
                      Gate Recommendation ({byox.decision.priority})
                    </div>
                    <div className="mono" style={{ fontSize: 11.5, color: 'var(--cyan)', marginBottom: 4 }}>
                      {byox.decision.action_code}
                    </div>
                    <div style={{ fontSize: 12.5, lineHeight: 1.45 }}>
                      {byox.decision.summary}
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
