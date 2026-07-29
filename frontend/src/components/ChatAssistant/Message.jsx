/**
 * Renders a single chat message. Applies lightweight markdown for **bold** and
 * preserves line breaks (the bubble uses white-space: pre-wrap).
 */
function renderContent(text) {
  const parts = String(text).split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, i) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return <strong key={i}>{part.slice(2, -2)}</strong>;
    }
    return <span key={i}>{part}</span>;
  });
}

export default function Message({ message }) {
  const isUser = message.role === 'user';
  return (
    <div className={`msg ${isUser ? 'user' : 'assistant'}`}>
      <div className="msg-avatar">{isUser ? 'You' : 'AI'}</div>
      <div className={`msg-bubble ${message.type === 'error' ? 'error' : ''}`}>
        {renderContent(message.content)}
      </div>
    </div>
  );
}
