import { createSlice, nanoid } from '@reduxjs/toolkit';

/**
 * Cross-cutting UI state: toast notifications, document-upload progress and the
 * per-browser session id used to group conversation history on the backend.
 */
const initialState = {
  sessionId: nanoid(),
  toasts: [],
  upload: {
    active: false,
    progress: 0,
    filename: '',
    stage: '', // 'uploading' | 'extracting' | 'analyzing' | 'done'
  },
  showExtractedText: false,
};

const uiSlice = createSlice({
  name: 'ui',
  initialState,
  reducers: {
    pushToast: {
      reducer(state, action) {
        state.toasts.push(action.payload);
      },
      prepare({ type = 'info', message, title }) {
        return { payload: { id: nanoid(), type, message, title } };
      },
    },
    dismissToast(state, action) {
      state.toasts = state.toasts.filter((t) => t.id !== action.payload);
    },
    setUpload(state, action) {
      state.upload = { ...state.upload, ...action.payload };
    },
    resetUpload(state) {
      state.upload = initialState.upload;
    },
    toggleExtractedText(state, action) {
      state.showExtractedText =
        action.payload ?? !state.showExtractedText;
    },
  },
});

export const {
  pushToast,
  dismissToast,
  setUpload,
  resetUpload,
  toggleExtractedText,
} = uiSlice.actions;
export default uiSlice.reducer;
