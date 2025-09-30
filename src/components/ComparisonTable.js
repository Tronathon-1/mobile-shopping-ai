import React from "react";

const ComparisonTable = ({ phones }) => (
  <div className="comparison-table">
    <table>
      <thead>
        <tr>
          <th>Specification</th>
          {phones.map((phone) => (
            <th key={phone.id}>
              {phone.brand} {phone.model}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        <tr>
          <td>
            <strong>Price</strong>
          </td>
          {phones.map((phone) => (
            <td key={phone.id} className="price-cell">
              ₹{phone.price.toLocaleString()}
            </td>
          ))}
        </tr>
        <tr>
          <td>RAM</td>
          {phones.map((phone) => (
            <td key={phone.id}>{phone.ram}</td>
          ))}
        </tr>
        <tr>
          <td>Storage</td>
          {phones.map((phone) => (
            <td key={phone.id}>{phone.storage}</td>
          ))}
        </tr>
        <tr>
          <td>Camera</td>
          {phones.map((phone) => (
            <td key={phone.id}>{phone.camera}</td>
          ))}
        </tr>
        <tr>
          <td>Battery</td>
          {phones.map((phone) => (
            <td key={phone.id}>{phone.battery}</td>
          ))}
        </tr>
        <tr>
          <td>Display</td>
          {phones.map((phone) => (
            <td key={phone.id}>{phone.display}</td>
          ))}
        </tr>
        <tr>
          <td>Processor</td>
          {phones.map((phone) => (
            <td key={phone.id}>{phone.processor}</td>
          ))}
        </tr>
        <tr>
          <td>Rating</td>
          {phones.map((phone) => (
            <td key={phone.id}>⭐ {phone.rating}/5</td>
          ))}
        </tr>
      </tbody>
    </table>
  </div>
);

export default ComparisonTable;
