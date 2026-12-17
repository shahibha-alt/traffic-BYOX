export function formatDateTime(isoString) {
  if (!isoString) return '—';
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return isoString;
  return date.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function inferCategoryFromFilename(filename = '') {
  return filename.toLowerCase().includes('parking') ? 'parking' : 'traffic';
}

export function congestionBadgeClass(level) {
  const normalized = (level || '').toLowerCase();
  if (normalized === 'severe' || normalized === 'high') return 'badge badge-high';
  if (normalized === 'heavy' || normalized === 'moderate') return 'badge badge-moderate';
  if (normalized === 'no data') return 'badge badge-engine';
  return 'badge badge-low';
}

export function engineLabel(engine) {
  if (!engine) return 'Unknown';
  if (engine === 'yolo') return 'YOLOv11 + ByteTrack';
  if (engine === 'opencv_fallback') return 'OpenCV Fallback';
  return engine;
}

export const VEHICLE_COLORS = {
  cars: '#2563eb',
  motorcycles: '#0ea5e9',
  buses: '#f59e0b',
  trucks: '#8b5cf6',
};

export const VEHICLE_LABELS = {
  cars: 'Cars',
  motorcycles: 'Motorcycles',
  buses: 'Buses',
  trucks: 'Trucks',
};
