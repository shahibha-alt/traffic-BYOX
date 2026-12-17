import React, { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  Car,
  CheckCircle2,
  FlaskConical,
  LayoutDashboard,
  ParkingSquare,
  RefreshCw,
  Server,
  Settings,
  ShieldAlert,
  Video,
  X,
} from 'lucide-react';
import {
  campusFlowApi,
  getApiBaseUrl,
  setApiBaseUrl,
} from './api/campusflow';
import { DEMO_VIDEOS } from './data/demoData';
import OverviewView from './components/OverviewView';
import VideoLibraryView from './components/VideoLibraryView';
import TrafficView from './components/TrafficView';
import ParkingView from './components/ParkingView';
import GateDecisionView from './components/GateDecisionView';
import SettingsModal from './components/SettingsModal';
import ImageLightboxModal from './components/ImageLightboxModal';

const NAV_ITEMS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'videos', label: 'Media Acquisition', icon: Video },
  { id: 'traffic', label: 'Traffic Analytics', icon: Car },
  { id: 'parking', label: 'Parking Analytics', icon: ParkingSquare },
  { id: 'gate', label: 'Gate Sim & BYOX', icon: ShieldAlert },
];

const PAGE_HEADERS = {
  overview: {
    title: 'Campus Operations Overview',
    subtitle: 'Unified traffic flow, gate decision intelligence, and parking occupancy',
  },
  videos: {
    title: 'Media Acquisition & Processing',
    subtitle: 'Upload mobile MP4 videos or JPG/PNG snapshots and trigger AI detection',
  },
  traffic: {
    title: 'Traffic Analytics',
    subtitle: 'Unique vehicle counts, directional flow, classification & BYOX gate decisions',
  },
  parking: {
    title: 'Parking Analytics',
    subtitle: 'Zone-based parking bay occupancy and availability tracking',
  },
  gate: {
    title: 'Atria Gate Decision & Peak Simulation (BYOX)',
    subtitle: 'PCU congestion index, Type-One action recommendations & 08:00–08:45 AM queue curve',
  },
};

export default function App() {
  const [activeTab, setActiveTab] = useState('overview');
  const [apiBaseUrl, setApiBaseUrlState] = useState(() => getApiBaseUrl());
  const [backendStatus, setBackendStatus] = useState('checking'); // 'online' | 'offline' | 'checking'
  const [videos, setVideos] = useState([]);
  const [images, setImages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [processingId, setProcessingId] = useState(null);
  const [processingImageId, setProcessingImageId] = useState(null);
  const [selectedTrafficId, setSelectedTrafficId] = useState(null);
  const [selectedParkingId, setSelectedParkingId] = useState(null);
  const [isDemoMode, setIsDemoMode] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [lightboxImageId, setLightboxImageId] = useState(null);
  const [toast, setToast] = useState(null);
  const [localPreviewUrls, setLocalPreviewUrls] = useState({});
  const [localImageUrls, setLocalImageUrls] = useState({});

  const showToast = useCallback((type, message) => {
    setToast({ type, message });
  }, []);

  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(() => setToast(null), 5000);
    return () => clearTimeout(timer);
  }, [toast]);

  const loadLiveVideos = useCallback(async (baseUrl = apiBaseUrl) => {
    setBackendStatus('checking');
    setLoading(true);
    try {
      await campusFlowApi.getHealth(baseUrl);
      setBackendStatus('online');
      const [videoListRes, imageListRes] = await Promise.all([
        campusFlowApi.listVideos('', baseUrl),
        campusFlowApi.listImages('', baseUrl).catch(() => ({ images: [] })),
      ]);
      const rawVideos = videoListRes.videos || [];
      const rawImages = imageListRes.images || [];
      const [detailedVideos, detailedImages] = await Promise.all([
        Promise.all(
          rawVideos.map((v) =>
            campusFlowApi.getVideoDetails(v.id, baseUrl).catch(() => v),
          ),
        ),
        Promise.all(
          rawImages.map((img) =>
            campusFlowApi.getImageDetails(img.image_id, baseUrl).catch(() => img),
          ),
        ),
      ]);
      setVideos(detailedVideos);
      setImages(detailedImages);
    } catch {
      setBackendStatus('offline');
      setVideos((prev) => (isDemoMode ? prev : []));
      setImages((prev) => (isDemoMode ? prev : []));
    } finally {
      setLoading(false);
    }
  }, [apiBaseUrl, isDemoMode]);

  useEffect(() => {
    if (!isDemoMode) {
      loadLiveVideos(apiBaseUrl);
    }
  }, [apiBaseUrl, isDemoMode, loadLiveVideos]);

  const handleEnableDemo = () => {
    setIsDemoMode(true);
    setVideos(DEMO_VIDEOS);
    setSelectedTrafficId('video:101');
    setSelectedParkingId(103);
    showToast('info', 'Loaded simulated preview data. All actions run locally in Demo Mode.');
  };

  const handleExitDemo = () => {
    setIsDemoMode(false);
    loadLiveVideos(apiBaseUrl);
  };

  const handleSaveApiBaseUrl = (nextUrl) => {
    const cleaned = setApiBaseUrl(nextUrl);
    setApiBaseUrlState(cleaned);
    setIsDemoMode(false);
    showToast('info', `API endpoint set to ${cleaned}`);
  };

  const handleRunTraffic = async (videoId) => {
    if (isDemoMode) {
      setProcessingId(videoId);
      setTimeout(() => {
        setVideos((prev) =>
          prev.map((v) =>
            v.id === videoId
              ? {
                  ...v,
                  status: 'processed',
                  traffic_analytics: v.traffic_analytics || {
                    id: Date.now(),
                    video_id: videoId,
                    total_unique_vehicles: 36,
                    incoming_count: 20,
                    outgoing_count: 16,
                    vehicle_classification: {
                      cars: 22,
                      motorcycles: 9,
                      buses: 3,
                      trucks: 2,
                    },
                    traffic_density: 4.15,
                    congestion_level: 'Moderate',
                    frames_processed: 360,
                    engine: 'yolo',
                    processed_at: new Date().toISOString(),
                  },
                }
              : v,
          ),
        );
        setProcessingId(null);
        setSelectedTrafficId(videoId);
        showToast('success', `Simulated traffic analysis completed for video #${videoId}.`);
      }, 650);
      return;
    }

    setProcessingId(videoId);
    try {
      const result = await campusFlowApi.processTraffic(videoId, apiBaseUrl);
      const updated = await campusFlowApi.getVideoDetails(videoId, apiBaseUrl);
      setVideos((prev) => prev.map((v) => (v.id === videoId ? updated : v)));
      setSelectedTrafficId(`video:${videoId}`);
      showToast(
        'success',
        `Traffic analysis complete: ${result.total_unique_vehicles} unique vehicles (${result.congestion_level}).`,
      );
    } catch (err) {
      showToast('error', `Traffic processing failed: ${err.message}`);
    } finally {
      setProcessingId(null);
    }
  };

  const handleRunParking = async (videoId, totalSpaces = 10) => {
    if (isDemoMode) {
      setProcessingId(videoId);
      setTimeout(() => {
        const spaces = Math.max(1, Number(totalSpaces) || 10);
        const occupied = Math.min(spaces, Math.max(1, Math.round(spaces * 0.65)));
        const available = spaces - occupied;
        const pct = Number(((occupied / spaces) * 100).toFixed(2));
        setVideos((prev) =>
          prev.map((v) =>
            v.id === videoId
              ? {
                  ...v,
                  status: 'processed',
                  parking_analytics: {
                    id: Date.now(),
                    video_id: videoId,
                    total_spaces: spaces,
                    occupied_spaces: occupied,
                    available_spaces: available,
                    occupancy_percentage: pct,
                    frames_processed: 120,
                    engine: 'yolo',
                    processed_at: new Date().toISOString(),
                  },
                }
              : v,
          ),
        );
        setProcessingId(null);
        setSelectedParkingId(videoId);
        showToast(
          'success',
          `Simulated parking analysis complete: ${occupied}/${spaces} spaces occupied (${pct}%).`,
        );
      }, 650);
      return;
    }

    setProcessingId(videoId);
    try {
      const result = await campusFlowApi.processParking(
        videoId,
        totalSpaces,
        apiBaseUrl,
      );
      const updated = await campusFlowApi.getVideoDetails(videoId, apiBaseUrl);
      setVideos((prev) => prev.map((v) => (v.id === videoId ? updated : v)));
      setSelectedParkingId(videoId);
      showToast(
        'success',
        `Parking analysis complete: ${result.occupied_spaces}/${result.total_spaces} occupied (${result.occupancy_percentage}%).`,
      );
    } catch (err) {
      showToast('error', `Parking processing failed: ${err.message}`);
    } finally {
      setProcessingId(null);
    }
  };

  const handleProcessImage = async (imageId) => {
    if (isDemoMode) {
      setProcessingImageId(imageId);
      setTimeout(() => {
        setImages((prev) =>
          prev.map((img) =>
            img.image_id === imageId
              ? {
                  ...img,
                  status: 'processed',
                  traffic_analytics: {
                    id: Date.now(),
                    image_id: imageId,
                    total_vehicles: 5,
                    vehicle_classification: {
                      cars: 3,
                      motorcycles: 2,
                      buses: 0,
                      trucks: 0,
                    },
                    traffic_density: 5.7,
                    weighted_demand_pcu: 5.7,
                    congestion_index: 0.42,
                    congestion_level: 'Moderate',
                    queue_length_pcu: 4.5,
                    queue_length_vehicles: 3.9,
                    queue_length_meters: 20.3,
                    image_width: 840,
                    image_height: 540,
                    detections: [
                      { bbox: [70, 235, 180, 290], category: 'cars', confidence: 0.93 },
                      { bbox: [360, 235, 470, 290], category: 'cars', confidence: 0.91 },
                      { bbox: [650, 235, 760, 290], category: 'cars', confidence: 0.92 },
                      { bbox: [95, 305, 150, 342], category: 'motorcycles', confidence: 0.88 },
                      { bbox: [455, 305, 510, 342], category: 'motorcycles', confidence: 0.87 },
                    ],
                    engine: 'opencv_fallback',
                    processed_at: new Date().toISOString(),
                  },
                }
              : img,
          ),
        );
        setProcessingImageId(null);
        showToast('success', 'Simulated image detection completed.');
      }, 450);
      return;
    }

    setProcessingImageId(imageId);
    try {
      const result = await campusFlowApi.processTrafficImage(imageId, apiBaseUrl);
      const updated = await campusFlowApi.getImageDetails(imageId, apiBaseUrl);
      setImages((prev) =>
        prev.map((img) => (img.image_id === imageId ? updated : img)),
      );
      showToast(
        'success',
        `Image analysis complete: ${result.total_vehicles} vehicles detected (${result.congestion_level}).`,
      );
    } catch (err) {
      showToast('error', `Image detection failed: ${err.message}`);
    } finally {
      setProcessingImageId(null);
    }
  };

  const handleUpload = async (fileOrFiles, category, options = {}) => {
    const { mediaType = 'video', autoProcess, totalSpaces, resolvedCategory } = options;

    if (mediaType === 'image') {
      const files = Array.isArray(fileOrFiles) ? fileOrFiles : [fileOrFiles];
      if (files.length === 0) return false;

      if (isDemoMode) {
        const createdIds = [];
        const newPreviews = {};
        const newRecords = files.map((file, idx) => {
          const fakeId = `demo-${Date.now()}-${idx}`;
          createdIds.push(fakeId);
          newPreviews[fakeId] = URL.createObjectURL(file);
          return {
            image_id: fakeId,
            filename: file.name,
            category: resolvedCategory || 'traffic',
            file_path: `data/uploads/images/${fakeId}`,
            status: 'uploaded',
            uploaded_at: new Date().toISOString(),
            traffic_analytics: null,
          };
        });
        setLocalImageUrls((prev) => ({ ...prev, ...newPreviews }));
        setImages((prev) => [...newRecords, ...prev]);
        showToast(
          'success',
          `Added ${newRecords.length} image sample${newRecords.length > 1 ? 's' : ''} in Demo Mode.`,
        );
        if (autoProcess) {
          for (const fakeId of createdIds) {
            await handleProcessImage(fakeId);
          }
        }
        return true;
      }

      setUploading(true);
      try {
        const batchResult =
          files.length === 1
            ? {
                images: [await campusFlowApi.uploadImage(files[0], category, apiBaseUrl)],
                error_count: 0,
                errors: [],
              }
            : await campusFlowApi.uploadImages(files, category, apiBaseUrl);
        const uploadedList = batchResult.images || [];
        const previewByName = new Map(files.map((f) => [f.name, URL.createObjectURL(f)]));
        const nextPreviews = {};
        for (const item of uploadedList) {
          const url = previewByName.get(item.filename);
          if (url) nextPreviews[item.image_id] = url;
        }
        setLocalImageUrls((prev) => ({ ...prev, ...nextPreviews }));

        const detailedList = await Promise.all(
          uploadedList.map((item) =>
            campusFlowApi.getImageDetails(item.image_id, apiBaseUrl).catch(() => item),
          ),
        );
        const uploadedIds = new Set(detailedList.map((d) => d.image_id));
        setImages((prev) => [
          ...detailedList,
          ...prev.filter((img) => !uploadedIds.has(img.image_id)),
        ]);

        const errMsg =
          batchResult.error_count > 0
            ? ` (${batchResult.error_count} skipped: ${batchResult.errors[0]?.detail || 'invalid file'})`
            : '';
        showToast(
          batchResult.error_count > 0 ? 'warning' : 'success',
          `Uploaded ${uploadedList.length} image${uploadedList.length === 1 ? '' : 's'}${errMsg}.`,
        );

        if (autoProcess) {
          for (const item of uploadedList) {
            await handleProcessImage(item.image_id);
          }
        }
        return uploadedList.length > 0;
      } catch (err) {
        showToast('error', `Image upload failed: ${err.message}`);
        return false;
      } finally {
        setUploading(false);
      }
    }

    const file = Array.isArray(fileOrFiles) ? fileOrFiles[0] : fileOrFiles;

    if (isDemoMode) {
      const nextId = Math.max(100, ...videos.map((v) => v.id)) + 1;
      const previewUrl = URL.createObjectURL(file);
      setLocalPreviewUrls((prev) => ({ ...prev, [nextId]: previewUrl }));
      const newVideo = {
        id: nextId,
        filename: file.name,
        category: resolvedCategory || 'traffic',
        file_path: `uploads/${resolvedCategory || 'traffic'}/${file.name}`,
        status: 'uploaded',
        uploaded_at: new Date().toISOString(),
        traffic_analytics: null,
        parking_analytics: null,
      };
      setVideos((prev) => [newVideo, ...prev]);
      showToast('success', `Added "${file.name}" in Demo Mode.`);
      if (autoProcess) {
        if (newVideo.category === 'parking') {
          await handleRunParking(nextId, totalSpaces);
        } else {
          await handleRunTraffic(nextId);
        }
      }
      return true;
    }

    setUploading(true);
    try {
      const uploaded = await campusFlowApi.uploadVideo(file, category, apiBaseUrl);
      const previewUrl = URL.createObjectURL(file);
      setLocalPreviewUrls((prev) => ({ ...prev, [uploaded.id]: previewUrl }));

      const details = await campusFlowApi.getVideoDetails(uploaded.id, apiBaseUrl);
      setVideos((prev) => [details, ...prev.filter((v) => v.id !== details.id)]);
      showToast('success', `Uploaded "${uploaded.filename}" (#${uploaded.id}).`);

      if (autoProcess) {
        if (uploaded.category === 'parking') {
          await handleRunParking(uploaded.id, totalSpaces);
          setActiveTab('parking');
        } else {
          await handleRunTraffic(uploaded.id);
          setActiveTab('traffic');
        }
      }
      return true;
    } catch (err) {
      showToast('error', `Upload failed: ${err.message}`);
      return false;
    } finally {
      setUploading(false);
    }
  };

  const handleInspectVideo = (video) => {
    if (video.category === 'parking') {
      setSelectedParkingId(video.id);
      setActiveTab('parking');
    } else {
      setSelectedTrafficId(`video:${video.id}`);
      setActiveTab('traffic');
    }
  };

  const lightboxImage = lightboxImageId
    ? images.find((img) => img.image_id === lightboxImageId) || null
    : null;
  const lightboxImageSrc = lightboxImage
    ? localImageUrls[lightboxImage.image_id] ||
      (!isDemoMode
        ? campusFlowApi.getImageFileUrl(lightboxImage.image_id, apiBaseUrl)
        : '')
    : '';

  const header = PAGE_HEADERS[activeTab];

  return (
    <div className="app-shell">
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="brand-header">
          <div className="brand-logo">
            <Activity size={20} />
          </div>
          <div>
            <div className="brand-title">CampusFlow</div>
            <div className="brand-subtitle">Traffic &amp; Parking AI</div>
          </div>
        </div>

        <div className="nav-section-label">Analytics Workspace</div>
        <nav className="nav-list">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            let count = null;
            if (item.id === 'videos') count = videos.length + images.length;
            if (item.id === 'traffic')
              count =
                videos.filter((v) => v.category === 'traffic').length +
                images.filter((i) => i.category === 'traffic').length;
            if (item.id === 'parking')
              count = videos.filter((v) => v.category === 'parking').length;

            return (
              <button
                key={item.id}
                type="button"
                className={`nav-item ${activeTab === item.id ? 'active' : ''}`}
                onClick={() => setActiveTab(item.id)}
              >
                <Icon size={17} />
                <span>{item.label}</span>
                {count !== null && <span className="nav-badge">{count}</span>}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          <div className="connection-card">
            <div className="connection-row" style={{ marginBottom: 6 }}>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 7, fontWeight: 600, color: '#f8fafc' }}>
                <span
                  className={`status-dot ${
                    isDemoMode ? 'checking' : backendStatus
                  }`}
                />
                {isDemoMode
                  ? 'Demo Preview'
                  : backendStatus === 'online'
                    ? 'FastAPI Online'
                    : backendStatus === 'checking'
                      ? 'Checking API...'
                      : 'FastAPI Offline'}
              </span>
              <button
                type="button"
                onClick={() => setShowSettings(true)}
                title="Configure API URL"
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: '#94a3b8',
                  cursor: 'pointer',
                  padding: 2,
                }}
              >
                <Settings size={14} />
              </button>
            </div>
            <div
              className="mono"
              style={{
                fontSize: 11,
                color: '#94a3b8',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                whiteSpace: 'nowrap',
              }}
            >
              {apiBaseUrl}
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="main-content">
        <header className="topbar">
          <div className="topbar-title-group">
            <h1>{header.title}</h1>
            <p>{header.subtitle}</p>
          </div>

          <div className="topbar-actions">
            {isDemoMode ? (
              <button type="button" className="btn btn-sm" onClick={handleExitDemo}>
                <Server size={14} />
                Switch to Live Backend
              </button>
            ) : (
              <button type="button" className="btn btn-sm" onClick={handleEnableDemo}>
                <FlaskConical size={14} />
                Demo Preview
              </button>
            )}

            <button
              type="button"
              className="btn btn-sm"
              onClick={() => setShowSettings(true)}
            >
              <Settings size={14} />
              API Settings
            </button>

            {!isDemoMode && (
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => loadLiveVideos(apiBaseUrl)}
                disabled={loading}
              >
                <RefreshCw size={14} className={loading ? 'spin' : ''} />
                Sync
              </button>
            )}
          </div>
        </header>

        <main className="page-body">
          {/* Status / Notification Banners */}
          {isDemoMode && (
            <div className="banner warning">
              <div className="banner-left">
                <FlaskConical size={17} />
                <span>
                  <strong>Demo Preview Mode active:</strong> Displaying simulated campus
                  traffic and parking metrics. Switch to Live Backend to process real MP4
                  uploads.
                </span>
              </div>
              <button type="button" className="btn btn-sm" onClick={handleExitDemo}>
                Connect Live API
              </button>
            </div>
          )}

          {!isDemoMode && backendStatus === 'offline' && (
            <div className="banner error">
              <div className="banner-left">
                <AlertTriangle size={17} />
                <span>
                  Cannot reach CampusFlow backend at{' '}
                  <code className="mono">{apiBaseUrl}</code>. Start FastAPI with{' '}
                  <code className="mono">
                    uvicorn src.api.main:app --reload --port 8001
                  </code>{' '}
                  or enable Demo Preview.
                </span>
              </div>
              <div style={{ display: 'flex', gap: 8 }}>
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => loadLiveVideos(apiBaseUrl)}
                >
                  Retry
                </button>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  onClick={handleEnableDemo}
                >
                  Demo Preview
                </button>
              </div>
            </div>
          )}

          {toast && (
            <div className={`banner ${toast.type}`}>
              <div className="banner-left">
                <CheckCircle2 size={16} />
                <span>{toast.message}</span>
              </div>
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => setToast(null)}
              >
                <X size={14} />
              </button>
            </div>
          )}

          {/* Active Page */}
          {activeTab === 'overview' && (
            <OverviewView
              videos={videos}
              images={images}
              apiBaseUrl={apiBaseUrl}
              localImageUrls={localImageUrls}
              onNavigate={setActiveTab}
              onInspectVideo={handleInspectVideo}
              onPreviewImage={(img) => setLightboxImageId(img.image_id)}
              onEnableDemo={handleEnableDemo}
              isDemoMode={isDemoMode}
            />
          )}

          {activeTab === 'videos' && (
            <VideoLibraryView
              videos={videos}
              images={images}
              apiBaseUrl={apiBaseUrl}
              localImageUrls={localImageUrls}
              onUpload={handleUpload}
              uploading={uploading}
              onRunTraffic={handleRunTraffic}
              onRunParking={handleRunParking}
              onInspectVideo={handleInspectVideo}
              onProcessImage={handleProcessImage}
              onPreviewImage={(img) => setLightboxImageId(img.image_id)}
              processingImageId={processingImageId}
              onRefresh={() =>
                isDemoMode ? handleEnableDemo() : loadLiveVideos(apiBaseUrl)
              }
              processingId={processingId}
              isDemoMode={isDemoMode}
            />
          )}

          {activeTab === 'traffic' && (
            <TrafficView
              videos={videos}
              images={images}
              apiBaseUrl={apiBaseUrl}
              selectedMediaKey={selectedTrafficId}
              onSelectMedia={setSelectedTrafficId}
              onRunTraffic={handleRunTraffic}
              onProcessImage={handleProcessImage}
              onPreviewImage={(img) => setLightboxImageId(img.image_id)}
              processingId={processingId}
              processingImageId={processingImageId}
              localPreviewUrls={localPreviewUrls}
              localImageUrls={localImageUrls}
              isDemoMode={isDemoMode}
            />
          )}

          {activeTab === 'parking' && (
            <ParkingView
              videos={videos}
              selectedVideoId={selectedParkingId}
              onSelectVideo={setSelectedParkingId}
              onRunParking={handleRunParking}
              processingId={processingId}
              localPreviewUrls={localPreviewUrls}
            />
          )}

          {activeTab === 'gate' && (
            <GateDecisionView videos={videos} images={images} />
          )}
        </main>
      </div>

      {lightboxImage && (
        <ImageLightboxModal
          image={lightboxImage}
          imageSrc={lightboxImageSrc}
          apiBaseUrl={apiBaseUrl}
          isDemoMode={isDemoMode}
          isProcessing={processingImageId === lightboxImage.image_id}
          onProcessImage={handleProcessImage}
          onClose={() => setLightboxImageId(null)}
        />
      )}

      {showSettings && (
        <SettingsModal
          apiBaseUrl={apiBaseUrl}
          onSaveApiBaseUrl={handleSaveApiBaseUrl}
          onClose={() => setShowSettings(false)}
        />
      )}
    </div>
  );
}
