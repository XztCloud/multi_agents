import React from 'react';

interface SkillCardProps {
  id: string;
  name: string;
  description: string;
  onClick: () => void;
}

const SkillCard: React.FC<SkillCardProps> = ({ name, description, onClick }) => {
  return (
    <div 
      className="bg-[#2a2a2a] border border-gray-700 rounded-lg p-4 hover:border-blue-500/50 transition-colors cursor-pointer"
      onClick={onClick}
    >
      <div className="flex items-center gap-4 mb-3">
        <div className="w-12 h-12 rounded-full bg-gray-700 flex items-center justify-center">
          <span className="text-xl font-bold">S</span>
        </div>
        <div>
          <h4 className="font-medium text-white">{name}</h4>
          <p className="text-sm text-gray-400">{description}</p>
        </div>
      </div>
    </div>
  );
};

export default SkillCard;