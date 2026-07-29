import { createAsyncThunk, createSlice, nanoid } from '@reduxjs/toolkit';
import { complaintApi } from '../../api/client';

/**
 * Contextual AI chat. Messages carry the current complaint + risk assessment as
 * context so the assistant can answer questions like "why is this high risk?".
 */
export const sendChatMessage = createAsyncThunk(
  'chat/send',
  async ({ message, complaint, risk, history, sessionId }, { rejectWithValue }) => {
    try {
      const { data } = await complaintApi.chat({
        message,
        complaint,
        risk_assessment: risk,
        history: history.map(({ role, content }) => ({ role, content })),
        session_id: sessionId,
      });
      return data.reply;
    } catch (err) {
      return rejectWithValue(err.message);
    }
  }
);

const initialState = {
  messages: [
    {
      id: 'welcome',
      role: 'assistant',
      content:
        "Hi — I'm your AI Complaint Intake Assistant. Describe a complaint in plain language, paste an email, or upload a document (PDF, DOCX, TXT). I'll extract the details, populate the form, and assess the risk.",
      type: 'system',
    },
  ],
  sending: false,
  thinking: false,
  error: null,
};

const chatSlice = createSlice({
  name: 'chat',
  initialState,
  reducers: {
    addMessage: {
      reducer(state, action) {
        state.messages.push(action.payload);
      },
      prepare({ role, content, type = 'chat' }) {
        return { payload: { id: nanoid(), role, content, type } };
      },
    },
    setThinking(state, action) {
      state.thinking = action.payload;
    },
    clearChat(state) {
      state.messages = initialState.messages;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendChatMessage.pending, (s) => {
        s.sending = true;
        s.thinking = true;
        s.error = null;
      })
      .addCase(sendChatMessage.fulfilled, (s, a) => {
        s.sending = false;
        s.thinking = false;
        s.messages.push({
          id: nanoid(),
          role: 'assistant',
          content: a.payload,
          type: 'chat',
        });
      })
      .addCase(sendChatMessage.rejected, (s, a) => {
        s.sending = false;
        s.thinking = false;
        s.error = a.payload || a.error.message;
        s.messages.push({
          id: nanoid(),
          role: 'assistant',
          content: `⚠️ ${a.payload || 'Something went wrong.'}`,
          type: 'error',
        });
      });
  },
});

export const { addMessage, setThinking, clearChat } = chatSlice.actions;
export default chatSlice.reducer;
