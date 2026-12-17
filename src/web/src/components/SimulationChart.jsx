import React from 'react';

export default function SimulationChart({
  steps = [],
  selectedMinute,
  onSelectMinute,
}) {
  if (!steps.length) return null;

  const width = 820;
  const height = 290;
  const pad = { top: 20, right: 62, bottom: 42, left: 56 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const maxQueue = Math.max(20, ...steps.map((s) => s.queue_pcu)) * 1.1;
  const maxMinute = Math.max(1, steps.length - 1);

  const xFor = (idx) => pad.left + (idx / maxMinute) * plotW;
  const yForCi = (ci) => pad.top + (1 - Math.min(1.05, Math.max(0, ci)) / 1.05) * plotH;
  const yForQueue = (q) => pad.top + (1 - Math.max(0, q) / maxQueue) * plotH;

  const ciPoints = steps.map((s, idx) => `${xFor(idx)},${yForCi(s.congestion_index)}`).join(' ');
  const qPoints = steps.map((s, idx) => `${xFor(idx)},${yForQueue(s.queue_pcu)}`).join(' ');

  const activeIndex =
    selectedMinute !== null && selectedMinute !== undefined
      ? Math.min(steps.length - 1, Math.max(0, selectedMinute))
      : null;

  const ciTicks = [0, 0.3, 0.55, 0.75, 1.0];
  const qTicks = [0, 0.25, 0.5, 0.75, 1.0].map((f) => Math.round(f * maxQueue));
  const tickStep = Math.max(1, Math.ceil(steps.length / 9));
  const xTicks = steps
    .map((_, idx) => idx)
    .filter((idx) => idx % tickStep === 0 || idx === steps.length - 1);

  return (
    <div style={{ width: '100%', overflowX: 'auto' }}>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        style={{ width: '100%', minWidth: 600, height: 'auto', display: 'block' }}
      >
        {/* Severe band (> 0.75 to 1.05) */}
        <rect
          x={pad.left}
          y={yForCi(1.05)}
          width={plotW}
          height={yForCi(0.75) - yForCi(1.05)}
          fill="rgba(220, 38, 38, 0.11)"
        />
        {/* Heavy band (0.55 to 0.75) */}
        <rect
          x={pad.left}
          y={yForCi(0.75)}
          width={plotW}
          height={yForCi(0.55) - yForCi(0.75)}
          fill="rgba(245, 158, 11, 0.13)"
        />
        {/* Moderate band (0.30 to 0.55) */}
        <rect
          x={pad.left}
          y={yForCi(0.55)}
          width={plotW}
          height={yForCi(0.3) - yForCi(0.55)}
          fill="rgba(59, 130, 246, 0.06)"
        />

        {/* Band Labels */}
        <text x={pad.left + 8} y={yForCi(0.95)} fontSize="10.5" fontWeight="600" fill="#b91c1c">
          Severe (&gt;0.75)
        </text>
        <text x={pad.left + 8} y={yForCi(0.68)} fontSize="10.5" fontWeight="600" fill="#b45309">
          Heavy (0.56–0.75)
        </text>

        {/* Horizontal gridlines */}
        {ciTicks.map((tick) => {
          const y = yForCi(tick);
          return (
            <g key={tick}>
              <line
                x1={pad.left}
                x2={pad.left + plotW}
                y1={y}
                y2={y}
                stroke="#e2e8f0"
                strokeDasharray="3 3"
              />
              <text
                x={pad.left - 8}
                y={y + 4}
                textAnchor="end"
                fontSize="11"
                fill="#dc2626"
                fontFamily="JetBrains Mono, monospace"
              >
                {tick.toFixed(2)}
              </text>
            </g>
          );
        })}

        {/* Right Y-Axis ticks (Queue PCU) */}
        {qTicks.map((qVal, i) => {
          const y = yForQueue(qVal);
          return (
            <text
              key={`${qVal}-${i}`}
              x={pad.left + plotW + 8}
              y={y + 4}
              textAnchor="start"
              fontSize="11"
              fill="#0284c7"
              fontFamily="JetBrains Mono, monospace"
            >
              {qVal}
            </text>
          );
        })}

        {/* Axes lines */}
        <line
          x1={pad.left}
          x2={pad.left + plotW}
          y1={pad.top + plotH}
          y2={pad.top + plotH}
          stroke="#cbd5e1"
        />
        <line
          x1={pad.left}
          x2={pad.left}
          y1={pad.top}
          y2={pad.top + plotH}
          stroke="#cbd5e1"
        />
        <line
          x1={pad.left + plotW}
          x2={pad.left + plotW}
          y1={pad.top}
          y2={pad.top + plotH}
          stroke="#cbd5e1"
        />

        {/* X ticks */}
        {xTicks.map((m) => (
          <g key={m}>
            <line
              x1={xFor(m)}
              x2={xFor(m)}
              y1={pad.top + plotH}
              y2={pad.top + plotH + 5}
              stroke="#94a3b8"
            />
            <text
              x={xFor(m)}
              y={pad.top + plotH + 18}
              textAnchor="middle"
              fontSize="11"
              fill="#64748b"
              fontFamily="JetBrains Mono, monospace"
            >
              {steps[m]?.clock_time || `08:${String(m).padStart(2, '0')}`}
            </text>
          </g>
        ))}

        {/* Axis Titles */}
        <text
          x={14}
          y={pad.top + plotH / 2}
          transform={`rotate(-90 14 ${pad.top + plotH / 2})`}
          textAnchor="middle"
          fontSize="11.5"
          fontWeight="600"
          fill="#dc2626"
        >
          Congestion Index (0–1)
        </text>
        <text
          x={width - 12}
          y={pad.top + plotH / 2}
          transform={`rotate(-90 ${width - 12} ${pad.top + plotH / 2})`}
          textAnchor="middle"
          fontSize="11.5"
          fontWeight="600"
          fill="#0284c7"
        >
          Queue Length (PCU)
        </text>

        {/* Queue PCU Dashed Line */}
        <polyline
          fill="none"
          stroke="#0284c7"
          strokeWidth="2.4"
          strokeDasharray="6 4"
          points={qPoints}
        />

        {/* Congestion Index Solid Line */}
        <polyline
          fill="none"
          stroke="#dc2626"
          strokeWidth="2.6"
          points={ciPoints}
        />

        {/* Selected Minute Crosshair */}
        {activeIndex !== null && steps[activeIndex] && (
          <g>
            <line
              x1={xFor(activeIndex)}
              x2={xFor(activeIndex)}
              y1={pad.top}
              y2={pad.top + plotH}
              stroke="#0f172a"
              strokeWidth="1.2"
              strokeDasharray="3 3"
            />
            <circle
              cx={xFor(activeIndex)}
              cy={yForCi(steps[activeIndex].congestion_index)}
              r="5"
              fill="#dc2626"
              stroke="#ffffff"
              strokeWidth="2"
            />
            <circle
              cx={xFor(activeIndex)}
              cy={yForQueue(steps[activeIndex].queue_pcu)}
              r="5"
              fill="#0284c7"
              stroke="#ffffff"
              strokeWidth="2"
            />
          </g>
        )}

        {/* Interactive Click Targets per Minute */}
        {steps.map((s, idx) => {
          const stepWidth = plotW / Math.max(1, steps.length);
          return (
            <rect
              key={s.minute_offset}
              x={xFor(idx) - stepWidth / 2}
              y={pad.top}
              width={stepWidth}
              height={plotH}
              fill="transparent"
              style={{ cursor: 'pointer' }}
              onMouseEnter={() => onSelectMinute && onSelectMinute(idx)}
              onClick={() => onSelectMinute && onSelectMinute(idx)}
            />
          );
        })}
      </svg>

      {/* Legend */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'center',
          gap: 22,
          marginTop: 6,
          fontSize: 12,
          color: '#475569',
        }}
      >
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: 7 }}>
          <span style={{ width: 18, height: 3, background: '#dc2626', display: 'inline-block' }} />
          Congestion Index (0–1)
        </span>
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: 7 }}>
          <span
            style={{
              width: 18,
              height: 0,
              borderTop: '2.5px dashed #0284c7',
              display: 'inline-block',
            }}
          />
          Queue Length (PCU)
        </span>
        <span style={{ color: '#64748b' }}>Hover or click any minute to inspect</span>
      </div>
    </div>
  );
}
