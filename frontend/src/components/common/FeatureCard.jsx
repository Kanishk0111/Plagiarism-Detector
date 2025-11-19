import React from "react";

export default function FeatureCard({ title, desc, icon, onClick }) {
  return (
    <div
      onClick={onClick}
      className="
        cursor-pointer 
        p-6 
        rounded-xl 
        shadow-md 
        bg-white 
        hover:shadow-xl 
        hover:scale-105 
        transition-all 
        duration-200 
        border border-gray-200
      "
    >
      <div className="text-4xl mb-4">{icon}</div>

      <h3 className="text-xl font-semibold text-gray-800 mb-2">
        {title}
      </h3>

      <p className="text-gray-600 text-sm">{desc}</p>
    </div>
  );
}
