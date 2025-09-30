import React from "react";

const ErrorMessage = ({ message, onDismiss }) => (
  <div className="error-message">
    <span>{message}</span>
    <button onClick={onDismiss} className="error-dismiss">
      ×
    </button>
  </div>
);

export default ErrorMessage;
