import React, { useMemo, useState } from 'react';
import { Eye, EyeOff, Maximize2 } from 'lucide-react';
import { BYOX_CLASS_META } from '../utils/byoxEngine';

const BOX_COLORS = {
  cars: '#3b82f6',
  motorcycles: '#f97316',
  motorbikes: '#f97316',
  scooters: '#22c55e',
  buses: '#eab308',
  trucks: '#d946ef',
  people: '#eab308',
};

function normalizeBbox(det) {
  const raw = det?.bbox;
  if (!Array.isArray(raw) || raw.length !== 4) return null;
  const [a, b, c, d] = raw.map(Number);
  // Support [x1, y1, x2, y2] (API/YOLO) and [x, y, w, h] if annotated with width/height
  if (det?.label && !det?.category && c > 0 && d > 0) {
    return { x: a, y: b, w: c, h: d };
  }
  return {
    x: a,
    y: b,
    w: Math.max(0, c - a),
    h: Math.max(0, d - b),
  };
}

export default function AnnotatedImageCanvas({
  src,
  alt = 'Uploaded traffic snapshot',
  detections = [],
  imageWidth,
  imageHeight,
  maxHeight = 420,
  onExpand,
}) {
  const [naturalSize, setNaturalSize] = useState({ width: 0, height: 0 });
  const [showBoxes, setShowBoxes] = useState(true);
  const [hoveredIdx, setHoveredIdx] = useState(null);
  const [activeClass, setActiveClass] = useState('all');

  const viewW = imageWidth || naturalSize.width || 840;
  const viewH = imageHeight || naturalSize.height || 540;

  const classesPresent = useMemo(() => {
    const set = new Set();
    detections.forEach((d) => {
      const cat = d.category || d.label;
      if (cat) set.add(cat);
    });
    return Array.from(set);
  }, [detections]);

  const visibleDetections = useMemo(() => {
    return detections
      .map((det, idx) => ({ det, idx, box: normalizeBbox(det) }))
      .filter((item) => item.box && item.box.w > 0 && item.box.h > 0)
      .filter((item) => {
        if (activeClass === 'all') return true;
        return (item.det.category || item.det.label) === activeClass;
      });
  }, [detections, activeClass]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 10,
          flexWrap: 'wrap',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
          <button
            type="button"
            className={`pill-tab ${activeClass === 'all' ? 'active' : ''}`}
            style={{ fontSize: 11, padding: '4px 10px', border: '1px solid var(--border)' }}
            onClick={() => setActiveClass('all')}
          >
            All ({detections.length})
          </button>
          {classesPresent.map((cls) => {
            const meta = BYOX_CLASS_META[cls] || { label: cls, color: BOX_COLORS[cls] || '#22c55e' };
            const count = detections.filter((d) => (d.category || d.label) === cls).length;
            return (
              <button
                key={cls}
                type="button"
                className={`pill-tab ${activeClass === cls ? 'active' : ''}`}
                style={{
                  fontSize: 11,
                  padding: '4px 10px',
                  border: '1px solid var(--border)',
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 6,
                }}
                onClick={() => setActiveClass(cls)}
              >
                <span
                  style={{
                    width: 8,
                    height: 8,
                    borderRadius: '50%',
                    background: BOX_COLORS[cls] || meta.color,
                  }}
                />
                {meta.label} ({count})
              </button>
            );
          })}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => setShowBoxes((v) => !v)}
          >
            {showBoxes ? <EyeOff size={13} /> : <Eye size={13} />}
            {showBoxes ? 'Hide Boxes' : 'Show Boxes'}
          </button>
          {onExpand && (
            <button type="button" className="btn btn-sm" onClick={onExpand}>
              <Maximize2 size={13} />
              Lightbox
            </button>
          )}
        </div>
      </div>

      <div
        className="annotated-stage"
        style={{ maxHeight }}
        onClick={onExpand}
        role={onExpand ? 'button' : undefined}
        tabIndex={onExpand ? 0 : undefined}
      >
        <div
          style={{
            position: 'relative',
            display: 'inline-block',
            maxWidth: '100%',
            lineHeight: 0,
          }}
        >
          <img
            src={src}
            alt={alt}
            onLoad={(e) =>
              setNaturalSize({
                width: e.currentTarget.naturalWidth,
                height: e.currentTarget.naturalHeight,
              })
            }
            style={{
              display: 'block',
              maxWidth: '100%',
              maxHeight,
              width: 'auto',
              height: 'auto',
              borderRadius: 10,
            }}
          />

          {showBoxes && visibleDetections.length > 0 && (
            <svg
              viewBox={`0 0 ${viewW} ${viewH}`}
              preserveAspectRatio="none"
              style={{
                position: 'absolute',
                inset: 0,
                width: '100%',
                height: '100%',
                pointerEvents: 'none',
              }}
            >
              {visibleDetections.map(({ det, idx, box }) => {
                const cls = det.category || det.label || 'vehicle';
                const color = BOX_COLORS[cls] || '#22c55e';
                const conf = Math.round(Number(det.confidence || 0) * 100);
                const labelText = `#${idx + 1} ${cls}${conf > 0 ? ` ${conf}%` : ''}`;
                const isHovered = hoveredIdx === idx;
                const tagW = Math.max(66, labelText.length * 6.8 + 10);
                const tagY = Math.max(0, box.y - 18);

                return (
                  <g
                    key={`${idx}-${box.x}-${box.y}`}
                    style={{ pointerEvents: 'auto', cursor: 'pointer' }}
                    onMouseEnter={() => setHoveredIdx(idx)}
                    onMouseLeave={() => setHoveredIdx(null)}
                  >
                    <rect
                      x={box.x}
                      y={box.y}
                      width={box.w}
                      height={box.h}
                      fill={isHovered ? `${color}33` : 'transparent'}
                      stroke={color}
                      strokeWidth={isHovered ? 3.5 : 2.2}
                    />
                    <rect x={box.x} y={tagY} width={tagW} height={18} rx={3} fill={color} />
                    <text
                      x={box.x + 5}
                      y={tagY + 13}
                      fill="#0b0718"
                      fontSize="11"
                      fontWeight="700"
                      fontFamily="Inter, Arial, sans-serif"
                    >
                      {labelText}
                    </text>
                  </g>
                );
              })}
            </svg>
          )}
        </div>
      </div>
    </div>
  );
}
