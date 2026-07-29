import { useDispatch, useSelector } from 'react-redux';
import Field from './Field';
import RiskAssessment from '../RiskAssessment/RiskAssessment';
import {
  generateRisk,
  resetForm,
  saveComplaint,
} from '../../store/slices/complaintSlice';
import { clearChat } from '../../store/slices/chatSlice';
import { pushToast, resetUpload } from '../../store/slices/uiSlice';
import {
  COMPLAINT_SOURCES,
  COMPLAINT_TYPES,
  PRIORITY_LEVELS,
  SEVERITY_LEVELS,
} from '../../utils/constants';

function SectionTitle({ num, children }) {
  return (
    <div className="form-section-title">
      <span className="num">{num}</span>
      {children}
    </div>
  );
}

export default function ComplaintForm() {
  const dispatch = useDispatch();
  const {
    form,
    understanding,
    changedFields,
    missingFields,
    riskAssessment,
    extractedText,
    sourceDocumentName,
    validationNotes,
    status,
  } = useSelector((s) => s.complaint);
  const sessionId = useSelector((s) => s.ui.sessionId);

  const handleRisk = async () => {
    const res = await dispatch(generateRisk({ complaint: form, sessionId }));
    if (generateRisk.fulfilled.match(res)) {
      dispatch(pushToast({ type: 'success', message: 'Risk assessment generated.' }));
    } else {
      dispatch(
        pushToast({ type: 'error', title: 'Assessment failed', message: res.payload })
      );
    }
  };

  const isChanged = (f) => changedFields.includes(f);
  const isMissing = (f) => missingFields.includes(f);

  const handleSave = async () => {
    if (!form.description && !form.product_name) {
      dispatch(
        pushToast({
          type: 'warning',
          title: 'Nothing to save',
          message: 'Extract or enter a complaint before saving.',
        })
      );
      return;
    }
    const res = await dispatch(
      saveComplaint({
        complaint: form,
        risk: riskAssessment,
        extractedText,
        sourceDocumentName,
        sessionId,
      })
    );
    if (saveComplaint.fulfilled.match(res)) {
      dispatch(
        pushToast({
          type: 'success',
          title: 'Complaint saved',
          message: `Reference ID: ${res.payload.id.slice(0, 8)}…`,
        })
      );
    } else {
      dispatch(
        pushToast({
          type: 'error',
          title: 'Save failed',
          message: res.payload || 'Could not save complaint.',
        })
      );
    }
  };

  const handleReset = () => {
    dispatch(resetForm());
    dispatch(resetUpload());
    dispatch(clearChat());
    dispatch(pushToast({ type: 'info', message: 'Form reset.' }));
  };

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <h2>📋 Log Customer Complaint</h2>
          <div className="subtitle">AI-populated · review &amp; edit before saving</div>
        </div>
        {validationNotes.length > 0 && (
          <span className="badge Medium">{validationNotes.length} data check(s)</span>
        )}
      </div>

      <div className="panel-body">
        {understanding && (
          <div className="understanding">
            <div className="u-title">🧠 AI Understanding</div>
            {understanding}
          </div>
        )}

        {/* 1. Customer Details */}
        <div className="form-section">
          <SectionTitle num="1">Customer Details</SectionTitle>
          <div className="form-grid">
            <Field
              name="complaint_source"
              label="Complaint Source"
              value={form.complaint_source}
              options={COMPLAINT_SOURCES}
              changed={isChanged('complaint_source')}
              missing={isMissing('complaint_source')}
            />
            <Field
              name="customer_name"
              label="Customer Name"
              value={form.customer_name}
              changed={isChanged('customer_name')}
              missing={isMissing('customer_name')}
              placeholder="e.g. Apollo Hospital"
            />
          </div>
        </div>

        {/* 2. Product & Batch Identification */}
        <div className="form-section">
          <SectionTitle num="2">Product &amp; Batch Identification</SectionTitle>
          <div className="form-grid">
            <Field
              name="product_name"
              label="Product Name"
              value={form.product_name}
              changed={isChanged('product_name')}
              missing={isMissing('product_name')}
            />
            <Field
              name="product_strength"
              label="Product Strength / Variant"
              value={form.product_strength}
              changed={isChanged('product_strength')}
              missing={isMissing('product_strength')}
              placeholder="e.g. 500 mg"
            />
            <Field
              name="batch_number"
              label="Batch Number"
              value={form.batch_number}
              changed={isChanged('batch_number')}
              missing={isMissing('batch_number')}
            />
            <Field
              name="quantity_affected"
              label="Quantity Affected"
              value={form.quantity_affected}
              changed={isChanged('quantity_affected')}
              missing={isMissing('quantity_affected')}
            />
            <Field
              name="manufacturing_date"
              label="Manufacturing Date"
              type="date"
              value={form.manufacturing_date}
              changed={isChanged('manufacturing_date')}
              missing={isMissing('manufacturing_date')}
            />
            <Field
              name="expiry_date"
              label="Expiry Date"
              type="date"
              value={form.expiry_date}
              changed={isChanged('expiry_date')}
              missing={isMissing('expiry_date')}
            />
          </div>
        </div>

        {/* 3. Complaint Details */}
        <div className="form-section">
          <SectionTitle num="3">Complaint Details</SectionTitle>
          <div className="form-grid">
            <Field
              name="complaint_type"
              label="Complaint Type"
              value={form.complaint_type}
              options={COMPLAINT_TYPES}
              changed={isChanged('complaint_type')}
              missing={isMissing('complaint_type')}
            />
            <Field
              name="complaint_date"
              label="Complaint Date"
              type="date"
              value={form.complaint_date}
              changed={isChanged('complaint_date')}
              missing={isMissing('complaint_date')}
            />
            <Field
              name="description"
              label="Detailed Complaint Description"
              type="textarea"
              value={form.description}
              changed={isChanged('description')}
              missing={isMissing('description')}
              full
              placeholder="Describe the complaint in detail…"
            />
          </div>
        </div>

        {/* 4. Initial Assessment */}
        <div className="form-section">
          <SectionTitle num="4">Initial Assessment</SectionTitle>
          <div className="form-grid">
            <Field
              name="initial_severity"
              label="Initial Severity"
              value={form.initial_severity}
              options={SEVERITY_LEVELS}
              changed={isChanged('initial_severity')}
              missing={isMissing('initial_severity')}
            />
            <Field
              name="priority"
              label="Priority"
              value={form.priority}
              options={PRIORITY_LEVELS}
              changed={isChanged('priority')}
              missing={isMissing('priority')}
            />
          </div>
        </div>

        {validationNotes.length > 0 && (
          <div className="notes">
            <div className="notes-title">⚠ AI data-consistency checks</div>
            <ul>
              {validationNotes.map((n, i) => (
                <li key={i}>{n}</li>
              ))}
            </ul>
          </div>
        )}

        {/* AI Risk Assessment */}
        <div className="section-divider">AI Risk Assessment</div>
        {riskAssessment ? (
          <RiskAssessment risk={riskAssessment} />
        ) : (
          <div className="empty-state">
            <div className="icon">🛡️</div>
            <div>No risk assessment yet.</div>
            <div style={{ fontSize: 12, marginTop: 4 }}>
              Extract a complaint or generate one below.
            </div>
          </div>
        )}
        <button
          className="btn btn-subtle"
          style={{ width: '100%', marginTop: 12 }}
          onClick={handleRisk}
          disabled={status.assessing || !form.description}
        >
          {status.assessing ? (
            <span className="spinner dark" />
          ) : riskAssessment ? (
            '🔄 Regenerate Risk Assessment'
          ) : (
            '⚡ Generate Risk Assessment'
          )}
        </button>
      </div>

      <div className="form-actions">
        <button
          className="btn btn-primary"
          onClick={handleSave}
          disabled={status.saving}
        >
          {status.saving ? <span className="spinner" /> : '💾'} Save Complaint
        </button>
        <button className="btn btn-ghost" onClick={handleReset}>
          ↺ Reset Form
        </button>
      </div>
    </div>
  );
}
