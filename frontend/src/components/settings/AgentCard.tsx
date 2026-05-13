import React from 'react';

interface AgentCardProps {
  id: string;
  name: string;
  description: string;
  avatar?: string;
  onViewDetails: () => void;
  onSelectAgent: () => void;
}

const AgentCard: React.FC<AgentCardProps> = ({ name, description, avatar, onViewDetails, onSelectAgent }) => {
  return (
    <div className="bg-[#2a2a2a] border border-gray-700 rounded-lg p-4 hover:border-blue-500/50 transition-colors">
      <div className="flex items-center gap-4 mb-3">
        <div className="w-12 h-12 rounded-full bg-gray-700 flex items-center justify-center">
          {avatar ? (
            <img 
              src={avatar} 
              alt={name} 
              className="w-full h-full rounded-full object-cover"
            />
          ) : (
            <span className="text-xl font-bold">{name.charAt(0).toUpperCase()}</span>
          )}
        </div>
        <div>
          <h4 className="font-medium text-white">{name}</h4>
          <p className="text-sm text-gray-400">{description}</p>
        </div>
      </div>
      <div className="flex gap-3 mt-4">
        <button 
          className="flex-1 px-4 py-2 bg-[#2d2d2d] hover:bg-[#3a3a3a] rounded-lg text-gray-300 text-sm font-medium transition-all duration-300 hover:shadow-lg hover:shadow-gray-800/20 border border-gray-700 hover:border-gray-600"
          onClick={onViewDetails}
        >
          查看详情
        </button>
        <button 
          className="flex-1 px-4 py-2 bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 rounded-lg text-white text-sm font-medium transition-all duration-300 hover:shadow-lg hover:shadow-blue-600/30 border border-blue-500/30 hover:border-blue-500/50"
          onClick={onSelectAgent}
        >
          使用
        </button>
      </div>
    </div>
  );
};

export default AgentCard;