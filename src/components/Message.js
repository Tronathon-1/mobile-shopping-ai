import React from "react";
import PhoneCard from "./PhoneCard";
import ComparisonTable from "./ComparisonTable";

const Message = ({ message, isUser }) => (
  <div className={`message ${isUser ? "user" : "bot"}`}>
    <div className="message-avatar">{isUser ? "U" : "🤖"}</div>
    <div className="message-content">
      <div className="message-text">{message.text}</div>
      {message.type === "phones" && message.phones && (
        <div className="phone-cards">
          {message.phones.map((phone) => (
            <PhoneCard key={phone.id} phone={phone} />
          ))}
        </div>
      )}
      {message.type === "comparison" && message.phones && (
        <ComparisonTable phones={message.phones} />
      )}
    </div>
  </div>
);

export default Message;
