import React from 'react';
import { Eye, ExternalLink, Image as ImageIcon, Loader2, Play, RefreshCw } from 'lucide-react';
import { campusFlowApi } from '../api/campusflow';
import { congestionBadgeClass, engineLabel, formatDateTime } from '../utils/formatters';

export default function ImageQueueCard({
  images,
  apiBaseUrl,
  localImageUrls,
  processingImageId,
  onProcessImage,
  onPreviewImage,
  onRefresh,
  isDemoMode,
}) {
  return (
    <div className="card">
      <div className="card-header" style={{ alignItems: 'center', flexWrap: 'wrap' }}>
        <div>
          <h2 className="card-title">Uploaded Images &amp; Detection ({images.length})</h2>
          <p className="card-subtitle">
            {isDemoMode
              ? 'Local demo snapshots'
              : 'Synced with SQLite via GET /images and POST /traffic/process-image/{image_id}'}
          </p>
        </div>

        <button type="button" className="btn btn-sm" onClick={onRefresh}>
          <RefreshCw size={13} />
          Refresh Images
        </button>
      </div>

      {images.length === 0 ? (
        <div className="empty-state">
          <ImageIcon size={32} color="#94a3b8" />
          <h3>No Images Uploaded Yet</h3>
          <p>
            Switch the upload panel above to <strong>Image (JPG/PNG)</strong> to upload a
            road snapshot and detect vehicles.
          </p>
        </div>
      ) : (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Preview</th>
                <th>Image</th>
                <th>Category</th>
                <th>Status</th>
                <th>Detection Results</th>
                <th>Uploaded</th>
                <th style={{ textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {images.map((img) => {
                const isProcessing = processingImageId === img.image_id;
                const analytics = img.traffic_analytics;
                const rawImgSrc =
                  localImageUrls[img.image_id] ||
                  (!isDemoMode ? campusFlowApi.getImageFileUrl(img.image_id, apiBaseUrl) : '');
                const imgSrc =
                  analytics && !isDemoMode
                    ? campusFlowApi.getAnnotatedImageUrl(img.image_id, apiBaseUrl)
                    : rawImgSrc;

                return (
                  <tr key={img.image_id}>
                    <td style={{ width: 84 }}>
                      {rawImgSrc ? (
                        <button
                          type="button"
                          onClick={() => onPreviewImage && onPreviewImage(img)}
                          title="Open bounding box preview"
                          style={{
                            padding: 0,
                            border: 'none',
                            background: 'transparent',
                            display: 'block',
                          }}
                        >
                          <img
                            src={imgSrc || rawImgSrc}
                            alt={img.filename}
                            style={{
                              width: 72,
                              height: 48,
                              objectFit: 'cover',
                              borderRadius: 6,
                              border: '1px solid var(--border)',
                              display: 'block',
                            }}
                          />
                        </button>
                      ) : (
                        <div
                          style={{
                            width: 64,
                            height: 44,
                            borderRadius: 6,
                            background: '#f1f5f9',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                          }}
                        >
                          <ImageIcon size={16} color="#94a3b8" />
                        </div>
                      )}
                    </td>
                    <td>
                      <div style={{ fontWeight: 600 }}>{img.filename}</div>
                      <div className="mono" style={{ fontSize: 11.5, color: '#64748b' }}>
                        {img.image_id.slice(0, 8)}...
                      </div>
                    </td>
                    <td>
                      <span className={`badge badge-${img.category}`}>{img.category}</span>
                    </td>
                    <td>
                      <span className={`badge badge-${img.status}`}>{img.status}</span>
                    </td>
                    <td>
                      {analytics ? (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                            <span>
                              <strong>{analytics.total_vehicles}</strong> vehicles
                            </span>
                            <span className={congestionBadgeClass(analytics.congestion_level)}>
                              {analytics.congestion_level}
                            </span>
                            <span className="badge badge-engine">
                              {engineLabel(analytics.engine)}
                            </span>
                          </div>
                          <div className="mono" style={{ fontSize: 11.5, color: '#64748b' }}>
                            cars:{analytics.vehicle_classification?.cars ?? 0} · 2W:
                            {analytics.vehicle_classification?.motorcycles ?? 0} · bus:
                            {analytics.vehicle_classification?.buses ?? 0} · truck:
                            {analytics.vehicle_classification?.trucks ?? 0}
                          </div>
                        </div>
                      ) : (
                        <span style={{ color: '#94a3b8' }}>Pending detection</span>
                      )}
                    </td>
                    <td style={{ fontSize: 12.5, color: '#64748b' }}>
                      {formatDateTime(img.uploaded_at)}
                    </td>
                    <td>
                      <div
                        style={{
                          display: 'flex',
                          justifyContent: 'flex-end',
                          alignItems: 'center',
                          gap: 8,
                        }}
                      >
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          disabled={isProcessing}
                          onClick={() => onProcessImage(img.image_id)}
                        >
                          {isProcessing ? (
                            <>
                              <Loader2 size={13} className="spin" />
                              Detecting
                            </>
                          ) : (
                            <>
                              <Play size={13} />
                              {img.status === 'processed' ? 'Re-run' : 'Detect'}
                            </>
                          )}
                        </button>

                        {rawImgSrc && (
                          <button
                            type="button"
                            className="btn btn-sm"
                            onClick={() => onPreviewImage && onPreviewImage(img)}
                          >
                            <Eye size={13} />
                            Preview
                          </button>
                        )}

                        {imgSrc && (
                          <a
                            href={imgSrc}
                            target="_blank"
                            rel="noreferrer"
                            className="btn btn-sm"
                            style={{ textDecoration: 'none' }}
                          >
                            <ExternalLink size={13} />
                            Open
                          </a>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
