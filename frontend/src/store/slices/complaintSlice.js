import { createAsyncThunk, createSlice } from '@reduxjs/toolkit';
import { complaintApi } from '../../api/client';

/** Canonical empty form shape - mirrors backend ComplaintData. */
export const EMPTY_COMPLAINT = {
  complaint_source: '',
  customer_name: '',
  product_name: '',
  product_strength: '',
  batch_number: '',
  manufacturing_date: '',
  expiry_date: '',
  quantity_affected: '',
  complaint_type: '',
  complaint_date: '',
  description: '',
  initial_severity: '',
  priority: '',
};

// Convert backend nulls to '' so controlled inputs stay controlled.
const normalise = (data) => {
  const out = { ...EMPTY_COMPLAINT };
  Object.keys(EMPTY_COMPLAINT).forEach((k) => {
    out[k] = data?.[k] ?? '';
  });
  return out;
};

// --------------------------------------------------------------------------- //
// Async thunks
// --------------------------------------------------------------------------- //
export const extractComplaint = createAsyncThunk(
  'complaint/extract',
  async ({ text, sessionId, sourceDocumentName, existing }, { rejectWithValue }) => {
    try {
      const { data } = await complaintApi.extract({
        text,
        session_id: sessionId,
        source_document_name: sourceDocumentName,
        existing_complaint: existing || null,
      });
      return data;
    } catch (err) {
      return rejectWithValue(err.message);
    }
  }
);

export const editComplaintNL = createAsyncThunk(
  'complaint/editNL',
  async ({ instruction, current, sessionId }, { rejectWithValue }) => {
    try {
      const { data } = await complaintApi.editComplaint({
        instruction,
        current_complaint: current,
        session_id: sessionId,
      });
      return data;
    } catch (err) {
      return rejectWithValue(err.message);
    }
  }
);

export const editDocumentNL = createAsyncThunk(
  'complaint/editDocument',
  async ({ instruction, documentText, current, sessionId }, { rejectWithValue }) => {
    try {
      const { data } = await complaintApi.editDocument({
        instruction,
        document_text: documentText,
        current_complaint: current,
        session_id: sessionId,
      });
      return data;
    } catch (err) {
      return rejectWithValue(err.message);
    }
  }
);

export const generateRisk = createAsyncThunk(
  'complaint/risk',
  async ({ complaint, sessionId }, { rejectWithValue }) => {
    try {
      const { data } = await complaintApi.riskAssessment({
        complaint,
        session_id: sessionId,
      });
      return data;
    } catch (err) {
      return rejectWithValue(err.message);
    }
  }
);

export const saveComplaint = createAsyncThunk(
  'complaint/save',
  async ({ complaint, risk, extractedText, sourceDocumentName, sessionId }, { rejectWithValue }) => {
    try {
      const { data } = await complaintApi.save({
        complaint,
        risk_assessment: risk,
        extracted_text: extractedText,
        source_document_name: sourceDocumentName,
        session_id: sessionId,
      });
      return data;
    } catch (err) {
      return rejectWithValue(err.message);
    }
  }
);

// --------------------------------------------------------------------------- //
// Slice
// --------------------------------------------------------------------------- //
const initialState = {
  form: { ...EMPTY_COMPLAINT },
  understanding: '',
  missingFields: [],
  validationNotes: [],
  changedFields: [],
  riskAssessment: null,
  extractedText: '',
  sourceDocumentName: '',
  savedId: null,
  status: {
    extracting: false,
    editing: false,
    editingDocument: false,
    assessing: false,
    saving: false,
  },
  error: null,
};

const complaintSlice = createSlice({
  name: 'complaint',
  initialState,
  reducers: {
    updateField(state, action) {
      const { field, value } = action.payload;
      state.form[field] = value;
    },
    setForm(state, action) {
      state.form = normalise(action.payload);
    },
    setExtractedText(state, action) {
      state.extractedText = action.payload;
    },
    setSourceDocumentName(state, action) {
      state.sourceDocumentName = action.payload;
    },
    resetForm() {
      return { ...initialState, form: { ...EMPTY_COMPLAINT } };
    },
    loadRecord(state, action) {
      const rec = action.payload;
      state.form = normalise(rec);
      state.riskAssessment = rec.risk_assessment || null;
      state.sourceDocumentName = rec.source_document_name || '';
      state.understanding = '';
      state.missingFields = [];
      state.validationNotes = [];
      state.extractedText = rec.extracted_text || '';
      state.changedFields = Object.keys(EMPTY_COMPLAINT).filter((k) => state.form[k]);
    },
    clearHighlights(state) {
      state.changedFields = [];
    },
    clearError(state) {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      // Extract
      .addCase(extractComplaint.pending, (s) => {
        s.status.extracting = true;
        s.error = null;
      })
      .addCase(extractComplaint.fulfilled, (s, a) => {
        s.status.extracting = false;
        s.form = normalise(a.payload.complaint);
        s.understanding = a.payload.understanding || '';
        s.missingFields = a.payload.missing_fields || [];
        s.validationNotes = a.payload.validation_notes || [];
        s.riskAssessment = a.payload.risk_assessment || null;
        if (a.payload.extracted_text) s.extractedText = a.payload.extracted_text;
        s.changedFields = Object.keys(EMPTY_COMPLAINT).filter(
          (k) => s.form[k]
        );
      })
      .addCase(extractComplaint.rejected, (s, a) => {
        s.status.extracting = false;
        s.error = a.payload || a.error.message;
      })
      // Edit complaint
      .addCase(editComplaintNL.pending, (s) => {
        s.status.editing = true;
        s.error = null;
      })
      .addCase(editComplaintNL.fulfilled, (s, a) => {
        s.status.editing = false;
        s.form = normalise(a.payload.complaint);
        s.changedFields = a.payload.changed_fields || [];
      })
      .addCase(editComplaintNL.rejected, (s, a) => {
        s.status.editing = false;
        s.error = a.payload || a.error.message;
      })
      // Edit document
      .addCase(editDocumentNL.pending, (s) => {
        s.status.editingDocument = true;
        s.error = null;
      })
      .addCase(editDocumentNL.fulfilled, (s, a) => {
        s.status.editingDocument = false;
        s.extractedText = a.payload.document_text;
        if (a.payload.complaint) {
          const before = s.form;
          s.form = normalise(a.payload.complaint);
          s.changedFields = Object.keys(EMPTY_COMPLAINT).filter(
            (k) => before[k] !== s.form[k]
          );
        }
      })
      .addCase(editDocumentNL.rejected, (s, a) => {
        s.status.editingDocument = false;
        s.error = a.payload || a.error.message;
      })
      // Risk
      .addCase(generateRisk.pending, (s) => {
        s.status.assessing = true;
        s.error = null;
      })
      .addCase(generateRisk.fulfilled, (s, a) => {
        s.status.assessing = false;
        s.riskAssessment = a.payload;
      })
      .addCase(generateRisk.rejected, (s, a) => {
        s.status.assessing = false;
        s.error = a.payload || a.error.message;
      })
      // Save
      .addCase(saveComplaint.pending, (s) => {
        s.status.saving = true;
        s.error = null;
      })
      .addCase(saveComplaint.fulfilled, (s, a) => {
        s.status.saving = false;
        s.savedId = a.payload.id;
      })
      .addCase(saveComplaint.rejected, (s, a) => {
        s.status.saving = false;
        s.error = a.payload || a.error.message;
      });
  },
});

export const {
  updateField,
  setForm,
  setExtractedText,
  setSourceDocumentName,
  resetForm,
  loadRecord,
  clearHighlights,
  clearError,
} = complaintSlice.actions;

export default complaintSlice.reducer;
