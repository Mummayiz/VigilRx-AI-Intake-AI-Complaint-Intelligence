import { useRef, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { complaintApi } from '../../api/client';
import {
  extractComplaint,
  setExtractedText,
  setSourceDocumentName,
} from '../../store/slices/complaintSlice';
import { addMessage } from '../../store/slices/chatSlice';
import { pushToast, resetUpload, setUpload } from '../../store/slices/uiSlice';

/**
 * Drag-and-drop / click upload for PDF, DOCX, TXT and email files.
 * Streams progress through three stages: uploading → extracting → analyzing.
 */
export default function DocumentUpload() {
  const dispatch = useDispatch();
  const inputRef = useRef(null);
  const [dragging, setDragging] = useState(false);
  const upload = useSelector((s) => s.ui.upload);
  const sessionId = useSelector((s) => s.ui.sessionId);
  const existing = useSelector((s) => s.complaint.form);

  const handleFile = async (file) => {
    if (!file) return;
    dispatch(
      setUpload({ active: true, progress: 0, filename: file.name, stage: 'uploading' })
    );
    dispatch(
      addMessage({ role: 'user', content: `📎 Uploaded document: ${file.name}` })
    );

    try {
      // 1. Upload + server-side text extraction
      const { data } = await complaintApi.uploadDocument(file, (e) => {
        if (e.total) {
          const pct = Math.round((e.loaded / e.total) * 60); // cap upload at 60%
          dispatch(setUpload({ progress: pct, stage: 'uploading' }));
        }
      });
      dispatch(setUpload({ progress: 70, stage: 'extracting' }));
      dispatch(setExtractedText(data.extracted_text));
      dispatch(setSourceDocumentName(data.filename));

      // 2. Run the AI intake workflow over the extracted text
      dispatch(setUpload({ progress: 85, stage: 'analyzing' }));
      const res = await dispatch(
        extractComplaint({
          text: data.extracted_text,
          sessionId,
          sourceDocumentName: data.filename,
          existing: hasData(existing) ? existing : null,
        })
      );

      dispatch(setUpload({ progress: 100, stage: 'done' }));
      if (extractComplaint.fulfilled.match(res)) {
        dispatch(
          addMessage({
            role: 'assistant',
            content:
              res.payload.assistant_message ||
              'Document analysed and complaint form populated.',
          })
        );
        dispatch(
          pushToast({
            type: 'success',
            title: 'Document processed',
            message: `${data.char_count.toLocaleString()} characters extracted.`,
          })
        );
      } else {
        throw new Error(res.payload || 'Analysis failed.');
      }
    } catch (err) {
      dispatch(
        pushToast({ type: 'error', title: 'Upload failed', message: err.message })
      );
      dispatch(
        addMessage({ role: 'assistant', content: `⚠️ ${err.message}`, type: 'error' })
      );
    } finally {
      setTimeout(() => dispatch(resetUpload()), 900);
    }
  };

  const onDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    handleFile(e.dataTransfer.files?.[0]);
  };

  const stageLabel = {
    uploading: 'Uploading document…',
    extracting: 'Extracting text…',
    analyzing: 'AI analysing complaint…',
    done: 'Complete',
  };

  if (upload.active) {
    return (
      <div className="progress">
        <div className="progress-label">
          <span>{stageLabel[upload.stage] || 'Processing…'}</span>
          <span>{upload.progress}%</span>
        </div>
        <div className="progress-track">
          <div className="progress-bar" style={{ width: `${upload.progress}%` }} />
        </div>
      </div>
    );
  }

  return (
    <div
      className={`upload-card ${dragging ? 'dragging' : ''}`}
      onClick={() => inputRef.current?.click()}
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={onDrop}
    >
      <div className="upload-icon">📄</div>
      <div>
        <strong>Upload a document</strong> or drag &amp; drop
      </div>
      <div className="hint">PDF · DOCX · TXT · EML — no OCR required</div>
      <input
        ref={inputRef}
        type="file"
        accept=".pdf,.docx,.txt,.eml,.msg"
        hidden
        onChange={(e) => handleFile(e.target.files?.[0])}
      />
    </div>
  );
}

const hasData = (obj) => Object.values(obj || {}).some((v) => v);
