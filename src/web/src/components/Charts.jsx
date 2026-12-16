import React from 'react';
import { VEHICLE_COLORS, VEHICLE_LABELS } from '../utils/formatters';

export function ClassificationBreakdown({ classification }) {
  const counts = {
    cars: classification?.cars || 0,
    motorcycles: classification?.motorcycles || 0,
    buses: classification?.buses || 0,
    trucks: classification?.trucks || 0,
  };
  const total = Object.values(counts).reduce((sum, n) => sum + n, 0);

  const entries = Object.entries(counts);

  // Build SVG donut segments
  const radius = 56;
  const circumference = 2 * Math.PI * radius;
  let cumulativePercent = 0;

  return (
    <div
      style={{
        display: 'grid',
        gridTemplateColumns: '160px 1fr',
        gap: '20px',
        alignItems: 'center',
      }}
    >
      <div style={{ position: 'relative', width: 152, height: 152, margin: '0 auto' }}>
        <svg width="152" height="152" viewBox="0 0 152 152">
          <circle
            cx="76"
            cy="76"
            r={radius}
            fill="none"
            stroke="#e2e8f0"
            strokeWidth="18"
          />
          {total > 0 &&
            entries.map(([key, value]) => {
              if (value <= 0) return null;
              const fraction = value / total;
              const dashLength = fraction * circumference;
              const dashOffset = -cumulativePercent * circumference;
              cumulativePercent += fraction;
              return (
                <circle
                  key={key}
                  cx="76"
                  cy="76"
                  r={radius}
                  fill="none"
                  stroke={VEHICLE_COLORS[key]}
                  strokeWidth="18"
                  strokeDasharray={`${dashLength} ${circumference}`}
                  strokeDashoffset={dashOffset}
                  transform="rotate(-90 76 76)"
                  strokeLinecap="butt"
                />
              );
            })}
        </svg>
        <div
          style={{
            position: 'absolute',
            inset: 0,
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            textAlign: 'center',
          }}
        >
          <span style={{ fontSize: 24, fontWeight: 700, lineHeight: 1.1 }}>{total}</span>
          <span style={{ fontSize: 11, color: '#64748b', fontWeight: 600 }}>Classified</span>
        </div>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 11 }}>
        {entries.map(([key, value]) => {
          const pct = total > 0 ? Math.round((value / total) * 100) : 0;
          return (
            <div key={key}>
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  fontSize: 13,
                  marginBottom: 4,
                }}
              >
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8, fontWeight: 600 }}>
                  <span
                    style={{
                      width: 10,
                      height: 10,
                      borderRadius: 3,
                      background: VEHICLE_COLORS[key],
                      display: 'inline-block',
                    }}
                  />
                  {VEHICLE_LABELS[key]}
                </span>
                <span className="mono" style={{ color: '#475569', fontSize: 12.5 }}>
                  {value} <span style={{ color: '#94a3b8' }}>({pct}%)</span>
                </span>
              </div>
              <div
                style={{
                  height: 7,
                  borderRadius: 999,
                  background: '#f1f5f9',
                  overflow: 'hidden',
                }}
              >
                <div
                  style={{
                    width: `${pct}%`,
                    height: '100%',
                    borderRadius: 999,
                    background: VEHICLE_COLORS[key],
                    transition: 'width 0.35s ease',
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function OccupancyGauge({ percentage = 0, occupied = 0, total = 0 }) {
  const clamped = Math.max(0, Math.min(100, Number(percentage) || 0));
  const radius = 60;
  const circumference = 2 * Math.PI * radius;
  const strokeDash = (clamped / 100) * circumference;

  const strokeColor =
    clamped >= 85 ? '#dc2626' : clamped >= 55 ? '#f59e0b' : '#10b981';

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 10 }}>
      <div style={{ position: 'relative', width: 160, height: 160 }}>
        <svg width="160" height="160" viewBox="0 0 160 160">
          <circle
            cx="80"
            cy="80"
            r={radius}
            fill="none"
            stroke="#e2e8f0"
            strokeWidth="16"
          />
          <circle
            cx="80"
            cy="80"
            r={radius}
            fill="none"
            stroke={strokeColor}
            strokeWidth="16"
            strokeDasharray={`${strokeDash} ${circumference}`}
            strokeLinecap="round"
            transform="rotate(-90 80 80)"
            style={{ transition: 'stroke-dasharray 0.4s ease' }}
          />
        </svg>
        <div
          style={{
            position: 'absolute',
            inset: 0,
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <span style={{ fontSize: 28, fontWeight: 700, lineHeight: 1.1 }}>
            {clamped.toFixed(1)}%
          </span>
          <span style={{ fontSize: 11.5, color: '#64748b', fontWeight: 600 }}>
            Occupancy
          </span>
        </div>
      </div>
      <div style={{ fontSize: 12.5, color: '#475569' }}>
        <strong>{occupied}</strong> of <strong>{total}</strong> spaces occupied
      </div>
    </div>
  );
}
