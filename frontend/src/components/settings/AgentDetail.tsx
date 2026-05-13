import React, { useState } from 'react';
import { Save, ArrowLeft } from 'lucide-react';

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

interface AgentDetailProps {
  agent: Agent;
  skills: { id: string; name: string }[];
  isOpen: boolean;
  onClose: () => void;
  onSave: (agent: Agent) => void;
}

const AgentDetail: React.FC<AgentDetailProps> = ({ agent, skills, isOpen, onClose, onSave }) => {
  const [isEditing, setIsEditing] = useState(false);
  const [editedAgent, setEditedAgent] = useState<Agent>(agent);

  if (!isOpen) return null;

  const handleSave = () => {
    onSave(editedAgent);
    setIsEditing(false);
  };

  const handleCancel = () => {
    setEditedAgent(agent);
    setIsEditing(false);
  };

  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4 animate-fade-in">
      <div className="bg-[#1a1a1a] border border-gray-800 rounded-lg w-full max-w-4xl max-h-[90vh] flex flex-col animate-slide-up">
        <div className="p-4 border-b border-gray-800 flex justify-between items-center">
          <div className="flex items-center gap-2">
            <button 
              className="p-2 rounded-md hover:bg-gray-800 transition-colors text-gray-300"
              onClick={onClose}
              aria-label="Back"
            >
              <ArrowLeft size={18} />
            </button>
            <h2 className="text-xl font-semibold text-white">Agent Details</h2>
          </div>
          <div className="flex gap-2">
            {isEditing ? (
              <>
                <button 
                  className="px-3 py-1 bg-gray-700 hover:bg-gray-600 rounded-md text-white text-sm transition-colors"
                  onClick={handleCancel}
                >
                  Cancel
                </button>
                <button 
                  className="px-3 py-1 bg-blue-600 hover:bg-blue-700 rounded-md text-white text-sm transition-colors flex items-center gap-1"
                  onClick={handleSave}
                >
                  <Save size={14} />
                  Save
                </button>
              </>
            ) : (
              <button 
                className="px-3 py-1 bg-blue-600 hover:bg-blue-700 rounded-md text-white text-sm transition-colors"
                onClick={() => setIsEditing(true)}
              >
                Edit
              </button>
            )}
          </div>
        </div>
        <div className="flex-1 p-6 overflow-y-auto">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Basic Information */}
            <div>
              <h3 className="text-lg font-medium text-white mb-4">Basic Information</h3>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-400 mb-1">Name</label>
                  {isEditing ? (
                    <input
                      type="text"
                      className="w-full bg-[#2a2a2a] border border-gray-700 rounded-md py-2 px-4 focus:outline-none focus:ring-1 focus:ring-blue-500 text-white"
                      value={editedAgent.name}
                      onChange={(e) => setEditedAgent({ ...editedAgent, name: e.target.value })}
                      maxLength={128}
                    />
                  ) : (
                    <div className="text-white">{editedAgent.name}</div>
                  )}
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-400 mb-1">Description</label>
                  {isEditing ? (
                    <textarea
                      className="w-full bg-[#2a2a2a] border border-gray-700 rounded-md py-2 px-4 focus:outline-none focus:ring-1 focus:ring-blue-500 text-white"
                      value={editedAgent.description}
                      onChange={(e) => setEditedAgent({ ...editedAgent, description: e.target.value })}
                      maxLength={512}
                      rows={3}
                    />
                  ) : (
                    <div className="text-gray-300">{editedAgent.description}</div>
                  )}
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-400 mb-1">Avatar</label>
                  <div className="flex items-center gap-4">
                    <div className="w-16 h-16 rounded-full bg-gray-700 flex items-center justify-center">
                      {editedAgent.avatar ? (
                        <img 
                          src={editedAgent.avatar} 
                          alt={editedAgent.name} 
                          className="w-full h-full rounded-full object-cover"
                        />
                      ) : (
                        <span className="text-2xl font-bold">{editedAgent.name.charAt(0).toUpperCase()}</span>
                      )}
                    </div>
                    {isEditing && (
                      <button className="px-3 py-1 bg-gray-700 hover:bg-gray-600 rounded-md text-white text-sm transition-colors">
                        Change Avatar
                      </button>
                    )}
                  </div>
                </div>
              </div>
            </div>

            {/* Model Configuration */}
            <div>
              <h3 className="text-lg font-medium text-white mb-4">Model Configuration</h3>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-400 mb-1">Model</label>
                  {isEditing ? (
                    <select
                      className="w-full bg-[#2a2a2a] border border-gray-700 rounded-md py-2 px-4 focus:outline-none focus:ring-1 focus:ring-blue-500 text-white"
                      value={editedAgent.model}
                      onChange={(e) => setEditedAgent({ ...editedAgent, model: e.target.value })}
                    >
                      <option value="gpt-4">GPT-4</option>
                      <option value="gpt-3.5-turbo">GPT-3.5 Turbo</option>
                      <option value="claude-3">Claude 3</option>
                    </select>
                  ) : (
                    <div className="text-white">{editedAgent.model}</div>
                  )}
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-400 mb-1">Temperature: {editedAgent.temperature.toFixed(2)}</label>
                  {isEditing && (
                    <input
                      type="range"
                      min="0"
                      max="1"
                      step="0.01"
                      className="w-full"
                      value={editedAgent.temperature}
                      onChange={(e) => setEditedAgent({ ...editedAgent, temperature: parseFloat(e.target.value) })}
                    />
                  )}
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-400 mb-1">Context Length</label>
                  {isEditing ? (
                    <input
                      type="number"
                      className="w-full bg-[#2a2a2a] border border-gray-700 rounded-md py-2 px-4 focus:outline-none focus:ring-1 focus:ring-blue-500 text-white"
                      value={editedAgent.contextLength}
                      onChange={(e) => setEditedAgent({ ...editedAgent, contextLength: parseInt(e.target.value) || 0 })}
                      min="1"
                    />
                  ) : (
                    <div className="text-white">{editedAgent.contextLength}</div>
                  )}
                </div>
              </div>
            </div>

            {/* Summarization Configuration */}
            <div>
              <h3 className="text-lg font-medium text-white mb-4">Summarization Configuration</h3>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-400 mb-1">Trigger</label>
                  {isEditing ? (
                    <select
                      className="w-full bg-[#2a2a2a] border border-gray-700 rounded-md py-2 px-4 focus:outline-none focus:ring-1 focus:ring-blue-500 text-white"
                      value={editedAgent.summarizationTrigger}
                      onChange={(e) => setEditedAgent({ ...editedAgent, summarizationTrigger: e.target.value })}
                    >
                      <option value="auto">Auto</option>
                      <option value="manual">Manual</option>
                      <option value="never">Never</option>
                    </select>
                  ) : (
                    <div className="text-white">{editedAgent.summarizationTrigger}</div>
                  )}
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-400 mb-1">Keep Strategy</label>
                  {isEditing ? (
                    <select
                      className="w-full bg-[#2a2a2a] border border-gray-700 rounded-md py-2 px-4 focus:outline-none focus:ring-1 focus:ring-blue-500 text-white"
                      value={editedAgent.summarizationKeep}
                      onChange={(e) => setEditedAgent({ ...editedAgent, summarizationKeep: e.target.value })}
                    >
                      <option value="all">Keep All</option>
                      <option value="summary">Keep Only Summary</option>
                      <option value="latest">Keep Latest Messages</option>
                    </select>
                  ) : (
                    <div className="text-white">{editedAgent.summarizationKeep}</div>
                  )}
                </div>
              </div>
            </div>

            {/* Skills */}
            <div>
              <h3 className="text-lg font-medium text-white mb-4">Skills</h3>
              {isEditing ? (
                <div className="space-y-2">
                  {skills.map((skill) => (
                    <div key={skill.id} className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        id={`skill-${skill.id}`}
                        checked={editedAgent.skills.includes(skill.id)}
                        onChange={(e) => {
                          if (e.target.checked) {
                            setEditedAgent({ ...editedAgent, skills: [...editedAgent.skills, skill.id] });
                          } else {
                            setEditedAgent({ ...editedAgent, skills: editedAgent.skills.filter(id => id !== skill.id) });
                          }
                        }}
                      />
                      <label htmlFor={`skill-${skill.id}`} className="text-gray-300">{skill.name}</label>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="space-y-2">
                  {editedAgent.skills.length > 0 ? (
                    editedAgent.skills.map((skillId) => {
                      const skill = skills.find(s => s.id === skillId);
                      return skill ? (
                        <div key={skillId} className="text-gray-300">{skill.name}</div>
                      ) : null;
                    })
                  ) : (
                    <div className="text-gray-500">No skills assigned</div>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AgentDetail;