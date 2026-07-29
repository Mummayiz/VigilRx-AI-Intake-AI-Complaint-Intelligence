import { useCallback, useEffect, useState } from 'react';
import { useDispatch } from 'react-redux';
import { complaintApi } from '../../api/client';
import { loadRecord } from '../../store/slices/complaintSlice';
import { pushToast } from '../../store/slices/uiSlice';

/**
 * Live Records module - lists saved complaints from the database and lets the
 * reviewer reopen any record back into the Intake workspace.
 */
export default function RecordsView({ onOpen }) {
  const dispatch = useDispatch();
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const { data } = await complaintApi.list({ limit: 100 });
      setRecords(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const openRecord = (rec) => {
    dispatch(loadRecord(rec));
    dispatch(
      pushToast({ type: 'success', message: `Loaded complaint ${rec.id.slice(0, 8)}…` })
    );
    onOpen?.();
  };

  const fmtDate = (iso) => {
    try {
      return new Date(iso).toLocaleString(undefined, {
        day: '2-digit', month: 'short', year: 'numeric',
        hour: '2-digit', minute: '2-digit',
      });
    } catch {
      return iso;
    }
  };

  return (
    <div className="records">
      <div className="records-head">
        <div>
          <h2 className="records-title">📁 Saved Complaint Records</h2>
          <p className="records-sub">
            {loading ? 'Loading…' : `${records.length} record${records.length === 1 ? '' : 's'} in the database`}
          </p>
        </div>
        <button className="btn btn-ghost" onClick={load} disabled={loading}>
          {loading ? <span className="spinner dark" /> : '↻'} Refresh
        </button>
      </div>

      {error && (
        <div className="records-error">
          ⚠️ Couldn’t load records: {error}
        </div>
      )}

      {!loading && !error && records.length === 0 && (
        <div className="empty-state" style={{ marginTop: 20 }}>
          <div className="icon">🗃️</div>
          <div>No saved complaints yet.</div>
          <div style={{ fontSize: 12, marginTop: 4 }}>
            Extract a complaint in the Intake module and click <b>Save Complaint</b>.
          </div>
        </div>
      )}

      <div className="records-grid">
        {records.map((r) => {
          const level = r.risk_assessment?.risk_level;
          return (
            <button key={r.id} className="record-card" onClick={() => openRecord(r)}>
              <div className="record-card-top">
                <span className="record-product">
                  {r.product_name || 'Unspecified product'}
                </span>
                {level && <span className={`badge ${level}`}>{level}</span>}
              </div>
              <div className="record-customer">
                {r.customer_name || 'Unknown customer'}
                {r.complaint_source ? ` · ${r.complaint_source}` : ''}
              </div>
              {r.complaint_type && (
                <div className="record-type">{r.complaint_type}</div>
              )}
              <div className="record-meta">
                <span className="record-batch">
                  {r.batch_number ? `Batch ${r.batch_number}` : 'No batch #'}
                </span>
                <span className="record-date">{fmtDate(r.created_at)}</span>
              </div>
              <span className="record-open">Open record →</span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
