import { useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { editDocumentNL } from '../../store/slices/complaintSlice';
import { pushToast, toggleExtractedText } from '../../store/slices/uiSlice';

/**
 * Collapsible viewer for the extracted document text, with an inline
 * natural-language document editor ("remove shipping details", etc.).
 */
export default function ExtractedText() {
  const dispatch = useDispatch();
  const { extractedText, form, status } = useSelector((s) => s.complaint);
  const show = useSelector((s) => s.ui.showExtractedText);
  const sessionId = useSelector((s) => s.ui.sessionId);
  const [instruction, setInstruction] = useState('');

  if (!extractedText) return null;

  const applyEdit = async () => {
    if (!instruction.trim()) return;
    const res = await dispatch(
      editDocumentNL({
        instruction: instruction.trim(),
        documentText: extractedText,
        current: form,
        sessionId,
      })
    );
    if (editDocumentNL.fulfilled.match(res)) {
      dispatch(
        pushToast({ type: 'success', message: 'Document updated & fields re-derived.' })
      );
      setInstruction('');
    } else {
      dispatch(
        pushToast({ type: 'error', title: 'Edit failed', message: res.payload })
      );
    }
  };

  return (
    <div className="extracted">
      <div className="extracted-head">
        <span>📄 Extracted Text ({extractedText.length.toLocaleString()} chars)</span>
        <button
          className="btn btn-subtle"
          style={{ padding: '4px 10px', fontSize: 12 }}
          onClick={() => dispatch(toggleExtractedText())}
        >
          {show ? 'Hide' : 'Show'}
        </button>
      </div>
      {show && (
        <>
          <div className="extracted-body">{extractedText}</div>
          <div style={{ padding: '10px 14px', borderTop: '1px solid var(--slate-200)' }}>
            <div
              style={{
                fontSize: 11,
                fontWeight: 700,
                color: 'var(--slate-500)',
                textTransform: 'uppercase',
                marginBottom: 6,
              }}
            >
              ✎ Edit document (natural language)
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              <input
                value={instruction}
                onChange={(e) => setInstruction(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && applyEdit()}
                placeholder='e.g. "Remove shipping details" or "Correct the batch number"'
                style={{
                  flex: 1,
                  padding: '8px 10px',
                  border: '1px solid var(--slate-300)',
                  borderRadius: 8,
                  outline: 'none',
                }}
              />
              <button
                className="btn btn-primary"
                style={{ padding: '8px 14px' }}
                onClick={applyEdit}
                disabled={status.editingDocument || !instruction.trim()}
              >
                {status.editingDocument ? <span className="spinner" /> : 'Apply'}
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
