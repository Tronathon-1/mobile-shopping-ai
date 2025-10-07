import React, { useState, useEffect, useRef } from "react";
import "./App.css";
import TypingIndicator from "./components/TypingIndicator";
import Message from "./components/Message";
import ErrorMessage from "./components/ErrorMessage";
// Configuration
const API_BASE_URL = "http://localhost:8000";

// Main App Component
function App() {
  const [messages, setMessages] = useState([
    {
      id: 1,
      text: "Hi! I'm your mobile shopping assistant. I can help you find the perfect phone based on your budget, preferences, and needs. Try asking me something like:\n\n• 'Best camera phone under ₹30,000?'\n• 'Compare Pixel 8a vs OnePlus 12R'\n• 'Gaming phone with good battery life'",
      type: "text",
      isUser: false,
      timestamp: new Date(),
    },
  ]);

  const [inputValue, setInputValue] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [sessionId] = useState(
    () => `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
  );

  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const sendMessage = async (message) => {
    if (!message.trim() || isLoading) return;

    const userMessage = {
      id: Date.now(),
      text: message,
      type: "text",
      isUser: true,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInputValue("");
    setIsLoading(true);
    setError(null);

    try {
      const response = await fetch(`${API_BASE_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          message: message,
          session_id: sessionId,
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();

      const botMessage = {
        id: Date.now() + 1,
        text: data.text,
        type: data.type,
        phones: data.phones,
        isUser: false,
        timestamp: new Date(),
      };

      setMessages((prev) => [...prev, botMessage]);
    } catch (error) {
      console.error("Error sending message:", error);
      setError(
        "Failed to send message. Please check if the backend is running on http://localhost:8000"
      );

      // Add error message to chat
      const errorMessage = {
        id: Date.now() + 1,
        text: "Sorry, I'm having trouble connecting to the server. Please make sure the backend is running and try again.",
        type: "text",
        isUser: false,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSendMessage = () => {
    sendMessage(inputValue);
  };

  const handleQuickAction = (action) => {
    sendMessage(action);
  };

  const handleKeyPress = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const clearConversation = async () => {
    try {
      await fetch(`${API_BASE_URL}/conversation/${sessionId}`, {
        method: "DELETE",
      });

      setMessages([
        {
          id: 1,
          text: "Conversation cleared! How can I help you find the perfect mobile phone?",
          type: "text",
          isUser: false,
          timestamp: new Date(),
        },
      ]);
    } catch (error) {
      console.error("Error clearing conversation:", error);
    }
  };

  const quickActions = [
    "Best phone under ₹25k",
    "Compare top 3 phones",
    "Gaming phones",
    "Best camera phones",
    "iPhone alternatives",
    "Explain AMOLED vs LCD",
  ];

  return (
    <div className="app">
      <div className="header">
        <h1>📱 Mobile Shopping Assistant</h1>
        <p>Find your perfect phone with AI-powered recommendations</p>
        <div className="header-actions">
          <button onClick={clearConversation} className="clear-btn">
            Clear Conversation
          </button>
        </div>
      </div>

      {error && (
        <ErrorMessage message={error} onDismiss={() => setError(null)} />
      )}

      <div className="chat-container">
        <div className="chat-messages">
          {messages.map((message) => (
            <Message
              key={message.id}
              message={message}
              isUser={message.isUser}
            />
          ))}
          {isLoading && <TypingIndicator />}
          <div ref={messagesEndRef} />
        </div>

        <div className="chat-input">
          <div className="input-container">
            <textarea
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Ask me about phones... e.g., 'Best phone under ₹30k'"
              disabled={isLoading}
              rows={1}
              className="chat-textarea"
            />
            <button
              onClick={handleSendMessage}
              disabled={!inputValue.trim() || isLoading}
              className="send-button"
            >
              {isLoading ? "..." : "Send"}
            </button>
          </div>
          <div className="quick-actions">
            {quickActions.map((action, index) => (
              <button
                key={index}
                onClick={() => handleQuickAction(action)}
                disabled={isLoading}
                className="quick-action"
              >
                {action}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
