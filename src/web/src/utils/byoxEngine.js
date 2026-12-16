/**
 * JavaScript port of traffic-BYOX (CampusFlow P1):
 * - src/analytics/congestion_model.py
 * - src/analytics/decision_engine.py
 * - src/analytics/simulator.py
 * - src/vision/static_dectector.py color & class contract
 */

export const BYOX_DEMAND_WEIGHTS = {
  people: 0.25,
  scooters: 0.5,
  motorbikes: 0.6,
  cars: 1.5,
};

export const BYOX_AREA_MULTIPLIERS = {
  people: 0.6,
  scooters: 0.9,
  motorbikes: 1.0,
  cars: 1.25,
};

export const BYOX_AVG_BOX_PX = {
  cars: 7500,
  motorbikes: 3000,
  scooters: 2600,
  people: 1800,
};

// RGB hex equivalents of BGR CLASS_COLORS in static_dectector.py
export const BYOX_CLASS_META = {
  people: { label: 'People', color: '#eab308', badgeBg: '#fef9c3', badgeText: '#854d0e', pcu: 0.25 },
  scooters: { label: 'Scooters', color: '#22c55e', badgeBg: '#dcfce7', badgeText: '#166534', pcu: 0.5 },
  motorbikes: { label: 'Motorbikes', color: '#f97316', badgeBg: '#ffedd5', badgeText: '#9a3412', pcu: 0.6 },
  cars: { label: 'Cars', color: '#2563eb', badgeBg: '#dbeafe', badgeText: '#1e40af', pcu: 1.5 },
  gates: { label: 'Gates (ROI)', color: '#d946ef', badgeBg: '#fae8ff', badgeText: '#86198f', pcu: 0 },
  roads: { label: 'Roads (ROI)', color: '#64748b', badgeBg: '#f1f5f9', badgeText: '#334155', pcu: 0 },
};

export function classifyByoxLevel(congestionIndex) {
  if (congestionIndex === null || congestionIndex === undefined || Number.isNaN(congestionIndex)) {
    return 'No Data';
  }
  if (congestionIndex <= 0.3) return 'Free Flow';
  if (congestionIndex <= 0.55) return 'Moderate';
  if (congestionIndex <= 0.75) return 'Heavy';
  return 'Severe';
}

export function computeWeightedDemand(countsByClass = {}) {
  let totalPcu = 0;
  const contributions = {};

  for (const [cls, weight] of Object.entries(BYOX_DEMAND_WEIGHTS)) {
    const count = Math.max(0, Number.parseInt(countsByClass[cls] || 0, 10) || 0);
    const contribution = count * weight;
    contributions[cls] = contribution;
    totalPcu += contribution;
  }

  if (totalPcu <= 0) {
    return { totalPcu: 0, dominantClass: 'none', contributions };
  }

  let dominantClass = 'none';
  let maxContribution = -1;
  for (const [cls, value] of Object.entries(contributions)) {
    if (value > maxContribution) {
      maxContribution = value;
      dominantClass = cls;
    }
  }

  return {
    totalPcu: Number(totalPcu.toFixed(4)),
    dominantClass,
    contributions,
  };
}

export function synthesizeRecordFromCounts(counts = {}, roadAreaPx = 200000) {
  const detections = [];
  for (const [label, rawCount] of Object.entries(counts)) {
    const count = Math.max(0, Number.parseInt(rawCount || 0, 10) || 0);
    const boxArea = BYOX_AVG_BOX_PX[label] || 0;
    for (let i = 0; i < count; i += 1) {
      detections.push({ label, area_px: boxArea });
    }
  }
  return {
    available_road_area_px: roadAreaPx,
    counts_by_class: counts,
    detections,
  };
}

export function evaluateFrameCongestion(
  detectionRecord,
  {
    queuePcu = 0,
    bufferCapacityPcu = 15,
    areaWeight = 0.6,
    queueWeight = 0.4,
  } = {},
) {
  if (!detectionRecord) {
    return {
      congestion_index: null,
      level: 'No Data',
      area_occupancy_ratio: 0,
      queue_pressure_ratio: 0,
      weighted_demand_pcu: 0,
      dominant_class: 'none',
    };
  }

  const availableArea = Number(detectionRecord.available_road_area_px || 0);
  if (availableArea <= 0 || bufferCapacityPcu <= 0) {
    return {
      congestion_index: null,
      level: 'No Data',
      area_occupancy_ratio: 0,
      queue_pressure_ratio: 0,
      weighted_demand_pcu: 0,
      dominant_class: 'none',
    };
  }

  const counts = detectionRecord.counts_by_class || {};
  const { totalPcu: weightedPcu, dominantClass } = computeWeightedDemand(counts);

  let weightedAreaPx = 0;
  const detections = detectionRecord.detections || [];
  for (const det of detections) {
    const label = det.label || '';
    if (label in BYOX_AREA_MULTIPLIERS) {
      weightedAreaPx += Math.max(0, Number(det.area_px || 0)) * BYOX_AREA_MULTIPLIERS[label];
    }
  }

  const areaRatio = Math.min(1, weightedAreaPx / availableArea);
  const queueRatio = Math.min(1, Math.max(0, Number(queuePcu)) / Number(bufferCapacityPcu));

  const weightSum = areaWeight + queueWeight;
  const normAreaW = weightSum > 0 ? areaWeight / weightSum : 0.6;
  const normQueueW = weightSum > 0 ? queueWeight / weightSum : 0.4;

  const ci = Number(
    Math.min(1, Math.max(0, normAreaW * areaRatio + normQueueW * queueRatio)).toFixed(4),
  );

  return {
    congestion_index: ci,
    level: classifyByoxLevel(ci),
    area_occupancy_ratio: Number(areaRatio.toFixed(4)),
    queue_pressure_ratio: Number(queueRatio.toFixed(4)),
    weighted_demand_pcu: weightedPcu,
    dominant_class: dominantClass,
  };
}

export function stepQueueDynamics(
  currentQueuePcu,
  arrivalPcuPerMin,
  baseClearancePcuPerMin,
  dropoffDwellSec,
  activeLanes = 1,
) {
  const dwellPenalty = 1 + Math.max(0, dropoffDwellSec) / 30;
  const effectiveClearance =
    (Math.max(0.1, baseClearancePcuPerMin) * Math.max(1, activeLanes)) / dwellPenalty;
  const nextQueue = Math.max(
    0,
    Number(currentQueuePcu) + Number(arrivalPcuPerMin) - effectiveClearance,
  );
  return {
    nextQueue: Number(nextQueue.toFixed(4)),
    effectiveClearance: Number(effectiveClearance.toFixed(4)),
  };
}

export function recommendGateActions(
  metrics,
  queuePcu,
  dropoffDwellSec,
  bufferCapacityPcu = 15,
) {
  if (metrics.congestion_index === null || metrics.level === 'No Data') {
    return {
      action_code: 'CHECK_INPUT_SOURCE',
      priority: 'HIGH',
      summary: 'No valid gate frame or road area calibration available.',
      reasons: ["Congestion metrics returned 'No Data'."],
    };
  }

  const reasons = [
    `Congestion Index=${metrics.congestion_index.toFixed(2)} (${metrics.level})`,
    `Queue=${Number(queuePcu).toFixed(1)}/${Number(bufferCapacityPcu).toFixed(1)} PCU`,
  ];

  if (metrics.level === 'Severe' || queuePcu >= bufferCapacityPcu) {
    reasons.push(
      `Dominant pressure=${metrics.dominant_class}, dwell=${Math.round(dropoffDwellSec)}s`,
    );
    if (dropoffDwellSec >= 20 || metrics.dominant_class === 'cars') {
      return {
        action_code: 'DIVERT_DROP_OFF_BEFORE_GATE',
        priority: 'CRITICAL',
        summary: 'Divert car drop-offs 50m ahead of gate and open overflow lane.',
        reasons,
      };
    }
    return {
      action_code: 'HOLD_HEAVY_ENTRY_AND_OPEN_2W_BYPASS',
      priority: 'CRITICAL',
      summary: 'Open emergency 2-wheeler bypass and meter gate entry until queue clears.',
      reasons,
    };
  }

  if (metrics.level === 'Heavy') {
    reasons.push(`Dominant class=${metrics.dominant_class}`);
    if (metrics.dominant_class === 'motorbikes' || metrics.dominant_class === 'scooters') {
      return {
        action_code: 'OPEN_DEDICATED_2W_LANE',
        priority: 'HIGH',
        summary: 'Separate two-wheelers into dedicated left gate lane to restore flow.',
        reasons,
      };
    }
    if (metrics.dominant_class === 'people') {
      return {
        action_code: 'SEPARATE_PEDESTRIAN_CORRIDOR',
        priority: 'HIGH',
        summary: 'Channel pedestrians along side walkway away from vehicle gate throat.',
        reasons,
      };
    }
    return {
      action_code: 'ENFORCE_15S_DROP_OFF_MARSHAL',
      priority: 'HIGH',
      summary: 'Deploy gate marshal to enforce <=15s vehicle drop-off clearance.',
      reasons,
    };
  }

  if (metrics.level === 'Moderate') {
    if (dropoffDwellSec >= 20) {
      reasons.push(`Elevated drop-off dwell=${Math.round(dropoffDwellSec)}s`);
      return {
        action_code: 'KEEP_DROP_OFF_ZONE_MOVING',
        priority: 'MEDIUM',
        summary: 'Wave drop-off cars forward to keep gate throat clear before surge peaks.',
        reasons,
      };
    }
    return {
      action_code: 'MONITOR_PEAK_SURGE',
      priority: 'LOW',
      summary: 'Prepare secondary two-wheeler cone lane as morning arrivals build.',
      reasons,
    };
  }

  return {
    action_code: 'MAINTAIN_NORMAL_OPS',
    priority: 'NONE',
    summary: 'Gate flow is healthy; maintain standard single-lane operations.',
    reasons,
  };
}

export function defaultPeakCounts(minuteOffset) {
  if (minuteOffset >= 15 && minuteOffset <= 30) {
    return { cars: 6, motorbikes: 7, scooters: 8, people: 12 };
  }
  if (minuteOffset >= 8 && minuteOffset <= 38) {
    return { cars: 4, motorbikes: 4, scooters: 5, people: 6 };
  }
  return { cars: 1, motorbikes: 2, scooters: 2, people: 3 };
}

export function simulatePeakWindow({
  durationMinutes = 45,
  bufferCapacityPcu = 15,
  baseClearancePcuPerMin = 14,
  peakDwellSec = 26,
  offPeakDwellSec = 14,
  roadAreaPx = 200000,
  adaptiveSecondLane = true,
  batchImages = null,
} = {}) {
  let queuePcu = 0;
  const steps = [];

  for (let minute = 0; minute < durationMinutes; minute += 1) {
    let counts;
    let record;

    if (Array.isArray(batchImages) && batchImages.length > 0) {
      record = batchImages[minute % batchImages.length];
      counts = record.counts_by_class || {};
    } else {
      counts = defaultPeakCounts(minute);
      record = synthesizeRecordFromCounts(counts, roadAreaPx);
    }

    const dwellSec = minute >= 15 && minute <= 30 ? peakDwellSec : offPeakDwellSec;
    const prevPriority = steps.length > 0 ? steps[steps.length - 1].priority : 'NONE';
    const activeLanes =
      adaptiveSecondLane && (prevPriority === 'HIGH' || prevPriority === 'CRITICAL') ? 2 : 1;

    const preMetrics = evaluateFrameCongestion(record, {
      queuePcu,
      bufferCapacityPcu,
    });
    const arrivalPcu = preMetrics.weighted_demand_pcu;

    const { nextQueue, effectiveClearance } = stepQueueDynamics(
      queuePcu,
      arrivalPcu,
      baseClearancePcuPerMin,
      dwellSec,
      activeLanes,
    );
    queuePcu = nextQueue;

    const metrics = evaluateFrameCongestion(record, {
      queuePcu,
      bufferCapacityPcu,
    });
    const decision = recommendGateActions(
      metrics,
      queuePcu,
      dwellSec,
      bufferCapacityPcu,
    );

    const clockTime = `08:${String(minute).padStart(2, '0')}`;
    steps.push({
      minute_offset: minute,
      clock_time: clockTime,
      counts_by_class: counts,
      active_lanes: activeLanes,
      dwell_sec: dwellSec,
      arrival_pcu: arrivalPcu,
      effective_clearance_pcu: effectiveClearance,
      queue_pcu: queuePcu,
      congestion_index: metrics.congestion_index ?? 0,
      level: metrics.level,
      area_occupancy_ratio: metrics.area_occupancy_ratio,
      queue_pressure_ratio: metrics.queue_pressure_ratio,
      dominant_class: metrics.dominant_class,
      action_code: decision.action_code,
      priority: decision.priority,
      recommendation: decision.summary,
      reasons: decision.reasons,
    });
  }

  const peakCongestionIndex = steps.reduce(
    (max, s) => Math.max(max, s.congestion_index),
    0,
  );
  const peakQueuePcu = steps.reduce((max, s) => Math.max(max, s.queue_pcu), 0);

  return {
    total_minutes: steps.length,
    peak_congestion_index: peakCongestionIndex,
    peak_queue_pcu: peakQueuePcu,
    steps,
  };
}

/**
 * Bridge CampusFlow FastAPI traffic_analytics into traffic-BYOX frame evaluation
 * and Type-One Gate Decision recommendations.
 */
export function evaluateBackendTrafficWithByox(trafficAnalytics) {
  if (!trafficAnalytics) return null;
  const cls = trafficAnalytics.vehicle_classification || {};
  // Map FastAPI traffic categories -> traffic-BYOX classes
  // Estimate per-frame density counts from traffic_density and class ratios
  const totalUnique = Math.max(1, trafficAnalytics.total_unique_vehicles || 1);
  const density = Number(trafficAnalytics.traffic_density || 0);
  const scale = density > 0 ? Math.min(1, density / totalUnique) : 0.2;

  const counts = {
    cars: Math.round(((cls.cars || 0) + (cls.buses || 0) * 1.5 + (cls.trucks || 0) * 1.5) * scale),
    motorbikes: Math.round((cls.motorcycles || 0) * scale),
    scooters: 0,
    people: 0,
  };

  // Ensure non-zero vehicles contribute if density > 0
  if (density > 0 && counts.cars + counts.motorbikes === 0) {
    counts.cars = Math.max(1, Math.round(density));
  }

  const record = synthesizeRecordFromCounts(counts, 200000);
  const estimatedQueuePcu = Number((density * 1.35).toFixed(2));
  const metrics = evaluateFrameCongestion(record, {
    queuePcu: estimatedQueuePcu,
    bufferCapacityPcu: 15,
  });
  const dwellSec = trafficAnalytics.congestion_level === 'High' ? 24 : 14;
  const decision = recommendGateActions(metrics, estimatedQueuePcu, dwellSec, 15);

  return {
    counts,
    estimatedQueuePcu,
    dwellSec,
    metrics,
    decision,
  };
}
