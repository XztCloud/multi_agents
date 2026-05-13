import React, { useState } from 'react';
import SkillCard from './SkillCard';
import SkillCreate from './SkillCreate';

interface Skill {
  id: string;
  name: string;
  description: string;
}

const SkillManagement: React.FC = () => {
  const [skills, setSkills] = useState<Skill[]>([
    {
      id: '1',
      name: 'Weather Skill',
      description: 'Get current weather information',
    },
    {
      id: '2',
      name: 'Calculator',
      description: 'Perform mathematical calculations',
    },
    {
      id: '3',
      name: 'Translator',
      description: 'Translate text between languages',
    },
  ]);

  const [showCreateForm, setShowCreateForm] = useState(false);
  const [selectedSkill, setSelectedSkill] = useState<Skill | null>(null);

  const handleCreateSkill = () => {
    setShowCreateForm(true);
  };

  const handleSkillClick = (skillId: string) => {
    const skill = skills.find(s => s.id === skillId);
    if (skill) {
      setSelectedSkill(skill);
    }
  };

  const handleCreate = (newSkill: any) => {
    const skill: Skill = {
      id: (skills.length + 1).toString(),
      name: newSkill.name,
      description: newSkill.description,
    };
    setSkills([...skills, skill]);
  };

  return (
    <div className="h-full flex flex-col">
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-lg font-medium text-white">Skill Management</h3>
        <button 
          className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-md text-white font-medium transition-colors"
          onClick={handleCreateSkill}
        >
          Create New Skill
        </button>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 flex-1 overflow-y-auto">
        {skills.map((skill) => (
          <SkillCard
            key={skill.id}
            id={skill.id}
            name={skill.name}
            description={skill.description}
            onClick={() => handleSkillClick(skill.id)}
          />
        ))}
      </div>

      <SkillCreate 
        isOpen={showCreateForm}
        onClose={() => setShowCreateForm(false)}
        onCreate={handleCreate}
      />

      {/* Skill Detail Modal */}
      {selectedSkill && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4 animate-fade-in">
          <div className="bg-[#1a1a1a] border border-gray-800 rounded-lg w-full max-w-md max-h-[90vh] flex flex-col animate-slide-up">
            <div className="p-4 border-b border-gray-800 flex justify-between items-center">
              <div className="flex items-center gap-2">
                <h2 className="text-xl font-semibold text-white">Skill Details</h2>
              </div>
              <button 
                className="p-2 rounded-md hover:bg-gray-800 transition-colors text-gray-300"
                onClick={() => setSelectedSkill(null)}
                aria-label="Close"
              >
                &times;
              </button>
            </div>
            <div className="flex-1 p-6 overflow-y-auto">
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-400 mb-1">Name</label>
                  <div className="text-white">{selectedSkill.name}</div>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-400 mb-1">Description</label>
                  <div className="text-gray-300">{selectedSkill.description}</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default SkillManagement;