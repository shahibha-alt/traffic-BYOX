import React, { useEffect, useState } from 'react';
import {
  CarFront,
  CheckCircle2,
  Cpu,
  Film,
  Loader2,
  ParkingSquare,
  Play,
  RefreshCw,
} from 'lucide-react';
import { OccupancyGauge } from './Charts';
import { engineLabel, formatDateTime } from '../utils/formatters';

export default function ParkingView({
  videos,
  selectedVideoId,
  onSelectVideo,
  onRunParking,
  processingId,
  localPreviewUrls,
}) {
  const parkingVideos = videos.filter((v) => v.category === 'parking');
  const activeVideo =
    parkingVideos.find((v) => v.id === selectedVideoId) || parkingVideos[0] || null;
  const analytics = activeVideo?.parking_analytics || null;
  const isProcessing = activeVideo && processingId === activeVideo.id;

  const [totalSpaces, setTotalSpaces] = useState(analytics?.total_spaces || 10);

  useEffect(() => {
    if (analytics?.total_spaces) {
      setTotalSpaces(analytics.total_spaces);
    } else {
      setTotalSpaces(10);
    }
  }, [activeVideo?.id, analytics?.total_spaces]);

  const totalBays = analytics?.total_spaces || 0;
  const occupiedBays = analytics?.occupied_spaces || 0;
  const cols = Math.max(1, Math.min(totalBays || 5, 5));

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      {/* Selector & Parameters */}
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
            Parking Video:
          </span>
          <select
            className="select"
            value={activeVideo?.id || ''}
            onChange={(e) => onSelectVideo(Number(e.target.value))}
            disabled={parkingVideos.length === 0}
            style={{ minWidth: 260 }}
          >
            {parkingVideos.length === 0 ? (
              <option value="">No parking videos uploaded yet</option>
            ) : (
              parkingVideos.map((v) => (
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
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
            <label style={{ fontSize: 12.5, fontWeight: 600, color: '#475569' }}>
              Total Spaces:
            </label>
            <input
              type="number"
              min={1}
              max={200}
              className="input"
              style={{ width: 84 }}
              value={totalSpaces}
              onChange={(e) => setTotalSpaces(Math.max(1, Number(e.target.value) || 1))}
            />
            <button
              type="button"
              className="btn btn-primary"
              disabled={isProcessing}
              onClick={() => onRunParking(activeVideo.id, totalSpaces)}
            >
              {isProcessing ? (
                <>
                  <Loader2 size={15} className="spin" />
                  Analyzing Parking...
                </>
              ) : analytics ? (
                <>
                  <RefreshCw size={15} />
                  Re-run Parking Analysis
                </>
              ) : (
                <>
                  <Play size={15} />
                  Run Parking Analysis
                </>
              )}
            </button>
          </div>
        )}
      </div>

      {!activeVideo ? (
        <div className="card empty-state">
          <ParkingSquare size={36} color="#94a3b8" />
          <h3>No Parking Videos Available</h3>
          <p>
            Upload a parking lot video (with category set to Parking or &quot;parking&quot; in
            the filename) or toggle Demo Preview mode to explore lot occupancy monitoring.
          </p>
        </div>
      ) : !analytics ? (
        <div className="card empty-state">
          <ParkingSquare size={36} color="#6d28d9" />
          <h3>Ready to Analyze: {activeVideo.filename}</h3>
          <p>
            Specify the number of monitored spaces in the parking grid and run the occupancy
            pipeline via <code className="mono">POST /parking/process/{activeVideo.id}</code>.
          </p>
          <button
            type="button"
            className="btn btn-primary"
            disabled={isProcessing}
            onClick={() => onRunParking(activeVideo.id, totalSpaces)}
          >
            {isProcessing ? (
              <>
                <Loader2 size={15} className="spin" />
                Processing...
              </>
            ) : (
              <>
                <Play size={15} />
                Analyze {totalSpaces} Parking Spaces
              </>
            )}
          </button>
        </div>
      ) : (
        <>
          <div className="kpi-grid">
            <div className="kpi-card">
              <div className="kpi-top">
                <span>Total Spaces</span>
                <div className="kpi-icon" style={{ background: '#f5f3ff', color: '#6d28d9' }}>
                  <ParkingSquare size={18} />
                </div>
              </div>
              <div className="kpi-value">{analytics.total_spaces}</div>
              <div className="kpi-foot">Configured zone grid capacity</div>
            </div>

            <div className="kpi-card">
              <div className="kpi-top">
                <span>Occupied Spaces</span>
                <div className="kpi-icon" style={{ background: '#fef2f2', color: '#dc2626' }}>
                  <CarFront size={18} />
                </div>
              </div>
              <div className="kpi-value" style={{ color: '#dc2626' }}>
                {analytics.occupied_spaces}
              </div>
              <div className="kpi-foot">Detected vehicle presence ≥ 33% frames</div>
            </div>

            <div className="kpi-card">
              <div className="kpi-top">
                <span>Available Spaces</span>
                <div className="kpi-icon" style={{ background: '#ecfdf5', color: '#059669' }}>
                  <CheckCircle2 size={18} />
                </div>
              </div>
              <div className="kpi-value" style={{ color: '#059669' }}>
                {analytics.available_spaces}
              </div>
              <div className="kpi-foot">Open bays ready for campus vehicles</div>
            </div>

            <div className="kpi-card">
              <div className="kpi-top">
                <span>Occupancy Rate</span>
                <div className="kpi-icon" style={{ background: '#eff6ff', color: '#2563eb' }}>
                  <Cpu size={18} />
                </div>
              </div>
              <div className="kpi-value">{analytics.occupancy_percentage}%</div>
              <div className="kpi-foot">
                Engine: <code className="mono">{engineLabel(analytics.engine)}</code>
              </div>
            </div>
          </div>

          <div className="grid-asymmetric">
            {/* Parking Grid Visualization */}
            <div className="card">
              <div className="card-header">
                <div>
                  <h2 className="card-title">Parking Zone Occupancy Map</h2>
                  <p className="card-subtitle">
                    Visual representation of {analytics.total_spaces} grid zones (
                    {analytics.occupied_spaces} occupied, {analytics.available_spaces} free)
                  </p>
                </div>
                <span className="badge badge-engine">{analytics.frames_processed} frames</span>
              </div>

              <div
                className="parking-lot-grid"
                style={{ gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` }}
              >
                {Array.from({ length: totalBays }, (_, idx) => {
                  const isOccupied = idx < occupiedBays;
                  return (
                    <div
                      key={idx}
                      className={`parking-bay ${isOccupied ? 'occupied' : 'available'}`}
                    >
                      <CarFront size={20} opacity={isOccupied ? 1 : 0.35} />
                      <span className="mono" style={{ fontSize: 12, fontWeight: 700 }}>
                        P-{String(idx + 1).padStart(2, '0')}
                      </span>
                      <span style={{ fontSize: 11, fontWeight: 600 }}>
                        {isOccupied ? 'Occupied' : 'Available'}
                      </span>
                    </div>
                  );
                })}
              </div>

              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  fontSize: 12,
                  color: '#64748b',
                  borderTop: '1px solid #e2e8f0',
                  paddingTop: 12,
                  marginTop: 16,
                }}
              >
                <span>
                  <Film size={13} style={{ verticalAlign: 'text-bottom', marginRight: 5 }} />
                  {activeVideo.file_path}
                </span>
                <span>Processed {formatDateTime(analytics.processed_at)}</span>
              </div>
            </div>

            {/* Gauge & Formula */}
            <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
              <div className="card-header" style={{ marginBottom: 0 }}>
                <div>
                  <h2 className="card-title">Lot Utilization</h2>
                  <p className="card-subtitle">Real-time space occupancy ratio</p>
                </div>
              </div>

              <div style={{ padding: '10px 0' }}>
                <OccupancyGauge
                  percentage={analytics.occupancy_percentage}
                  occupied={analytics.occupied_spaces}
                  total={analytics.total_spaces}
                />
              </div>

              <div
                style={{
                  background: '#f8fafc',
                  border: '1px solid #e2e8f0',
                  borderRadius: 10,
                  padding: 14,
                  fontSize: 12.5,
                }}
              >
                <div style={{ fontWeight: 700, marginBottom: 6 }}>Occupancy Formula</div>
                <code className="mono" style={{ fontSize: 12, color: '#334155' }}>
                  ({analytics.occupied_spaces} / {analytics.total_spaces}) × 100 ={' '}
                  {analytics.occupancy_percentage}%
                </code>
              </div>
            </div>
          </div>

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
