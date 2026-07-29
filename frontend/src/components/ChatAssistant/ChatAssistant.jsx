import { useEffect, useRef, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import Message from './Message';
import DocumentUpload from './DocumentUpload';
import ExtractedText from './ExtractedText';
import {
  editComplaintNL,
  extractComplaint,
} from '../../store/slices/complaintSlice';
import { addMessage, sendChatMessage } from '../../store/slices/chatSlice';
import { pushToast } from '../../store/slices/uiSlice';
import {
  CHAT_SUGGESTIONS,
  EDIT_SUGGESTIONS,
  SAMPLE_COMPLAINTS,
} from '../../utils/constants';

const MODES = [
  { key: 'describe', label: '📝 Describe / Paste', placeholder: 'Describe the complaint, or paste an email / text…' },
  { key: 'edit', label: '✎ Edit Complaint', placeholder: 'e.g. "Change severity to High" or "Customer name should be Apollo Hospital"' },
  { key: 'chat', label: '💬 Ask AI', placeholder: 'Ask about this complaint…' },
];

/**
 * The AI Complaint Intake Assistant - the primary feature.
 * Three input modes drive different backend flows over one shared conversation.
 */
export default function ChatAssistant() {
  const dispatch = useDispatch();
  const [mode, setMode] = useState('describe');
  const [input, setInput] = useState('');
  const scrollRef = useRef(null);

  const { messages, thinking } = useSelector((s) => s.chat);
  const { form, riskAssessment, status } = useSelector((s) => s.complaint);
  const sessionId = useSelector((s) => s.ui.sessionId);

  const busy =
    thinking || status.extracting || status.editing || status.editingDocument;

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' });
  }, [messages, thinking]);

  const submit = async () => {
    const text = input.trim();
    if (!text || busy) return;
    setInput('');
    dispatch(addMessage({ role: 'user', content: text }));

    if (mode === 'describe') {
      const res = await dispatch(
        extractComplaint({ text, sessionId, existing: hasData(form) ? form : null })
      );
      if (extractComplaint.fulfilled.match(res)) {
        dispatch(
          addMessage({
            role: 'assistant',
            content: res.payload.assistant_message || 'Complaint form populated.',
          })
        );
      } else {
        dispatch(addMessage({ role: 'assistant', content: `⚠️ ${res.payload}`, type: 'error' }));
      }
    } else if (mode === 'edit') {
      const res = await dispatch(
        editComplaintNL({ instruction: text, current: form, sessionId })
      );
      if (editComplaintNL.fulfilled.match(res)) {
        dispatch(addMessage({ role: 'assistant', content: res.payload.assistant_message }));
        dispatch(pushToast({ type: 'success', message: 'Complaint updated.' }));
      } else {
        dispatch(addMessage({ role: 'assistant', content: `⚠️ ${res.payload}`, type: 'error' }));
      }
    } else {
      dispatch(
        sendChatMessage({
          message: text,
          complaint: form,
          risk: riskAssessment,
          history: messages,
          sessionId,
        })
      );
    }
  };

  const onKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  };

  const suggestions = mode === 'edit' ? EDIT_SUGGESTIONS : mode === 'chat' ? CHAT_SUGGESTIONS : [];
  const activeMode = MODES.find((m) => m.key === mode);

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <h2>🤖 AI Complaint Intake Assistant</h2>
          <div className="subtitle">Reasoning-based extraction · never keyword matching</div>
        </div>
        <span className="status-pill">
          <span className="dot" /> Online
        </span>
      </div>

      <div className="chat">
        <div className="chat-messages" ref={scrollRef}>
          {messages.map((m) => (
            <Message key={m.id} message={m} />
          ))}
          {busy && (
            <div className="msg assistant">
              <div className="msg-avatar">AI</div>
              <div className="msg-bubble">
                <div className="thinking">
                  <span />
                  <span />
                  <span />
                </div>
              </div>
            </div>
          )}
        </div>

        <div className="chat-input-area">
          <DocumentUpload />
          <ExtractedText />

          <div className="chat-tabs" style={{ marginTop: 12 }}>
            {MODES.map((m) => (
              <button
                key={m.key}
                className={`chat-tab ${mode === m.key ? 'active' : ''}`}
                onClick={() => setMode(m.key)}
              >
                {m.label}
              </button>
            ))}
          </div>

          <div className="chat-input">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={onKeyDown}
              placeholder={activeMode.placeholder}
              rows={2}
            />
            <button className="chat-send" onClick={submit} disabled={busy || !input.trim()}>
              {busy ? <span className="spinner" /> : '➤'}
            </button>
          </div>

          {mode === 'describe' && (
            <div className="chat-toolbar">
              <span
                style={{
                  fontSize: 11,
                  fontWeight: 700,
                  color: 'var(--slate-400)',
                  alignSelf: 'center',
                  textTransform: 'uppercase',
                  letterSpacing: '0.04em',
                }}
              >
                Try a sample:
              </span>
              {SAMPLE_COMPLAINTS.map((s) => (
                <button
                  key={s.label}
                  className="chip"
                  onClick={() => setInput(s.text)}
                  disabled={busy}
                >
                  {s.label}
                </button>
              ))}
            </div>
          )}

          {suggestions.length > 0 && (
            <div className="chat-toolbar">
              {suggestions.map((s) => (
                <button key={s} className="chip" onClick={() => setInput(s)}>
                  {s}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

const hasData = (obj) => Object.values(obj || {}).some((v) => v);
