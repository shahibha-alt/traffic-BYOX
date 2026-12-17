
import React from 'react';

import {
  Activity,
  ArrowRight,
  Car,
  CheckCircle2,
  Cpu,
  Eye,
  Film,
  Image as ImageIcon,
  ParkingSquare,
  ShieldAlert,
  UploadCloud,
} from 'lucide-react';

import {
  ClassificationBreakdown,
  OccupancyGauge,
} from './Charts';

import { campusFlowApi } from '../api/campusflow';
import {
  buildComputedSeriesFromMedia,
  simulatePeakWindow,
} from '../utils/byoxEngine';
import {
  congestionBadgeClass,
  formatDateTime,
} from '../utils/formatters';

const PIPELINE_STEPS = [
  { label: 'Phone Video', detail: '1080p MP4' },
  { label: 'OpenCV', detail: 'Frame Sampling' },
  { label: 'YOLO', detail: 'Vehicle Detection' },
  { label: 'ByteTrack', detail: 'Persistent IDs' },
  { label: 'FastAPI + SQLite', detail: 'Analytics Store' },
];

export default function OverviewView({
  videos = [],
  images = [],
  apiBaseUrl,
  localImageUrls = {},
  onNavigate,
  onInspectVideo,
  onPreviewImage,
  onEnableDemo,
  isDemoMode,
}) {
  // Separate traffic and parking videos + images
  const trafficVideos = videos.filter(
    (video) => video.category === 'traffic'
  );

  const parkingVideos = videos.filter(
    (video) => video.category === 'parking'
  );

  const trafficImages = images.filter(
    (img) => img.category === 'traffic'
  );

  // Get completed analytics
  const processedTrafficVideos = trafficVideos
    .map((video) => video.traffic_analytics)
    .filter(Boolean);

  const processedTrafficImages = trafficImages
    .map((img) => img.traffic_analytics)
    .filter(Boolean);

  const processedTraffic = [...processedTrafficVideos, ...processedTrafficImages];

  const processedParking = parkingVideos
    .map((video) => video.parking_analytics)
    .filter(Boolean);

  // Calculate total detected/unique vehicles across processed videos and images
  const totalUniqueVehicles =
    processedTrafficVideos.reduce(
      (sum, analytics) =>
        sum + (analytics.total_unique_vehicles || 0),
      0
    ) +
    processedTrafficImages.reduce(
      (sum, analytics) => sum + (analytics.total_vehicles || 0),
      0
    );

  // Calculate vehicle classification
  const aggregateClassification = processedTraffic.reduce(
    (acc, analytics) => ({
      cars:
        acc.cars +
        (analytics.vehicle_classification?.cars || 0),

      motorcycles:
        acc.motorcycles +
        (analytics.vehicle_classification?.motorcycles || 0),

      buses:
        acc.buses +
        (analytics.vehicle_classification?.buses || 0),

      trucks:
        acc.trucks +
        (analytics.vehicle_classification?.trucks || 0),
    }),
    {
      cars: 0,
      motorcycles: 0,
      buses: 0,
      trucks: 0,
    }
  );

  // Calculate parking capacity
  const totalSpaces = processedParking.reduce(
    (sum, parking) => sum + (parking.total_spaces || 0),
    0
  );

  const occupiedSpaces = processedParking.reduce(
    (sum, parking) => sum + (parking.occupied_spaces || 0),
    0
  );

  const availableSpaces = Math.max(
    0,
    totalSpaces - occupiedSpaces
  );

  const avgOccupancy =
    totalSpaces > 0
      ? Number(
          ((occupiedSpaces / totalSpaces) * 100).toFixed(1)
        )
      : 0;

  // Calculate processed and pending media
  const totalMedia = videos.length + images.length;
  const processedCount =
    videos.filter((video) => video.status === 'processed').length +
    images.filter((img) => img.status === 'processed').length;

  const pendingCount = totalMedia - processedCount;

  // Separate actual computed metrics from simulated placeholder baseline
  const computedSeries = buildComputedSeriesFromMedia(videos, images);
  const byoxBaseline = simulatePeakWindow();

  return (
    <div className="overview-dashboard">

      {/* Dashboard heading */}

      <div className="overview-heading">
        <div>
          <div className="overview-eyebrow">
            <Activity size={14} />
            CAMPUSFLOW ANALYTICS
          </div>

          <h1>Campus Traffic Overview</h1>

          <p>
            Monitor vehicle movement, traffic activity and
            parking utilization across your campus.
          </p>
        </div>

        <div className="overview-heading-actions">
          <span className={`demo-indicator ${isDemoMode ? 'demo-active' : ''}`}>
            <span className="status-dot" />
            {isDemoMode ? 'Demo Preview' : 'Live Data'}
          </span>

          <button
            type="button"
            className="btn btn-primary"
            onClick={() => onNavigate('videos')}
          >
            <UploadCloud size={15} />
            Upload Video
          </button>
        </div>
      </div>

      {/* KPI cards */}

      <div className="kpi-grid">

        <div className="kpi-card kpi-purple">
          <div className="kpi-top">
            <span>Uploaded Media</span>

            <div className="kpi-icon">
              <Film size={19} />
            </div>
          </div>

          <div className="kpi-value">
            {totalMedia}
          </div>

          <div className="kpi-foot">
            {videos.length} videos · {images.length} images
          </div>

          <div className="kpi-decoration">
            <Film size={65} />
          </div>
        </div>

        <div className="kpi-card kpi-green">
          <div className="kpi-top">
            <span>Processed Pipelines</span>

            <div className="kpi-icon">
              <CheckCircle2 size={19} />
            </div>
          </div>

          <div className="kpi-value">
            {processedCount}
          </div>

          <div className="kpi-foot">
            {pendingCount} awaiting analysis
          </div>

          <div className="kpi-decoration">
            <CheckCircle2 size={65} />
          </div>
        </div>

        <div className="kpi-card kpi-cyan">
          <div className="kpi-top">
            <span>Tracked Vehicles</span>

            <div className="kpi-icon">
              <Car size={19} />
            </div>
          </div>

          <div className="kpi-value">
            {totalUniqueVehicles.toLocaleString()}
          </div>

          <div className="kpi-foot">
            Across {processedTrafficVideos.length} videos &amp; {processedTrafficImages.length} images
          </div>

          <div className="kpi-decoration">
            <Car size={65} />
          </div>
        </div>

        <div className="kpi-card kpi-pink">
          <div className="kpi-top">
            <span>Parking Occupancy</span>

            <div className="kpi-icon">
              <ParkingSquare size={19} />
            </div>
          </div>

          <div className="kpi-value">
            {avgOccupancy}%
          </div>

          <div className="kpi-foot">
            {occupiedSpaces} / {totalSpaces} spaces occupied
          </div>

          <div className="kpi-decoration">
            <ParkingSquare size={65} />
          </div>
        </div>

      </div>

      {/* Main analytics charts */}

      {totalMedia === 0 ? (

        <div className="card empty-state overview-empty">
          <div className="empty-icon">
            <UploadCloud size={34} />
          </div>

          <h3>No Campus Footage Uploaded Yet</h3>

          <p>
            Upload a traffic or parking MP4 video or JPG/PNG road sample to run
            AI detection and congestion analytics, or preview the dashboard using
            simulated campus data.
          </p>

          <div className="empty-actions">
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => onNavigate('videos')}
            >
              <UploadCloud size={15} />
              Upload Video
            </button>

            {!isDemoMode && (
              <button
                type="button"
                className="btn"
                onClick={onEnableDemo}
              >
                Load Sample Preview Data
              </button>
            )}
          </div>
        </div>

      ) : (

        <div className="grid-asymmetric">

          {/* Vehicle classification */}

          <div className="card analytics-card">
            <div className="card-header">
              <div>
                <div className="analytics-eyebrow">
                  TRAFFIC ANALYTICS
                </div>

                <h2 className="card-title">
                  Fleet Composition
                </h2>

                <p className="card-subtitle">
                  Vehicle classification across processed traffic videos and images
                </p>
              </div>

              <button
                type="button"
                className="btn btn-sm"
                onClick={() => onNavigate('traffic')}
              >
                Details
                <ArrowRight size={13} />
              </button>
            </div>

            {processedTraffic.length > 0 ? (
              <ClassificationBreakdown
                classification={aggregateClassification}
              />
            ) : (
              <div className="empty-state chart-empty">
                <Activity size={27} />

                <p>
                  No traffic videos processed yet.
                  Run traffic analysis to populate vehicle counts.
                </p>

                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => onNavigate('videos')}
                >
                  Process Traffic Video
                  <ArrowRight size={13} />
                </button>
              </div>
            )}
          </div>

          {/* Parking occupancy */}

          <div className="card analytics-card">
            <div className="card-header">
              <div>
                <div className="analytics-eyebrow">
                  PARKING ANALYTICS
                </div>

                <h2 className="card-title">
                  Parking Utilization
                </h2>

                <p className="card-subtitle">
                  Occupancy across {processedParking.length} analyzed lots
                </p>
              </div>

              <button
                type="button"
                className="btn btn-sm"
                onClick={() => onNavigate('parking')}
              >
                Lot Details
                <ArrowRight size={13} />
              </button>
            </div>

            {processedParking.length > 0 ? (
              <>
                <OccupancyGauge
                  percentage={avgOccupancy}
                  occupied={occupiedSpaces}
                  total={totalSpaces}
                />

                <div className="parking-legend">
                  <div>
                    <span className="legend-dot occupied-dot" />
                    Occupied: {occupiedSpaces}
                  </div>

                  <div>
                    <span className="legend-dot available-dot" />
                    Available: {availableSpaces}
                  </div>
                </div>
              </>
            ) : (
              <div className="empty-state chart-empty">
                <ParkingSquare size={27} />

                <p>
                  No parking videos processed yet.
                  Run parking analysis to view occupancy.
                </p>

                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => onNavigate('videos')}
                >
                  Process Parking Video
                  <ArrowRight size={13} />
                </button>
              </div>
            )}
          </div>

        </div>
      )}

      {/* Uploaded Sample Images Gallery */}

      {images.length > 0 && (
        <div className="card analytics-card">
          <div className="card-header">
            <div>
              <div className="analytics-eyebrow">
                IMAGE ANALYTICS
              </div>

              <h2 className="card-title">
                Uploaded Sample Images ({images.length})
              </h2>

              <p className="card-subtitle">
                Click any sample to inspect bounding boxes and per-image congestion analytics
              </p>
            </div>

            <button
              type="button"
              className="btn btn-sm"
              onClick={() => onNavigate('videos')}
            >
              Manage Images
              <ArrowRight size={13} />
            </button>
          </div>

          <div className="image-gallery-grid">
            {images.slice(0, 8).map((img) => {
              const ta = img.traffic_analytics;
              const rawSrc =
                localImageUrls[img.image_id] ||
                (!isDemoMode ? campusFlowApi.getImageFileUrl(img.image_id, apiBaseUrl) : '');
              const thumbSrc =
                ta && !isDemoMode
                  ? campusFlowApi.getAnnotatedImageUrl(img.image_id, apiBaseUrl)
                  : rawSrc;

              return (
                <button
                  key={img.image_id}
                  type="button"
                  className="image-gallery-item"
                  onClick={() => onPreviewImage && onPreviewImage(img)}
                >
                  <div className="image-gallery-thumb">
                    {thumbSrc ? (
                      <img src={thumbSrc} alt={img.filename} />
                    ) : (
                      <ImageIcon size={24} color="#94a3b8" />
                    )}
                    {ta && (
                      <span className="image-gallery-count">
                        {ta.total_vehicles} veh
                      </span>
                    )}
                  </div>
                  <div className="image-gallery-meta">
                    <div className="image-gallery-name" title={img.filename}>
                      {img.filename}
                    </div>
                    {ta ? (
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 6, marginTop: 6 }}>
                        <span className={congestionBadgeClass(ta.congestion_level)}>
                          {ta.congestion_level}
                        </span>
                        <span className="mono" style={{ fontSize: 11 }}>
                          CI {Number(ta.congestion_index ?? 0).toFixed(2)}
                        </span>
                      </div>
                    ) : (
                      <div className="muted-text" style={{ fontSize: 11, marginTop: 6 }}>
                        Pending detection
                      </div>
                    )}
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      )}

      {/* Recent videos */}

      {videos.length > 0 && (
        <div className="card analytics-card">

          <div className="card-header">
            <div>
              <div className="analytics-eyebrow">
                VIDEO ACTIVITY
              </div>

              <h2 className="card-title">
                Recent Campus Recordings
              </h2>

              <p className="card-subtitle">
                Latest uploads and extracted traffic/parking metrics
              </p>
            </div>

            <button
              type="button"
              className="btn btn-sm"
              onClick={() => onNavigate('videos')}
            >
              Manage Videos
              <ArrowRight size={13} />
            </button>
          </div>

          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Filename</th>
                  <th>Category</th>
                  <th>Status</th>
                  <th>Key Metric</th>
                  <th>Uploaded</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {videos.slice(0, 6).map((video) => (
                  <tr key={video.id}>
                    <td className="mono">
                      #{video.id}
                    </td>

                    <td className="filename-cell">
                      {video.filename}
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
                      {video.category === 'traffic' &&
                      video.traffic_analytics ? (
                        <span className="metric-cell">
                          <strong>
                            {video.traffic_analytics.total_unique_vehicles}
                          </strong>
                          vehicles

                          <span
                            className={congestionBadgeClass(
                              video.traffic_analytics.congestion_level
                            )}
                          >
                            {video.traffic_analytics.congestion_level}
                          </span>
                        </span>
                      ) : video.category === 'parking' &&
                        video.parking_analytics ? (
                        <span>
                          <strong>
                            {video.parking_analytics.occupied_spaces}
                          </strong>
                          {' / '}
                          {video.parking_analytics.total_spaces} bays
                          {' ('}
                          {video.parking_analytics.occupancy_percentage}%
                          {')'}
                        </span>
                      ) : (
                        <span className="muted-text">
                          Not processed
                        </span>
                      )}
                    </td>

                    <td className="date-cell">
                      {formatDateTime(video.uploaded_at)}
                    </td>

                    <td>
                      <button
                        type="button"
                        className="btn btn-sm"
                        onClick={() => onInspectVideo(video)}
                      >
                        <Eye size={13} />
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Computer vision pipeline */}

      <div className="card pipeline-card">
        <div className="pipeline-heading">
          <div className="pipeline-title">
            <div className="pipeline-icon">
              <Cpu size={18} />
            </div>

            <div>
              <h2>CampusFlow CV Pipeline</h2>
              <p>Video processing and analytics workflow</p>
            </div>
          </div>
        </div>

        <div className="pipeline-flow">
          {PIPELINE_STEPS.map((step, index) => (
            <React.Fragment key={step.label}>
              <div className="pipeline-stage">
                <div className="pipeline-stage-number">
                  STEP 0{index + 1}
                </div>

                <div className="pipeline-stage-label">
                  {step.label}
                </div>

                <div className="pipeline-stage-detail">
                  {step.detail}
                </div>
              </div>

              {index < PIPELINE_STEPS.length - 1 && (
                <div className="pipeline-arrow">
                  <ArrowRight size={17} />
                </div>
              )}
            </React.Fragment>
          ))}
        </div>
      </div>

      {/* BYOX peak model */}

      <div className="card byox-card">
        <div className="byox-content">
          <div className="byox-icon">
            <ShieldAlert size={20} />
          </div>

          <div>
            <div className="analytics-eyebrow">
              GATE DECISION INTELLIGENCE
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
              <h2 style={{ margin: 0 }}>Atria Gate BYOX Peak Model</h2>
              {computedSeries.hasComputedData ? (
                <span className="badge source-pill">Actual Computed Data</span>
              ) : (
                <span className="badge badge-pending">Simulated Placeholder</span>
              )}
            </div>

            <p>
              {computedSeries.hasComputedData
                ? `Computed across ${computedSeries.total_minutes} analyzed sample(s) / frames`
                : 'No processed media yet — showing synthetic 08:00–08:45 AM baseline'}
            </p>

            <div className="byox-metrics">
              <span>
                Peak CI:
                <strong className="mono">
                  {(computedSeries.hasComputedData
                    ? computedSeries.peak_congestion_index
                    : byoxBaseline.peak_congestion_index
                  ).toFixed(4)}
                </strong>
              </span>

              <span>
                Peak Queue:
                <strong className="mono">
                  {(computedSeries.hasComputedData
                    ? computedSeries.peak_queue_pcu
                    : byoxBaseline.peak_queue_pcu
                  ).toFixed(1)} PCU
                </strong>
              </span>
            </div>
          </div>
        </div>

        <button
          type="button"
          className="btn btn-primary"
          onClick={() => onNavigate('gate')}
        >
          Open Gate Sim & Decisions
          <ArrowRight size={14} />
        </button>
      </div>

    </div>
  );
}
