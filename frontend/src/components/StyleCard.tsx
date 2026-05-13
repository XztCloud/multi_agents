import React from 'react';
import { cn } from '@/lib/utils';

interface StyleCardProps {
  title: string;
  subtitle: string;
  icon: string;
  color: string;
  borderColor: string;
  isSelected?: boolean;
  onClick: () => void;
}

export const StyleCard: React.FC<StyleCardProps> = ({
  title,
  subtitle,
  icon,
  color,
  borderColor,
  isSelected = false,
  onClick
}) => {
  return (
    <div 
      className={cn(
        'w-44 h-28 bg-[#1e1e1e] border rounded-lg p-3 cursor-pointer transition-all flex flex-col relative overflow-hidden',
        borderColor,
        isSelected 
          ? 'border-2 ring-2 ring-opacity-50 shadow-lg shadow-blue-500/20' 
          : 'hover:border-gray-500'
      )}
      onClick={onClick}
    >
      {/* 选中特效 - 发光效果 */}
      {isSelected && (
        <div className="absolute inset-0 bg-blue-500/10 rounded-lg z-0"></div>
      )}
      
      <div className="relative z-10">
        <div className={cn('w-6 h-6 rounded-md mb-3 flex items-center justify-center', color)}>
          <span className="text-sm">{icon}</span>
        </div>
        
        <div className="flex-1">
          <div className="flex justify-between items-start">
            <h3 className="text-base font-semibold text-white">{title}</h3>
          </div>
          <p className="text-xs text-gray-400 mt-1">{subtitle}</p>
        </div>
        
        {/* 选中指示 */}
        {isSelected && (
          <div className="absolute bottom-2 right-2 w-5 h-5 rounded-full bg-blue-500 flex items-center justify-center">
            <span className="text-white text-xs">✓</span>
          </div>
        )}
      </div>
    </div>
  );
};