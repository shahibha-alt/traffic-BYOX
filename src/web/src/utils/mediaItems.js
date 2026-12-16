export function normalizeTrafficAnalytics(ta) {
  if (!ta) return null;
  const totalVehicles = ta.total_unique_vehicles ?? ta.total_vehicles ?? 0;
  return {
    ...ta,
    total_unique_vehicles: totalVehicles,
    total_vehicles: ta.total_vehicles ?? totalVehicles,
    incoming_count: ta.incoming_count ?? 0,
    outgoing_count: ta.outgoing_count ?? 0,
    frames_processed: ta.frames_processed ?? 1,
    vehicle_classification: ta.vehicle_classification || {
      cars: 0,
      motorcycles: 0,
      buses: 0,
      trucks: 0,
    },
  };
}

export function buildMediaItems(videos = [], images = []) {
  const videoItems = videos.map((v) => ({
    mediaKey: `video:${v.id}`,
    mediaType: 'video',
    id: v.id,
    filename: v.filename,
    category: v.category || 'traffic',
    status: v.status || 'uploaded',
    file_path: v.file_path,
    uploaded_at: v.uploaded_at,
    traffic_analytics: normalizeTrafficAnalytics(v.traffic_analytics),
    parking_analytics: v.parking_analytics || null,
  }));

  const imageItems = images.map((img) => ({
    mediaKey: `image:${img.image_id}`,
    mediaType: 'image',
    id: img.image_id,
    image_id: img.image_id,
    filename: img.filename,
    category: img.category || 'traffic',
    status: img.status || 'uploaded',
    file_path: img.file_path,
    uploaded_at: img.uploaded_at,
    traffic_analytics: normalizeTrafficAnalytics(img.traffic_analytics),
    parking_analytics: img.parking_analytics || null,
  }));

  return [...videoItems, ...imageItems].sort(
    (a, b) => new Date(b.uploaded_at || 0) - new Date(a.uploaded_at || 0),
  );
}
