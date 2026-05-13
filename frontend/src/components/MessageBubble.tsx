import React from 'react';

interface MessageBubbleProps {
  sender: 'user' | 'ai';
  content: string;
  time: string;
  aiAvatar?: string;
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({ 
  sender, 
  content, 
  time,
  aiAvatar
}) => {
  const isUser = sender === 'user';
  
  return (
    <div className={`mb-6 w-full ${isUser ? 'flex justify-end' : 'flex'}`}>
      {!isUser && (
        <div className="w-8 h-8 rounded-full bg-blue-500 flex-shrink-0 flex items-center justify-center mr-3">
          {aiAvatar ? (
            <img 
              src={aiAvatar} 
              alt="AI" 
              className="w-full h-full rounded-full object-cover"
            />
          ) : (
            <span className="text-white font-semibold text-sm">AI</span>
          )}
        </div>
      )}
      
      <div className={`flex flex-col max-w-[70%]  ${isUser ? 'items-end' : 'items-start'}`}>
        <div className={`px-4 py-3 rounded-lg ${isUser ? 'bg-blue-600' : 'bg-gray-800'}`}>
          <p className="text-sm text-gray-100 break-words whitespace-pre-wrap">{content}</p>
        </div>
        <div className="text-[10px] text-gray-500 mt-1">
          {time}
        </div>
      </div>
    </div>
  );
};