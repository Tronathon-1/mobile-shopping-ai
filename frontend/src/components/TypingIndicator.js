import React from "react";

const TypingIndicator = () => (
  <div className="message bot">
    <div className="message-avatar">🤖</div>
    <div className="message-content">
      <div className="typing-indicator">
        Thinking
        <div className="typing-dots">
          <div className="typing-dot"></div>
          <div className="typing-dot"></div>
          <div className="typing-dot"></div>
        </div>
      </div>
    </div>
  </div>
);

export default TypingIndicator;
