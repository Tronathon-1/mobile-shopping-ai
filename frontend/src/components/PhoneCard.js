// Components
import React from "react";

const PhoneCard = ({ phone }) => (
  <div className="phone-card">
    <div className="phone-header">
      <div className="phone-name">
        {phone.brand} {phone.model}
      </div>
      <div className="phone-price">₹{phone.price.toLocaleString()}</div>
    </div>
    <div className="phone-specs">
      <div className="spec-item">
        <span>RAM:</span>
        <span>{phone.ram}</span>
      </div>
      <div className="spec-item">
        <span>Storage:</span>
        <span>{phone.storage}</span>
      </div>
      <div className="spec-item">
        <span>Camera:</span>
        <span>{phone.camera}</span>
      </div>
      <div className="spec-item">
        <span>Battery:</span>
        <span>{phone.battery}</span>
      </div>
      <div className="spec-item">
        <span>Display:</span>
        <span>{phone.display}</span>
      </div>
      <div className="spec-item">
        <span>Rating:</span>
        <span>⭐ {phone.rating}/5</span>
      </div>
    </div>
    <div className="phone-features">Features: {phone.features.join(", ")}</div>
  </div>
);

export default PhoneCard;
