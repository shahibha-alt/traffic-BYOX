const DEFAULT_API_BASE = 'http://127.0.0.1:8001';
const STORAGE_KEY = 'campusflow_api_base';

export function getApiBaseUrl() {
  try {
    return localStorage.getItem(STORAGE_KEY) || DEFAULT_API_BASE;
  } catch {
    return DEFAULT_API_BASE;
  }
}

export function setApiBaseUrl(url) {
  const cleaned = (url || DEFAULT_API_BASE).trim().replace(/\/+$/, '');
  try {
    localStorage.setItem(STORAGE_KEY, cleaned);
  } catch {
    // Ignore storage errors in restricted contexts
  }
  return cleaned;
}

async function request(path, options = {}, baseUrl = getApiBaseUrl()) {
  const url = `${baseUrl}${path}`;
  const response = await fetch(url, options);
  const contentType = response.headers.get('content-type') || '';
  const payload = contentType.includes('application/json')
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    const detail =
      typeof payload === 'object' && payload !== null && 'detail' in payload
        ? payload.detail
        : typeof payload === 'string' && payload
          ? payload
          : `Request failed with status ${response.status}`;
    throw new Error(detail);
  }

  return payload;
}

export const campusFlowApi = {
  getRoot(baseUrl) {
    return request('/', { method: 'GET' }, baseUrl);
  },

  getHealth(baseUrl) {
    return request('/health', { method: 'GET' }, baseUrl);
  },

  listVideos(category = '', baseUrl) {
    const query = category ? `?category=${encodeURIComponent(category)}` : '';
    return request(`/videos${query}`, { method: 'GET' }, baseUrl);
  },

  getVideoDetails(videoId, baseUrl) {
    return request(`/videos/${videoId}`, { method: 'GET' }, baseUrl);
  },

  getVideoFileUrl(videoId, baseUrl = getApiBaseUrl()) {
    const cleaned = (baseUrl || DEFAULT_API_BASE).trim().replace(/\/+$/, '');
    return `${cleaned}/videos/${videoId}/file`;
  },

  uploadVideo(file, category = '', baseUrl) {
    const formData = new FormData();
    formData.append('file', file);
    if (category) {
      formData.append('category', category);
    }
    return request(
      '/videos/upload',
      {
        method: 'POST',
        body: formData,
      },
      baseUrl,
    );
  },

  processTraffic(videoId, baseUrl) {
    return request(`/traffic/process/${videoId}`, { method: 'POST' }, baseUrl);
  },

  processParking(videoId, totalSpaces = 10, baseUrl) {
    const spaces = Math.max(1, Number.parseInt(totalSpaces, 10) || 10);
    return request(
      `/parking/process/${videoId}?total_spaces=${spaces}`,
      { method: 'POST' },
      baseUrl,
    );
  },

  listImages(category = '', baseUrl) {
    const query = category ? `?category=${encodeURIComponent(category)}` : '';
    return request(`/images${query}`, { method: 'GET' }, baseUrl);
  },

  getImageDetails(imageId, baseUrl) {
    return request(`/images/${encodeURIComponent(imageId)}`, { method: 'GET' }, baseUrl);
  },

  getImageFileUrl(imageId, baseUrl = getApiBaseUrl()) {
    const cleaned = (baseUrl || DEFAULT_API_BASE).trim().replace(/\/+$/, '');
    return `${cleaned}/images/${encodeURIComponent(imageId)}/file`;
  },

  getAnnotatedImageUrl(imageId, baseUrl = getApiBaseUrl()) {
    const cleaned = (baseUrl || DEFAULT_API_BASE).trim().replace(/\/+$/, '');
    return `${cleaned}/images/${encodeURIComponent(imageId)}/annotated`;
  },

  getAnalyticsSummary(baseUrl) {
    return request('/analytics/summary', { method: 'GET' }, baseUrl);
  },

  uploadImage(file, category = '', baseUrl) {
    const formData = new FormData();
    formData.append('file', file);
    if (category) {
      formData.append('category', category);
    }
    return request(
      '/images/upload',
      {
        method: 'POST',
        body: formData,
      },
      baseUrl,
    );
  },

  uploadImages(files, category = '', baseUrl) {
    const formData = new FormData();
    for (const file of files) {
      formData.append('files', file);
    }
    if (category) {
      formData.append('category', category);
    }
    return request(
      '/images/upload-batch',
      {
        method: 'POST',
        body: formData,
      },
      baseUrl,
    );
  },

  processTrafficImage(imageId, baseUrl) {
    return request(
      `/traffic/process-image/${encodeURIComponent(imageId)}`,
      { method: 'POST' },
      baseUrl,
    );
  },

  processParkingImage(imageId, totalSpaces = 10, baseUrl) {
    const spaces = Math.max(1, Number.parseInt(totalSpaces, 10) || 10);
    return request(
      `/parking/process-image/${encodeURIComponent(imageId)}?total_spaces=${spaces}`,
      { method: 'POST' },
      baseUrl,
    );
  },
};
