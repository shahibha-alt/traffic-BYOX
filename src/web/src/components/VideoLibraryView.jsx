import React, { useState } from 'react';
import {
  Eye,
  Film,
  Loader2,
  Play,
  RefreshCw,
} from 'lucide-react';
import UploadPanel from './UploadPanel';
import ImageQueueCard from './ImageQueueCard';
import { congestionBadgeClass, formatDateTime } from '../utils/formatters';

export default function VideoLibraryView({
  videos,
  images,
  apiBaseUrl,
  localImageUrls,
  onUpload,
  uploading,
  onRunTraffic,
  onRunParking,
  onInspectVideo,
  onProcessImage,
  onPreviewImage,
  processingImageId,
  onRefresh,
  processingId,
  isDemoMode,
}) {
  const [filter, setFilter] = useState('all');
  const [spacesByVideo, setSpacesByVideo] = useState({});

  const filteredVideos =
    filter === 'all' ? videos : videos.filter((v) => v.category === filter);

  const getSpacesForVideo = (video) => {
    if (spacesByVideo[video.id] !== undefined) return spacesByVideo[video.id];
    return video.parking_analytics?.total_spaces || 10;
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      <UploadPanel
        onUpload={onUpload}
        uploading={uploading}
        disabled={false}
      />

      <div className="card">
        <div
          className="card-header"
          style={{ alignItems: 'center', flexWrap: 'wrap' }}
        >
          <div>
            <h2 className="card-title">Video Queue &amp; Processing</h2>
            <p className="card-subtitle">
              {isDemoMode
                ? 'Showing simulated preview recordings'
                : 'Synced with SQLite database via GET /videos'}
            </p>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
            <div className="pill-tabs">
              {[
                { id: 'all', label: `All (${videos.length})` },
                {
                  id: 'traffic',
                  label: `Traffic (${videos.filter((v) => v.category === 'traffic').length})`,
                },
                {
                  id: 'parking',
                  label: `Parking (${videos.filter((v) => v.category === 'parking').length})`,
                },
              ].map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  className={`pill-tab ${filter === tab.id ? 'active' : ''}`}
                  onClick={() => setFilter(tab.id)}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            <button type="button" className="btn btn-sm" onClick={onRefresh}>
              <RefreshCw size={13} />
              Refresh
            </button>
          </div>
        </div>

        {filteredVideos.length === 0 ? (
          <div className="empty-state">
            <Film size={32} color="#94a3b8" />
            <h3>No Videos Found</h3>
            <p>
              Upload an MP4 file above to store it in <code className="mono">uploads/</code>{' '}
              and queue it for traffic or parking analysis.
            </p>
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Video</th>
                  <th>Category</th>
                  <th>Status</th>
                  <th>Latest Analytics</th>
                  <th>Uploaded</th>
                  <th style={{ textAlign: 'right' }}>Pipeline Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredVideos.map((video) => {
                  const isProcessing = processingId === video.id;
                  return (
                    <tr key={video.id}>
                      <td className="mono" style={{ color: '#64748b' }}>
                        #{video.id}
                      </td>
                      <td>
                        <div style={{ fontWeight: 600 }}>{video.filename}</div>
                        <div className="mono" style={{ fontSize: 11.5, color: '#64748b' }}>
                          {video.file_path}
                        </div>
                      </td>
                      <td>
                        <span className={`badge badge-${video.category}`}>
                          {video.category}
                        </span>
                      </td>
                      <td>
                        <span className={`badge badge-${video.status}`}>
                          {video.status}
                        </span>
                      </td>
                      <td>
                        {video.category === 'traffic' && video.traffic_analytics ? (
                          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                            <span>
                              <strong>{video.traffic_analytics.total_unique_vehicles}</strong>{' '}
                              vehicles
                            </span>
                            <span
                              className={congestionBadgeClass(
                                video.traffic_analytics.congestion_level,
                              )}
                            >
                              {video.traffic_analytics.congestion_level}
                            </span>
                          </div>
                        ) : video.category === 'parking' && video.parking_analytics ? (
                          <span>
                            <strong>{video.parking_analytics.occupied_spaces}</strong> /{' '}
                            {video.parking_analytics.total_spaces} occupied (
                            {video.parking_analytics.occupancy_percentage}%)
                          </span>
                        ) : (
                          <span style={{ color: '#94a3b8' }}>Pending processing</span>
                        )}
                      </td>
                      <td style={{ fontSize: 12.5, color: '#64748b' }}>
                        {formatDateTime(video.uploaded_at)}
                      </td>
                      <td>
                        <div
                          style={{
                            display: 'flex',
                            justifyContent: 'flex-end',
                            alignItems: 'center',
                            gap: 8,
                            flexWrap: 'wrap',
                          }}
                        >
                          {video.category === 'parking' && (
                            <input
                              type="number"
                              min={1}
                              max={200}
                              title="Total parking spaces"
                              className="input"
                              style={{ width: 66, height: 30, fontSize: 12 }}
                              value={getSpacesForVideo(video)}
                              onChange={(e) =>
                                setSpacesByVideo((prev) => ({
                                  ...prev,
                                  [video.id]: Math.max(1, Number(e.target.value) || 1),
                                }))
                              }
                            />
                          )}

                          <button
                            type="button"
                            className="btn btn-primary btn-sm"
                            disabled={isProcessing}
                            onClick={() =>
                              video.category === 'traffic'
                                ? onRunTraffic(video.id)
                                : onRunParking(video.id, getSpacesForVideo(video))
                            }
                          >
                            {isProcessing ? (
                              <>
                                <Loader2 size={13} className="spin" />
                                Processing
                              </>
                            ) : (
                              <>
                                <Play size={13} />
                                {video.status === 'processed' ? 'Re-run' : 'Process'}
                              </>
                            )}
                          </button>

                          <button
                            type="button"
                            className="btn btn-sm"
                            onClick={() => onInspectVideo(video)}
                          >
                            <Eye size={13} />
                            View
                          </button>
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

      <ImageQueueCard
        images={images}
        apiBaseUrl={apiBaseUrl}
        localImageUrls={localImageUrls}
        processingImageId={processingImageId}
        onProcessImage={onProcessImage}
        onPreviewImage={onPreviewImage}
        onRefresh={onRefresh}
        isDemoMode={isDemoMode}
      />
    </div>
  );
}
