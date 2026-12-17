import React, { useEffect, useRef, useState } from 'react';
import {
  UploadCloud,
  FileVideo,
  Image as ImageIcon,
  Loader2,
  Sparkles,
  X,
} from 'lucide-react';
import { inferCategoryFromFilename } from '../utils/formatters';

function fileKey(file) {
  return `${file.name}:${file.size}:${file.lastModified}`;
}

export default function UploadPanel({
  onUpload,
  uploading,
  disabled,
  compact = false,
}) {
  const inputRef = useRef(null);
  const [mediaType, setMediaType] = useState('video'); // 'video' | 'image'
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [previewItems, setPreviewItems] = useState([]);
  const [category, setCategory] = useState('');
  const [dragging, setDragging] = useState(false);
  const [autoProcess, setAutoProcess] = useState(true);
  const [totalSpaces, setTotalSpaces] = useState(10);

  const isImage = mediaType === 'image';
  const primaryFile = selectedFiles[0] || null;
  const effectiveCategory =
    category || (primaryFile ? inferCategoryFromFilename(primaryFile.name) : 'traffic');

  useEffect(() => {
    if (!isImage || selectedFiles.length === 0) {
      setPreviewItems([]);
      return undefined;
    }
    const items = selectedFiles.map((file) => ({
      key: fileKey(file),
      name: file.name,
      sizeMb: (file.size / (1024 * 1024)).toFixed(2),
      url: URL.createObjectURL(file),
    }));
    setPreviewItems(items);
    return () => {
      items.forEach((item) => URL.revokeObjectURL(item.url));
    };
  }, [selectedFiles, isImage]);

  const handleModeChange = (nextType) => {
    if (nextType === mediaType) return;
    setMediaType(nextType);
    setSelectedFiles([]);
    if (inputRef.current) inputRef.current.value = '';
  };

  const handleFilesPick = (fileList) => {
    const incoming = Array.from(fileList || []);
    if (incoming.length === 0) return;

    if (!isImage) {
      setSelectedFiles([incoming[0]]);
      return;
    }

    setSelectedFiles((prev) => {
      const seen = new Set(prev.map(fileKey));
      const next = [...prev];
      for (const f of incoming) {
        const key = fileKey(f);
        if (!seen.has(key)) {
          seen.add(key);
          next.push(f);
        }
      }
      return next;
    });
  };

  const handleRemoveFile = (keyToRemove) => {
    setSelectedFiles((prev) => prev.filter((f) => fileKey(f) !== keyToRemove));
    if (inputRef.current) inputRef.current.value = '';
  };

  const handleClearAll = () => {
    setSelectedFiles([]);
    if (inputRef.current) inputRef.current.value = '';
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    handleFilesPick(e.dataTransfer.files);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (selectedFiles.length === 0 || uploading || disabled) return;
    const payload = isImage ? selectedFiles : selectedFiles[0];
    const ok = await onUpload(payload, category, {
      mediaType,
      autoProcess,
      totalSpaces,
      resolvedCategory: effectiveCategory,
    });
    if (ok) {
      handleClearAll();
    }
  };

  const totalSizeMb = (
    selectedFiles.reduce((sum, f) => sum + f.size, 0) /
    (1024 * 1024)
  ).toFixed(2);

  return (
    <form onSubmit={handleSubmit} className="card">
      <div className="card-header" style={{ alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h2 className="card-title">
            {isImage ? 'Upload Traffic Images' : 'Upload Campus Video'}
          </h2>
          <p className="card-subtitle">
            {isImage ? (
              <>
                Select one or multiple JPG, JPEG, or PNG samples for{' '}
                <code className="mono">
                  {selectedFiles.length <= 1 ? 'POST /images/upload' : 'POST /images/upload-batch'}
                </code>
              </>
            ) : (
              <>
                Upload phone-recorded MP4 footage to{' '}
                <code className="mono">POST /videos/upload</code>
              </>
            )}
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
          <div className="pill-tabs">
            <button
              type="button"
              className={`pill-tab ${!isImage ? 'active' : ''}`}
              onClick={() => handleModeChange('video')}
            >
              Video (MP4)
            </button>
            <button
              type="button"
              className={`pill-tab ${isImage ? 'active' : ''}`}
              onClick={() => handleModeChange('image')}
            >
              Images (JPG/PNG)
            </button>
          </div>

          {!compact && (
            <span className="badge badge-engine">
              {isImage ? 'Multi-upload • Max 10 MB each' : '1080p MP4 recommended'}
            </span>
          )}
        </div>
      </div>

      <div
        className={`dropzone ${dragging ? 'dragging' : ''}`}
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
      >
        <input
          ref={inputRef}
          type="file"
          multiple={isImage}
          accept={isImage ? '.jpg,.jpeg,.png,image/jpeg,image/png' : 'video/mp4,video/*'}
          style={{ display: 'none' }}
          onChange={(e) => handleFilesPick(e.target.files)}
        />

        <div className="dropzone-icon">
          {selectedFiles.length > 0 ? (
            isImage ? <ImageIcon size={22} /> : <FileVideo size={22} />
          ) : (
            <UploadCloud size={22} />
          )}
        </div>

        {selectedFiles.length > 0 ? (
          <div>
            <div style={{ fontWeight: 600, fontSize: 14 }}>
              {isImage
                ? `${selectedFiles.length} image sample${selectedFiles.length > 1 ? 's' : ''} selected`
                : primaryFile.name}
            </div>
            <div style={{ fontSize: 12.5, color: '#64748b', marginTop: 4 }}>
              {totalSizeMb} MB total • Click or drop more to{' '}
              {isImage ? 'add samples' : 'replace'}
            </div>
          </div>
        ) : (
          <div>
            <div style={{ fontWeight: 600, fontSize: 14 }}>
              {isImage
                ? 'Drop multiple JPG, JPEG, or PNG snapshots here, or click to browse'
                : 'Drop a traffic or parking video here, or click to browse'}
            </div>
            <div style={{ fontSize: 12.5, color: '#64748b', marginTop: 4 }}>
              {isImage
                ? 'Select multiple road/gate image samples at once (max 10 MB each)'
                : 'Landscape MP4 (1–3 min) captured from a fixed vantage point'}
            </div>
          </div>
        )}
      </div>

      {isImage && previewItems.length > 0 && (
        <div style={{ marginTop: 12 }}>
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              marginBottom: 8,
            }}
          >
            <span style={{ fontSize: 12, fontWeight: 600, color: '#475569' }}>
              Queued Image Samples ({previewItems.length})
            </span>
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={handleClearAll}
            >
              Clear all
            </button>
          </div>
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fill, minmax(110px, 1fr))',
              gap: 10,
            }}
          >
            {previewItems.map((item) => (
              <div
                key={item.key}
                style={{
                  position: 'relative',
                  border: '1px solid #e2e8f0',
                  borderRadius: 8,
                  padding: 6,
                  background: '#f8fafc',
                }}
              >
                <button
                  type="button"
                  title="Remove sample"
                  onClick={() => handleRemoveFile(item.key)}
                  style={{
                    position: 'absolute',
                    top: 4,
                    right: 4,
                    width: 20,
                    height: 20,
                    borderRadius: '50%',
                    border: 'none',
                    background: 'rgba(15, 23, 42, 0.75)',
                    color: '#fff',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    cursor: 'pointer',
                  }}
                >
                  <X size={12} />
                </button>
                <img
                  src={item.url}
                  alt={item.name}
                  style={{
                    width: '100%',
                    height: 68,
                    objectFit: 'cover',
                    borderRadius: 6,
                    display: 'block',
                  }}
                />
                <div
                  title={item.name}
                  style={{
                    fontSize: 11,
                    fontWeight: 600,
                    marginTop: 5,
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                  }}
                >
                  {item.name}
                </div>
                <div style={{ fontSize: 10.5, color: '#64748b' }}>
                  {item.sizeMb} MB
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div
        style={{
          display: 'grid',
          gridTemplateColumns:
            !isImage && effectiveCategory === 'parking' ? '1fr 130px auto' : '1fr auto',
          gap: 12,
          marginTop: 14,
          alignItems: 'end',
        }}
      >
        <div>
          <label
            style={{
              display: 'block',
              fontSize: 12,
              fontWeight: 600,
              color: '#475569',
              marginBottom: 5,
            }}
          >
            {isImage ? 'Image Category (applies to batch)' : 'Video Category'}
          </label>
          <select
            className="select"
            style={{ width: '100%' }}
            value={category}
            onChange={(e) => setCategory(e.target.value)}
          >
            <option value="">
              Auto-detect from filename (
              {primaryFile ? `→ ${effectiveCategory}` : 'parking → Parking, else Traffic'})
            </option>
            <option value="traffic">Traffic (Vehicle Detection &amp; Congestion)</option>
            <option value="parking">Parking (Lot Snapshot)</option>
          </select>
        </div>

        {!isImage && effectiveCategory === 'parking' && (
          <div>
            <label
              style={{
                display: 'block',
                fontSize: 12,
                fontWeight: 600,
                color: '#475569',
                marginBottom: 5,
              }}
            >
              Parking Spaces
            </label>
            <input
              type="number"
              min={1}
              max={200}
              className="input"
              style={{ width: '100%' }}
              value={totalSpaces}
              onChange={(e) => setTotalSpaces(Math.max(1, Number(e.target.value) || 1))}
            />
          </div>
        )}

        <button
          type="submit"
          className="btn btn-primary"
          disabled={selectedFiles.length === 0 || uploading || disabled}
          style={{ height: 36 }}
        >
          {uploading ? (
            <>
              <Loader2 size={15} className="spin" />
              Uploading...
            </>
          ) : (
            <>
              <UploadCloud size={15} />
              {isImage
                ? `Upload ${selectedFiles.length > 1 ? `${selectedFiles.length} Images` : 'Image'}`
                : 'Upload Video'}
            </>
          )}
        </button>
      </div>

      <label
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: 8,
          marginTop: 12,
          fontSize: 12.5,
          color: '#475569',
          cursor: 'pointer',
        }}
      >
        <input
          type="checkbox"
          checked={autoProcess}
          onChange={(e) => setAutoProcess(e.target.checked)}
        />
        <Sparkles size={13} color="#2563eb" />
        {isImage
          ? 'Automatically run vehicle detection on all uploaded samples'
          : 'Automatically run AI analysis immediately after upload'}
      </label>
    </form>
  );
}
