
import React from 'react';

import {
  Activity,
  ArrowRight,
  Car,
  CheckCircle2,
  Cpu,
  Eye,
  Film,
  ParkingSquare,
  ShieldAlert,
  UploadCloud,
} from 'lucide-react';

import {
  ClassificationBreakdown,
  OccupancyGauge,
} from './Charts';

import { simulatePeakWindow } from '../utils/byoxEngine';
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
  videos,
  onNavigate,
  onInspectVideo,
  onEnableDemo,
  isDemoMode,
}) {
  // Separate traffic and parking videos
  const trafficVideos = videos.filter(
    (video) => video.category === 'traffic'
  );

  const parkingVideos = videos.filter(
    (video) => video.category === 'parking'
  );

  // Get completed analytics
  const processedTraffic = trafficVideos
    .map((video) => video.traffic_analytics)
    .filter(Boolean);

  const processedParking = parkingVideos
    .map((video) => video.parking_analytics)
    .filter(Boolean);

  // Calculate total unique vehicles
  const totalUniqueVehicles = processedTraffic.reduce(
    (sum, analytics) =>
      sum + (analytics.total_unique_vehicles || 0),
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

  // Calculate processed and pending videos
  const processedCount = videos.filter(
    (video) => video.status === 'processed'
  ).length;

  const pendingCount = videos.length - processedCount;

  // Existing BYOX peak model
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
            <span>Uploaded Videos</span>

            <div className="kpi-icon">
              <Film size={19} />
            </div>
          </div>

          <div className="kpi-value">
            {videos.length}
          </div>

          <div className="kpi-foot">
            {trafficVideos.length} traffic · {parkingVideos.length} parking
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
            Across {processedTraffic.length} analyzed traffic videos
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

      {videos.length === 0 ? (

        <div className="card empty-state overview-empty">
          <div className="empty-icon">
            <UploadCloud size={34} />
          </div>

          <h3>No Campus Footage Uploaded Yet</h3>

          <p>
            Upload a traffic or parking MP4 video to run
            YOLO and ByteTrack analytics, or preview the
            dashboard using simulated campus data.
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
                  Vehicle classification across processed traffic videos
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

            <h2>Atria Gate BYOX Peak Model</h2>

            <p>
              Peak window: 08:00–08:45 AM
            </p>

            <div className="byox-metrics">
              <span>
                Peak CI:
                <strong className="mono">
                  {byoxBaseline.peak_congestion_index.toFixed(4)}
                </strong>
              </span>

              <span>
                Peak Queue:
                <strong className="mono">
                  {byoxBaseline.peak_queue_pcu.toFixed(1)} PCU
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
