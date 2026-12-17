import React, { useMemo, useRef, useState } from 'react';
import {
  AlertOctagon,
  Clock,
  Download,
  FileJson,
  Gauge,
  RotateCcw,
  ShieldAlert,
  Sliders,
  Upload,
} from 'lucide-react';
import SimulationChart from './SimulationChart';
import {
  BYOX_CLASS_META,
  buildComputedSeriesFromMedia,
  evaluateFrameCongestion,
  recommendGateActions,
  simulatePeakWindow,
  synthesizeRecordFromCounts,
} from '../utils/byoxEngine';

function priorityBadgeStyle(priority) {
  switch (priority) {
    case 'CRITICAL':
      return { background: '#fef2f2', color: '#b91c1c', border: '1px solid #fecaca' };
    case 'HIGH':
      return { background: '#fff7ed', color: '#c2410c', border: '1px solid #fed7aa' };
    case 'MEDIUM':
      return { background: '#fffbeb', color: '#b45309', border: '1px solid #fde68a' };
    case 'LOW':
      return { background: '#eff6ff', color: '#1d4ed8', border: '1px solid #bfdbfe' };
    default:
      return { background: '#ecfdf5', color: '#047857', border: '1px solid #a7f3d0' };
  }
}

function levelBadgeStyle(level) {
  switch (level) {
    case 'Severe':
      return { background: '#fef2f2', color: '#b91c1c' };
    case 'Heavy':
      return { background: '#fff7ed', color: '#c2410c' };
    case 'Moderate':
      return { background: '#fffbeb', color: '#b45309' };
    case 'Free Flow':
      return { background: '#ecfdf5', color: '#047857' };
    default:
      return { background: '#f1f5f9', color: '#475569' };
  }
}

export default function GateDecisionView({ videos = [], images = [] }) {
  const fileInputRef = useRef(null);

  const computedSeries = useMemo(
    () => buildComputedSeriesFromMedia(videos, images),
    [videos, images],
  );
  const [dataSourceMode, setDataSourceMode] = useState('auto'); // 'auto' | 'computed' | 'simulated'
  const usingComputed =
    dataSourceMode === 'computed' ||
    (dataSourceMode === 'auto' && computedSeries.hasComputedData);

  // Interactive Type-One Frame Evaluator State
  const [counts, setCounts] = useState({
    cars: 6,
    motorbikes: 7,
    scooters: 8,
    people: 12,
  });
  const [queuePcu, setQueuePcu] = useState(23.1);
  const [dwellSec, setDwellSec] = useState(26);
  const [roadAreaPx, setRoadAreaPx] = useState(200000);

  // 8:00-8:45 Simulator Parameters
  const [simParams, setSimParams] = useState({
    bufferCapacityPcu: 15,
    baseClearancePcuPerMin: 14,
    peakDwellSec: 26,
    offPeakDwellSec: 14,
    adaptiveSecondLane: true,
  });
  const [batchImages, setBatchImages] = useState(null);
  const [batchLabel, setBatchLabel] = useState('');
  const [selectedMinute, setSelectedMinute] = useState(15);

  const frameRecord = useMemo(
    () => synthesizeRecordFromCounts(counts, roadAreaPx),
    [counts, roadAreaPx],
  );

  const liveMetrics = useMemo(
    () =>
      evaluateFrameCongestion(frameRecord, {
        queuePcu,
        bufferCapacityPcu: simParams.bufferCapacityPcu,
      }),
    [frameRecord, queuePcu, simParams.bufferCapacityPcu],
  );

  const liveDecision = useMemo(
    () =>
      recommendGateActions(
        liveMetrics,
        queuePcu,
        dwellSec,
        simParams.bufferCapacityPcu,
      ),
    [liveMetrics, queuePcu, dwellSec, simParams.bufferCapacityPcu],
  );

  const simulatedPeak = useMemo(
    () =>
      simulatePeakWindow({
        ...simParams,
        roadAreaPx,
        batchImages,
      }),
    [simParams, roadAreaPx, batchImages],
  );

  const simulation =
    usingComputed && computedSeries.hasComputedData ? computedSeries : simulatedPeak;

  const activeStep =
    simulation.steps[selectedMinute] || simulation.steps[0] || null;

  const handleLoadBatchJson = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    try {
      const text = await file.text();
      const parsed = JSON.parse(text);
      if (Array.isArray(parsed.images) && parsed.images.length > 0) {
        setBatchImages(parsed.images);
        setBatchLabel(`${file.name} (${parsed.images.length} frames)`);
      } else if (Array.isArray(parsed.steps) && parsed.steps.length > 0) {
        // Support simulation_summary.json upload by synthesizing counts
        const derived = parsed.steps.map((s) =>
          synthesizeRecordFromCounts(
            s.counts_by_class || { cars: Math.max(1, Math.round((s.arrival_pcu || 4) / 2)) },
            roadAreaPx,
          ),
        );
        setBatchImages(derived);
        setBatchLabel(`${file.name} (${derived.length} steps)`);
      }
    } catch {
      // Ignore invalid JSON silently or reset
    } finally {
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const downloadFile = (filename, content, mime) => {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleExportCsv = () => {
    const cols = [
      'minute_offset',
      'clock_time',
      'arrival_pcu',
      'effective_clearance_pcu',
      'queue_pcu',
      'congestion_index',
      'level',
      'action_code',
      'priority',
      'recommendation',
    ];
    const lines = [cols.join(',')];
    for (const step of simulation.steps) {
      lines.push(
        cols
          .map((c) => {
            const val = String(step[c] ?? '');
            return val.includes(',') ? `"${val.replace(/"/g, '""')}"` : val;
          })
          .join(','),
      );
    }
    downloadFile('simulation_report.csv', lines.join('\n'), 'text/csv;charset=utf-8');
  };

  const handleExportJson = () => {
    const payload = {
      total_minutes: simulation.total_minutes,
      peak_congestion_index: simulation.peak_congestion_index,
      peak_queue_pcu: simulation.peak_queue_pcu,
      steps: simulation.steps,
    };
    downloadFile(
      'simulation_summary.json',
      JSON.stringify(payload, null, 2),
      'application/json',
    );
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      {/* Section 1: Type-One Gate Decision Engine & Live Evaluator */}
      <div className="grid-asymmetric">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Type-One Gate Decision Evaluator (BYOX)</h2>
              <p className="card-subtitle">
                PCU-weighted demand, road area occupancy, and deterministic Atria Main Gate actions
              </p>
            </div>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => {
                setCounts({ cars: 6, motorbikes: 7, scooters: 8, people: 12 });
                setQueuePcu(23.1);
                setDwellSec(26);
                setRoadAreaPx(200000);
              }}
            >
              <RotateCcw size={13} />
              Peak Preset
            </button>
          </div>

          {/* 4 Demand Class Sliders matching congestion_model.py */}
          <div className="grid-2" style={{ gap: 14 }}>
            {(['cars', 'motorbikes', 'scooters', 'people']).map((cls) => {
              const meta = BYOX_CLASS_META[cls];
              return (
                <div
                  key={cls}
                  style={{
                    background: '#f8fafc',
                    border: '1px solid #e2e8f0',
                    borderRadius: 10,
                    padding: '10px 12px',
                  }}
                >
                  <div
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      marginBottom: 6,
                    }}
                  >
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 7, fontSize: 13, fontWeight: 600 }}>
                      <span
                        style={{
                          width: 10,
                          height: 10,
                          borderRadius: 3,
                          background: meta.color,
                        }}
                      />
                      {meta.label}
                      <span style={{ fontSize: 11, color: '#64748b', fontWeight: 500 }}>
                        ({meta.pcu} PCU)
                      </span>
                    </span>
                    <span className="mono" style={{ fontWeight: 700, fontSize: 13 }}>
                      {counts[cls]}
                    </span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={30}
                    value={counts[cls]}
                    onChange={(e) =>
                      setCounts((prev) => ({ ...prev, [cls]: Number(e.target.value) }))
                    }
                    style={{ width: '100%' }}
                  />
                </div>
              );
            })}
          </div>

          {/* Queue, Dwell, Road Area */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(3, minmax(0, 1fr))',
              gap: 12,
              marginTop: 14,
            }}
          >
            <div>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#475569', marginBottom: 4 }}>
                Queue Length (PCU)
              </label>
              <input
                type="number"
                min={0}
                max={150}
                step={0.5}
                className="input mono"
                style={{ width: '100%' }}
                value={queuePcu}
                onChange={(e) => setQueuePcu(Math.max(0, Number(e.target.value) || 0))}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#475569', marginBottom: 4 }}>
                Drop-off Dwell (sec)
              </label>
              <input
                type="number"
                min={0}
                max={120}
                className="input mono"
                style={{ width: '100%' }}
                value={dwellSec}
                onChange={(e) => setDwellSec(Math.max(0, Number(e.target.value) || 0))}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#475569', marginBottom: 4 }}>
                Road ROI Area (px)
              </label>
              <input
                type="number"
                min={0}
                step={10000}
                className="input mono"
                style={{ width: '100%' }}
                value={roadAreaPx}
                onChange={(e) => setRoadAreaPx(Math.max(0, Number(e.target.value) || 0))}
              />
            </div>
          </div>

          {/* Static Detector Color Contract */}
          <div
            style={{
              marginTop: 14,
              paddingTop: 12,
              borderTop: '1px solid #e2e8f0',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              flexWrap: 'wrap',
              gap: 8,
            }}
          >
            <span style={{ fontSize: 12, fontWeight: 600, color: '#64748b' }}>
              BYOX 6-Class Color Contract:
            </span>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              {Object.entries(BYOX_CLASS_META).map(([key, meta]) => (
                <span
                  key={key}
                  className="badge"
                  style={{
                    background: meta.badgeBg,
                    color: meta.badgeText,
                    fontSize: 11,
                  }}
                >
                  <span
                    style={{
                      width: 7,
                      height: 7,
                      borderRadius: '50%',
                      background: meta.color,
                    }}
                  />
                  {meta.label}
                </span>
              ))}
            </div>
          </div>
        </div>

        {/* Live Recommendation Output Card */}
        <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div className="card-header" style={{ marginBottom: 0 }}>
            <div>
              <h2 className="card-title">Gate Action Recommendation</h2>
              <p className="card-subtitle">Instant deterministic operational directive</p>
            </div>
            <span className="badge" style={priorityBadgeStyle(liveDecision.priority)}>
              {liveDecision.priority}
            </span>
          </div>

          <div
            style={{
              background: '#0b1220',
              color: '#f8fafc',
              borderRadius: 12,
              padding: 16,
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
              <ShieldAlert size={17} color="#38bdf8" />
              <code className="mono" style={{ fontSize: 13, color: '#38bdf8', fontWeight: 600 }}>
                {liveDecision.action_code}
              </code>
            </div>
            <div style={{ fontSize: 14, fontWeight: 500, lineHeight: 1.45 }}>
              {liveDecision.summary}
            </div>
          </div>

          {/* Computed Mathematical Indicators */}
          <div className="grid-2" style={{ gap: 10 }}>
            <div
              style={{
                background: '#f8fafc',
                border: '1px solid #e2e8f0',
                borderRadius: 10,
                padding: 12,
              }}
            >
              <div style={{ fontSize: 11.5, color: '#64748b', fontWeight: 600 }}>
                Congestion Index
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 4 }}>
                <span className="mono" style={{ fontSize: 22, fontWeight: 700 }}>
                  {liveMetrics.congestion_index === null
                    ? 'N/A'
                    : liveMetrics.congestion_index.toFixed(4)}
                </span>
                <span className="badge" style={levelBadgeStyle(liveMetrics.level)}>
                  {liveMetrics.level}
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
                Weighted Demand
              </div>
              <div className="mono" style={{ fontSize: 22, fontWeight: 700, marginTop: 4 }}>
                {liveMetrics.weighted_demand_pcu}{' '}
                <span style={{ fontSize: 12, color: '#64748b', fontWeight: 500 }}>PCU</span>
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
                Area / Queue Ratio
              </div>
              <div className="mono" style={{ fontSize: 15, fontWeight: 700, marginTop: 4 }}>
                {(liveMetrics.area_occupancy_ratio * 100).toFixed(1)}% area •{' '}
                {(liveMetrics.queue_pressure_ratio * 100).toFixed(1)}% queue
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
                Dominant Class
              </div>
              <div style={{ fontSize: 16, fontWeight: 700, marginTop: 4, textTransform: 'capitalize' }}>
                {liveMetrics.dominant_class}
              </div>
            </div>
          </div>

          <div style={{ fontSize: 12, color: '#475569' }}>
            <strong>Rationale:</strong> {liveDecision.reasons.join(' • ')}
          </div>
        </div>
      </div>

      {/* Section 2: 08:00-08:45 AM Peak Simulation */}
      <div className="card">
        <div
          className="card-header"
          style={{ alignItems: 'center', flexWrap: 'wrap' }}
        >
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
              <h2 className="card-title">
                {usingComputed && computedSeries.hasComputedData
                  ? 'Computed Congestion & Queue Curve (Uploaded Media)'
                  : 'Atria Main Gate Peak Simulation (08:00 – 08:45 AM)'}
              </h2>
              {usingComputed && computedSeries.hasComputedData ? (
                <span className="badge source-pill">Actual Computed Data</span>
              ) : (
                <span className="badge badge-pending">Simulated Placeholder</span>
              )}
            </div>
            <p className="card-subtitle">
              {usingComputed && computedSeries.hasComputedData
                ? `Computed from ${computedSeries.total_minutes} real processed sample(s)`
                : 'Synthetic 45-minute baseline profile'} • Peak CI{' '}
              <strong className="mono">{simulation.peak_congestion_index.toFixed(4)}</strong> •
              Peak Queue <strong className="mono">{simulation.peak_queue_pcu.toFixed(1)} PCU</strong>
              {batchLabel ? ` • Driven by ${batchLabel}` : ''}
            </p>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <div className="pill-tabs">
              <button
                type="button"
                className={`pill-tab ${usingComputed && computedSeries.hasComputedData ? 'active' : ''}`}
                disabled={!computedSeries.hasComputedData}
                onClick={() => setDataSourceMode('computed')}
              >
                Actual Data ({computedSeries.total_minutes})
              </button>
              <button
                type="button"
                className={`pill-tab ${!usingComputed || !computedSeries.hasComputedData ? 'active' : ''}`}
                onClick={() => setDataSourceMode('simulated')}
              >
                Simulated Baseline
              </button>
            </div>
            <input
              ref={fileInputRef}
              type="file"
              accept="application/json,.json"
              style={{ display: 'none' }}
              onChange={handleLoadBatchJson}
            />
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => fileInputRef.current?.click()}
            >
              <Upload size={13} />
              Load Batch JSON
            </button>
            {batchImages && (
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => {
                  setBatchImages(null);
                  setBatchLabel('');
                }}
              >
                Reset Default Profile
              </button>
            )}
            <button type="button" className="btn btn-sm" onClick={handleExportCsv}>
              <Download size={13} />
              CSV
            </button>
            <button type="button" className="btn btn-sm" onClick={handleExportJson}>
              <FileJson size={13} />
              JSON
            </button>
          </div>
        </div>

        {/* Simulation Parameter Controls */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))',
            gap: 12,
            background: '#f8fafc',
            border: '1px solid #e2e8f0',
            borderRadius: 10,
            padding: 12,
            marginBottom: 16,
          }}
        >
          <div>
            <label style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, fontWeight: 600, color: '#475569' }}>
              <span><Sliders size={11} /> Buffer Capacity</span>
              <span className="mono">{simParams.bufferCapacityPcu} PCU</span>
            </label>
            <input
              type="range"
              min={5}
              max={40}
              value={simParams.bufferCapacityPcu}
              onChange={(e) =>
                setSimParams((p) => ({ ...p, bufferCapacityPcu: Number(e.target.value) }))
              }
              style={{ width: '100%' }}
            />
          </div>

          <div>
            <label style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, fontWeight: 600, color: '#475569' }}>
              <span><Gauge size={11} /> Base Clearance</span>
              <span className="mono">{simParams.baseClearancePcuPerMin}/min</span>
            </label>
            <input
              type="range"
              min={6}
              max={30}
              value={simParams.baseClearancePcuPerMin}
              onChange={(e) =>
                setSimParams((p) => ({
                  ...p,
                  baseClearancePcuPerMin: Number(e.target.value),
                }))
              }
              style={{ width: '100%' }}
            />
          </div>

          <div>
            <label style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, fontWeight: 600, color: '#475569' }}>
              <span><Clock size={11} /> Peak Dwell (08:15–30)</span>
              <span className="mono">{simParams.peakDwellSec}s</span>
            </label>
            <input
              type="range"
              min={5}
              max={45}
              value={simParams.peakDwellSec}
              onChange={(e) =>
                setSimParams((p) => ({ ...p, peakDwellSec: Number(e.target.value) }))
              }
              style={{ width: '100%' }}
            />
          </div>

          <div style={{ display: 'flex', alignItems: 'center' }}>
            <label style={{ display: 'inline-flex', alignItems: 'center', gap: 8, fontSize: 12.5, fontWeight: 600, cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={simParams.adaptiveSecondLane}
                onChange={(e) =>
                  setSimParams((p) => ({ ...p, adaptiveSecondLane: e.target.checked }))
                }
              />
              Auto-open 2nd lane on HIGH/CRITICAL
            </label>
          </div>
        </div>

        <SimulationChart
          steps={simulation.steps}
          selectedMinute={selectedMinute}
          onSelectMinute={setSelectedMinute}
        />

        {/* Selected Minute Snapshot */}
        {activeStep && (
          <div
            style={{
              marginTop: 16,
              background: '#f8fafc',
              border: '1px solid #e2e8f0',
              borderRadius: 10,
              padding: 14,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: 14,
              flexWrap: 'wrap',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
              <span
                className="mono"
                style={{
                  background: '#0f172a',
                  color: '#f8fafc',
                  padding: '4px 10px',
                  borderRadius: 7,
                  fontWeight: 700,
                  fontSize: 13,
                }}
              >
                {activeStep.clock_time}
              </span>
              <span className="badge" style={levelBadgeStyle(activeStep.level)}>
                {activeStep.level} ({activeStep.congestion_index.toFixed(3)})
              </span>
              <span className="mono" style={{ fontSize: 12.5 }}>
                Arrival: <strong>{activeStep.arrival_pcu}</strong> • Clearance:{' '}
                <strong>{activeStep.effective_clearance_pcu}</strong> • Queue:{' '}
                <strong>{activeStep.queue_pcu} PCU</strong> ({activeStep.active_lanes} lane
                {activeStep.active_lanes > 1 ? 's' : ''})
              </span>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <span className="badge" style={priorityBadgeStyle(activeStep.priority)}>
                {activeStep.priority}
              </span>
              <span style={{ fontSize: 12.5, fontWeight: 600 }}>
                {activeStep.recommendation}
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Step Log Table */}
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Minute-by-Minute Simulation Log</h2>
            <p className="card-subtitle">
              Click any row to inspect that minute on the Congestion Index &amp; Queue chart
            </p>
          </div>
          <span className="badge badge-engine">{simulation.total_minutes} steps</span>
        </div>

        <div className="table-wrap" style={{ maxHeight: 340, overflowY: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Time</th>
                <th>Arrival (PCU)</th>
                <th>Clearance</th>
                <th>Queue (PCU)</th>
                <th>CI</th>
                <th>Level</th>
                <th>Action Code</th>
                <th>Priority</th>
              </tr>
            </thead>
            <tbody>
              {simulation.steps.map((step, idx) => (
                <tr
                  key={step.minute_offset}
                  onClick={() => setSelectedMinute(idx)}
                  style={{
                    cursor: 'pointer',
                    background: selectedMinute === idx ? '#eff6ff' : undefined,
                  }}
                >
                  <td className="mono" style={{ fontWeight: 600 }}>
                    {step.clock_time}
                  </td>
                  <td className="mono">{step.arrival_pcu}</td>
                  <td className="mono">{step.effective_clearance_pcu}</td>
                  <td className="mono" style={{ fontWeight: 600 }}>
                    {step.queue_pcu}
                  </td>
                  <td className="mono">{step.congestion_index.toFixed(4)}</td>
                  <td>
                    <span className="badge" style={levelBadgeStyle(step.level)}>
                      {step.level}
                    </span>
                  </td>
                  <td className="mono" style={{ fontSize: 11.5 }}>
                    {step.action_code}
                  </td>
                  <td>
                    <span className="badge" style={priorityBadgeStyle(step.priority)}>
                      {step.priority}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
