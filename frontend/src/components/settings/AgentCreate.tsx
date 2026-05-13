import React, { useState } from 'react';
import { Save, ArrowLeft } from 'lucide-react';

interface Skill {
  id: string;
  name: string;
}

interface AgentCreateProps {
  skills: Skill[];
  isOpen: boolean;
  onClose: () => void;
  onCreate: (agent: any) => void;
}

const AgentCreate: React.FC<AgentCreateProps> = ({ skills, isOpen, onClose, onCreate }) => {
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    avatar: '',
    model: 'gpt-3.5-turbo',
    temperature: 0.7,
    contextLength: 4096,
    summarizationTrigger: 'auto',
    summarizationKeep: 'all',
    skills: [] as string[],
  });

  const [errors, setErrors] = useState<Record<string, string>>({});
  const [avatarPreview, setAvatarPreview] = useState<string>('');

  if (!isOpen) return null;

  const validateForm = () => {
    const newErrors: Record<string, string> = {};

    if (!formData.name.trim()) {
      newErrors.name = 'Name is required';
    } else if (formData.name.length > 128) {
      newErrors.name = 'Name must be less than 128 characters';
    }

    if (formData.description.length > 512) {
      newErrors.description = 'Description must be less than 512 characters';
    }

    if (formData.contextLength <= 0) {
      newErrors.contextLength = 'Context length must be a positive integer';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = () => {
    if (validateForm()) {
      onCreate(formData);
      onClose();
    }
  };

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      // 简单验证文件类型
      const validTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp'];
      if (validTypes.includes(file.type)) {
        const reader = new FileReader();
        reader.onload = (event) => {
          const result = event.target?.result as string;
          setAvatarPreview(result);
          setFormData({ ...formData, avatar: result });
        };
        reader.readAsDataURL(file);
      }
    }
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
            <h2 className="text-xl font-semibold text-white">Create New Agent</h2>
          </div>
          <button 
            className="px-3 py-1 bg-blue-600 hover:bg-blue-700 rounded-md text-white text-sm transition-colors flex items-center gap-1"
            onClick={handleSubmit}
          >
            <Save size={14} />
            Create
          </button>
        </div>
        <div className="flex-1 p-6 overflow-y-auto">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Basic Information */}
            <div>
              <h3 className="text-lg font-medium text-white mb-4">Basic Information</h3>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-400 mb-1">Name *</label>
                  <input
                    type="text"
                    className={`w-full bg-[#2a2a2a] border ${errors.name ? 'border-red-500' : 'border-gray-700'} rounded-md py-2 px-4 focus:outline-none focus:ring-1 focus:ring-blue-500 text-white`}
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    maxLength={128}
                  />
                  {errors.name && <p className="text-red-500 text-xs mt-1">{errors.name}</p>}
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-400 mb-1">Description</label>
                  <textarea
                    className={`w-full bg-[#2a2a2a] border ${errors.description ? 'border-red-500' : 'border-gray-700'} rounded-md py-2 px-4 focus:outline-none focus:ring-1 focus:ring-blue-500 text-white`}
                    value={formData.description}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    maxLength={512}
                    rows={3}
                  />
                  {errors.description && <p className="text-red-500 text-xs mt-1">{errors.description}</p>}
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-400 mb-1">Avatar</label>
                  <div className="flex items-center gap-4">
                    <div className="w-16 h-16 rounded-full bg-gray-700 flex items-center justify-center">
                      {avatarPreview ? (
                        <img 
                          src={avatarPreview} 
                          alt="Preview" 
                          className="w-full h-full rounded-full object-cover"
                        />
                      ) : (
                        <span className="text-2xl font-bold">A</span>
                      )}
                    </div>
                    <input
                      type="file"
                      accept="image/*"
                      onChange={handleFileUpload}
                      className="text-gray-300 text-sm"
                    />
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
                  <select
                    className="w-full bg-[#2a2a2a] border border-gray-700 rounded-md py-2 px-4 focus:outline-none focus:ring-1 focus:ring-blue-500 text-white"
                    value={formData.model}
                    onChange={(e) => setFormData({ ...formData, model: e.target.value })}
                  >
                    <option value="gpt-4">GPT-4</option>
                    <option value="gpt-3.5-turbo">GPT-3.5 Turbo</option>
                    <option value="claude-3">Claude 3</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-400 mb-1">Temperature: {formData.temperature.toFixed(2)}</label>
                  <input
                    type="range"
                    min="0"
                    max="1"
                    step="0.01"
                    className="w-full"
                    value={formData.temperature}
                    onChange={(e) => setFormData({ ...formData, temperature: parseFloat(e.target.value) })}
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-400 mb-1">Context Length</label>
                  <input
                    type="number"
                    className={`w-full bg-[#2a2a2a] border ${errors.contextLength ? 'border-red-500' : 'border-gray-700'} rounded-md py-2 px-4 focus:outline-none focus:ring-1 focus:ring-blue-500 text-white`}
                    value={formData.contextLength}
                    onChange={(e) => setFormData({ ...formData, contextLength: parseInt(e.target.value) || 0 })}
                    min="1"
                  />
                  {errors.contextLength && <p className="text-red-500 text-xs mt-1">{errors.contextLength}</p>}
                </div>
              </div>
            </div>

            {/* Summarization Configuration */}
            <div>
              <h3 className="text-lg font-medium text-white mb-4">Summarization Configuration</h3>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-400 mb-1">Trigger</label>
                  <select
                    className="w-full bg-[#2a2a2a] border border-gray-700 rounded-md py-2 px-4 focus:outline-none focus:ring-1 focus:ring-blue-500 text-white"
                    value={formData.summarizationTrigger}
                    onChange={(e) => setFormData({ ...formData, summarizationTrigger: e.target.value })}
                  >
                    <option value="auto">Auto</option>
                    <option value="manual">Manual</option>
                    <option value="never">Never</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-400 mb-1">Keep Strategy</label>
                  <select
                    className="w-full bg-[#2a2a2a] border border-gray-700 rounded-md py-2 px-4 focus:outline-none focus:ring-1 focus:ring-blue-500 text-white"
                    value={formData.summarizationKeep}
                    onChange={(e) => setFormData({ ...formData, summarizationKeep: e.target.value })}
                  >
                    <option value="all">Keep All</option>
                    <option value="summary">Keep Only Summary</option>
                    <option value="latest">Keep Latest Messages</option>
                  </select>
                </div>
              </div>
            </div>

            {/* Skills */}
            <div>
              <h3 className="text-lg font-medium text-white mb-4">Skills</h3>
              <div className="space-y-2">
                {skills.length > 0 ? (
                  skills.map((skill) => (
                    <div key={skill.id} className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        id={`skill-${skill.id}`}
                        checked={formData.skills.includes(skill.id)}
                        onChange={(e) => {
                          if (e.target.checked) {
                            setFormData({ ...formData, skills: [...formData.skills, skill.id] });
                          } else {
                            setFormData({ ...formData, skills: formData.skills.filter(id => id !== skill.id) });
                          }
                        }}
                      />
                      <label htmlFor={`skill-${skill.id}`} className="text-gray-300">{skill.name}</label>
                    </div>
                  ))
                ) : (
                  <div className="text-gray-500">No skills available</div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AgentCreate;