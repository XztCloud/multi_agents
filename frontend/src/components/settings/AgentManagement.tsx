import React, { useState } from 'react';
import AgentCard from './AgentCard';
import AgentCreate from './AgentCreate';
import AgentDetail from './AgentDetail';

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

interface Skill {
  id: string;
  name: string;
}

interface AgentManagementProps {
  onAgentSelect?: (agent: Agent) => void;
}

const AgentManagement: React.FC<AgentManagementProps> = ({ onAgentSelect }) => {
  const [agents, setAgents] = useState<Agent[]>([
    {
      id: '1',
      name: 'Default Agent',
      description: 'General purpose AI assistant',
      model: 'gpt-3.5-turbo',
      temperature: 0.7,
      contextLength: 4096,
      summarizationTrigger: 'auto',
      summarizationKeep: 'all',
      skills: [],
    },
    {
      id: '2',
      name: 'Creative Writer',
      description: 'Specialized in creative writing tasks',
      model: 'gpt-4',
      temperature: 0.9,
      contextLength: 8192,
      summarizationTrigger: 'manual',
      summarizationKeep: 'summary',
      skills: ['1'],
    },
    {
      id: '3',
      name: 'Technical Expert',
      description: 'Technical knowledge and problem-solving',
      model: 'claude-3',
      temperature: 0.5,
      contextLength: 16384,
      summarizationTrigger: 'auto',
      summarizationKeep: 'latest',
      skills: ['2'],
    },
  ]);

  const [skills] = useState<Skill[]>([
    { id: '1', name: 'Weather Skill' },
    { id: '2', name: 'Calculator' },
    { id: '3', name: 'Translator' },
  ]);

  const [showCreateForm, setShowCreateForm] = useState(false);
  const [selectedAgent, setSelectedAgent] = useState<Agent | null>(null);

  const handleCreateAgent = () => {
    setShowCreateForm(true);
  };

  const handleViewDetails = (agentId: string) => {
    const agent = agents.find(a => a.id === agentId);
    if (agent) {
      setSelectedAgent(agent);
    }
  };

  const handleSelectAgent = (agentId: string) => {
    const agent = agents.find(a => a.id === agentId);
    if (agent) {
      if (onAgentSelect) {
        onAgentSelect(agent);
      }
    }
  };

  const handleCreate = (newAgent: any) => {
    const agent: Agent = {
      id: (agents.length + 1).toString(),
      ...newAgent,
    };
    setAgents([...agents, agent]);
  };

  const handleSave = (updatedAgent: Agent) => {
    setAgents(agents.map(agent => agent.id === updatedAgent.id ? updatedAgent : agent));
    setSelectedAgent(updatedAgent);
  };

  return (
    <div className="h-full flex flex-col">
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-lg font-medium text-white">Agent Management</h3>
        <button 
          className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-md text-white font-medium transition-colors"
          onClick={handleCreateAgent}
        >
          Create New Agent
        </button>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 flex-1 overflow-y-auto">
        {agents.map((agent) => (
          <AgentCard
            key={agent.id}
            id={agent.id}
            name={agent.name}
            description={agent.description}
            avatar={agent.avatar}
            onViewDetails={() => handleViewDetails(agent.id)}
            onSelectAgent={() => handleSelectAgent(agent.id)}
          />
        ))}
      </div>

      <AgentCreate 
        skills={skills}
        isOpen={showCreateForm}
        onClose={() => setShowCreateForm(false)}
        onCreate={handleCreate}
      />

      {selectedAgent && (
        <AgentDetail 
          agent={selectedAgent}
          skills={skills}
          isOpen={!!selectedAgent}
          onClose={() => setSelectedAgent(null)}
          onSave={handleSave}
        />
      )}
    </div>
  );
};

export default AgentManagement;