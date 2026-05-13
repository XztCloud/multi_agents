import React, { useState } from 'react';
import { Save, ArrowLeft, FileText, Code } from 'lucide-react';

interface SkillCreateProps {
  isOpen: boolean;
  onClose: () => void;
  onCreate: (skill: any) => void;
}

type CreateMode = 'file' | 'code';

const SkillCreate: React.FC<SkillCreateProps> = ({ isOpen, onClose, onCreate }) => {
  const [createMode, setCreateMode] = useState<CreateMode>('file');
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    file: null as File | null,
    code: '',
  });

  const [errors, setErrors] = useState<Record<string, string>>({});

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

    if (createMode === 'file' && !formData.file) {
      newErrors.file = 'File is required';
    }

    if (createMode === 'code' && !formData.code.trim()) {
      newErrors.code = 'Code is required';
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
      // 验证文件类型
      const validTypes = ['application/zip', 'application/x-rar-compressed', 'application/gzip'];
      const validExtensions = ['.zip', '.rar', '.tar.gz'];
      const fileName = file.name.toLowerCase();
      const hasValidExtension = validExtensions.some(ext => fileName.endsWith(ext));
      
      if (validTypes.includes(file.type) || hasValidExtension) {
        setFormData({ ...formData, file });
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
            <h2 className="text-xl font-semibold text-white">Create New Skill</h2>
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
          {/* Create Mode Selection */}
          <div className="mb-6">
            <h3 className="text-lg font-medium text-white mb-4">Create Mode</h3>
            <div className="flex gap-4">
              <button 
                className={`flex items-center gap-2 px-4 py-2 rounded-md transition-colors ${createMode === 'file' ? 'bg-blue-600/20 text-blue-400 border border-blue-600/30' : 'bg-[#2a2a2a] text-gray-300 border border-gray-700'}`}
                onClick={() => setCreateMode('file')}
              >
                <FileText size={16} />
                File Upload
              </button>
              <button 
                className={`flex items-center gap-2 px-4 py-2 rounded-md transition-colors ${createMode === 'code' ? 'bg-blue-600/20 text-blue-400 border border-blue-600/30' : 'bg-[#2a2a2a] text-gray-300 border border-gray-700'}`}
                onClick={() => setCreateMode('code')}
              >
                <Code size={16} />
                Code Input
              </button>
            </div>
          </div>

          {/* Basic Information */}
          <div className="mb-6">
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
            </div>
          </div>

          {/* File Upload or Code Input */}
          <div>
            {createMode === 'file' ? (
              <>
                <h3 className="text-lg font-medium text-white mb-4">File Upload</h3>
                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-400 mb-1">Upload Skill Package</label>
                    <p className="text-xs text-gray-500 mb-2">Supports zip, rar, tar.gz formats</p>
                    <input
                      type="file"
                      accept=".zip,.rar,.tar.gz"
                      onChange={handleFileUpload}
                      className="text-gray-300 text-sm"
                    />
                    {errors.file && <p className="text-red-500 text-xs mt-1">{errors.file}</p>}
                    {formData.file && (
                      <div className="mt-2 text-sm text-gray-300">
                        Selected file: {formData.file.name}
                      </div>
                    )}
                  </div>
                </div>
              </>
            ) : (
              <>
                <h3 className="text-lg font-medium text-white mb-4">Code Input</h3>
                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-400 mb-1">Skill Code</label>
                    <textarea
                      className={`w-full bg-[#2a2a2a] border ${errors.code ? 'border-red-500' : 'border-gray-700'} rounded-md py-2 px-4 focus:outline-none focus:ring-1 focus:ring-blue-500 text-white font-mono`}
                      value={formData.code}
                      onChange={(e) => setFormData({ ...formData, code: e.target.value })}
                      rows={10}
                      placeholder="Enter your skill code here..."
                    />
                    {errors.code && <p className="text-red-500 text-xs mt-1">{errors.code}</p>}
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default SkillCreate;