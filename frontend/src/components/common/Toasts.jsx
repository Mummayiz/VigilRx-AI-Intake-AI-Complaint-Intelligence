import { useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { dismissToast } from '../../store/slices/uiSlice';

const ICONS = { success: '✓', error: '✕', warning: '⚠', info: 'ℹ' };

function Toast({ toast }) {
  const dispatch = useDispatch();

  useEffect(() => {
    const t = setTimeout(() => dispatch(dismissToast(toast.id)), 4500);
    return () => clearTimeout(t);
  }, [dispatch, toast.id]);

  return (
    <div className={`toast ${toast.type}`} role="status">
      <span className="toast-icon">{ICONS[toast.type] || ICONS.info}</span>
      <div>
        {toast.title && <div className="toast-title">{toast.title}</div>}
        <div className="toast-msg">{toast.message}</div>
      </div>
      <button
        className="toast-close"
        onClick={() => dispatch(dismissToast(toast.id))}
        aria-label="Dismiss"
      >
        ×
      </button>
    </div>
  );
}

export default function Toasts() {
  const toasts = useSelector((s) => s.ui.toasts);
  if (!toasts.length) return null;
  return (
    <div className="toasts">
      {toasts.map((t) => (
        <Toast key={t.id} toast={t} />
      ))}
    </div>
  );
}
