import React, { useState } from 'react';
import { X } from 'lucide-react';
import AgentManagement from './AgentManagement';
import SkillManagement from './SkillManagement';

interface Agent {
  id: string;
  name: string;
  description: string;
  avatar?: string;
  model: string;
  temperature: number;
  contextLength: number;
  summarizationTrigger: string;
  summarizationKeep: string;
  skills: string[];
}

interface SettingsPanelProps {
  isOpen: boolean;
  onClose: () => void;
  onAgentSelect?: (agent: Agent) => void;
}

type ActiveTab = 'agent' | 'skill';

const SettingsPanel: React.FC<SettingsPanelProps> = ({ isOpen, onClose, onAgentSelect }) => {
  const [activeTab, setActiveTab] = useState<ActiveTab>('agent');

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4 animate-fade-in">
      <div className="bg-[#1a1a1a] border border-gray-800 rounded-lg w-full max-w-4xl max-h-[90vh] flex flex-col animate-slide-up">
        <div className="p-4 border-b border-gray-800 flex justify-between items-center">
          <h2 className="text-xl font-semibold text-white">Settings</h2>
          <button 
            className="p-2 rounded-md hover:bg-gray-800 transition-colors text-gray-300"
            onClick={onClose}
            aria-label="Close settings"
          >
            <X size={18} />
          </button>
        </div>
        <div className="flex flex-1 overflow-hidden">
          {/* Sidebar Navigation */}
          <div className="w-64 border-r border-gray-800 bg-[#0f0f0f] p-4">
            <nav className="space-y-2">
              <button 
                className={`w-full text-left p-3 rounded-md transition-colors ${activeTab === 'agent' ? 'bg-blue-600/20 text-blue-400 font-medium' : 'hover:bg-gray-800 text-gray-300'}`}
                onClick={() => setActiveTab('agent')}
              >
                Agent Management
              </button>
              <button 
                className={`w-full text-left p-3 rounded-md transition-colors ${activeTab === 'skill' ? 'bg-blue-600/20 text-blue-400 font-medium' : 'hover:bg-gray-800 text-gray-300'}`}
                onClick={() => setActiveTab('skill')}
              >
                Skill Management
              </button>
            </nav>
          </div>
          {/* Content Area */}
          <div className="flex-1 p-6 overflow-y-auto">
            {activeTab === 'agent' ? <AgentManagement onAgentSelect={onAgentSelect} /> : <SkillManagement />}
          </div>
        </div>
      </div>
    </div>
  );
};

export default SettingsPanel;