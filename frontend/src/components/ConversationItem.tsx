import React, { useRef, useEffect, useState } from 'react';
import { cn } from '@/lib/utils';
import { toast } from 'sonner';
import { createPortal } from 'react-dom';

// 子菜单Portal组件
interface MenuPortalProps {
  children: React.ReactNode;
  position: { top: number; right: number };
}

const MenuPortal: React.FC<MenuPortalProps> = ({ children, position }) => {
  // 创建一个容器元素
  const [container] = React.useState(() => {
    const el = document.createElement('div');
    return el;
  });
  
  // 当组件挂载时，将容器添加到body并设置样式
  React.useEffect(() => {
    // 设置容器的样式
    Object.assign(container.style, {
      position: 'fixed',
      top: `${position.top}px`,
      right: `${position.right}px`,
      zIndex: '9999',
      pointerEvents: 'none' // 防止点击到这个包装div
    });
    
    document.body.appendChild(container);
    
    // 清理函数
    return () => {
      if (container.parentNode) {
        container.parentNode.removeChild(container);
      }
    };
  }, [container, position]);
  
  // 当位置改变时，更新样式
  React.useEffect(() => {
    Object.assign(container.style, {
      top: `${position.top}px`,
      right: `${position.right}px`
    });
  }, [position, container]);
  
  // 使用createPortal将子内容渲染到容器中
  return createPortal(
    <div style={{ pointerEvents: 'auto' }}>
      {children}
    </div>,
    container
  );
};

interface ConversationItemProps {
  id: string;
  title: string;
  time: string;
  isActive: boolean;
  onDelete: (id: string) => void;
  isMenuOpen: boolean;
  onMenuToggle: (id: string) => void;
  onMenuClose: () => void;
  isAnyMenuOpen: boolean;
}

export const ConversationItem: React.FC<ConversationItemProps> = ({ 
  id,
  title, 
  time, 
  isActive,
  onDelete,
  isMenuOpen,
  onMenuToggle,
  onMenuClose,
  isAnyMenuOpen
}) => {
  const [showMenuButton, setShowMenuButton] = React.useState(false);
  const [menuPosition, setMenuPosition] = useState({ top: 0, right: 0 });
  const itemRef = useRef<HTMLDivElement>(null);
  const menuButtonRef = useRef<HTMLButtonElement>(null);
  
  // 当任何菜单打开时，如果当前项不是打开的菜单，则隐藏按钮
  useEffect(() => {
    if (isAnyMenuOpen && !isMenuOpen) {
      setShowMenuButton(false);
    }
  }, [isAnyMenuOpen, isMenuOpen]);
  
  // 计算子菜单的位置
  useEffect(() => {
    if (isMenuOpen && menuButtonRef.current) {
      const buttonRect = menuButtonRef.current.getBoundingClientRect();
      // 设置菜单位置，使其显示在按钮下方并右对齐
      setMenuPosition({
        top: buttonRect.bottom + window.scrollY,
        right: window.innerWidth - buttonRect.right + window.scrollX
      });
    }
  }, [isMenuOpen]);
  
  // Handle mouse enter for the conversation item
  const handleMouseEnter = () => {
    // 只有当没有任何菜单打开时才显示按钮
    if (!isAnyMenuOpen) {
      setShowMenuButton(true);
    }
  };
  
  // Handle mouse leave from the conversation item
  const handleMouseLeave = () => {
    // Only hide menu button if dropdown is not open
    if (!isMenuOpen) {
      setShowMenuButton(false);
    }
  };
  
  // Handle menu button click
  const handleMenuButtonClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    onMenuToggle(id);
  };
  
  // Handle delete action
  const handleDelete = (e: React.MouseEvent) => {
    e.stopPropagation();
    onDelete(id);
    onMenuClose();
    toast.success('Conversation deleted');
  };
  
  // Handle share action
  const handleShare = (e: React.MouseEvent) => {
    e.stopPropagation();
    toast('Share functionality coming soon');
    onMenuClose();
  };
  
  return (
    <>
      <div 
        ref={itemRef}
        className={cn(
          'p-3 hover:bg-gray-800 transition-colors cursor-pointer border-l-4 relative',
          isActive ? 'border-l-blue-500 bg-gray-800/50' : 'border-l-transparent'
        )}
        onMouseEnter={handleMouseEnter}
        onMouseLeave={handleMouseLeave}
      >
        <div className="flex justify-between items-start">
          <div className="font-medium text-sm text-gray-100 truncate max-w-[180px]">
            {title}
          </div>
          <div className="flex items-center gap-1">
            <div className="text-[10px] text-gray-500 whitespace-nowrap">
              {time}
            </div>
            
            {/* 确保菜单按钮始终渲染，但根据showMenuButton控制可见性 */}
            <div className="relative">
              <button
                ref={menuButtonRef}
                className={`p-1 rounded-full hover:bg-gray-700 text-gray-400 hover:text-white transition-all ${
                  showMenuButton || isMenuOpen ? 'opacity-100 visible' : 'opacity-0 invisible'
                }`}
                onClick={handleMenuButtonClick}
                aria-label="Conversation options"
              >
                <span className="text-xs">•••</span>
              </button>
            </div>
          </div>
        </div>
      </div>
      
      {/* 使用Portal将子菜单渲染到body根元素，确保z-index不受父元素影响 */}
      {isMenuOpen && (
        <MenuPortal position={menuPosition}>
          <div className="w-36 bg-gray-800 rounded-md shadow-lg z-[9999] border border-gray-700 overflow-hidden animate-in fade-in-50 slide-in-from-top-2 duration-150">
            <button
              className="w-full text-left px-4 py-2 text-sm text-gray-300 hover:bg-gray-700 hover:text-white transition-colors flex items-center gap-2"
              onClick={handleDelete}
            >
              <i className="fa-regular fa-trash-can"></i>
              <span>Delete</span>
            </button>
            <button
              className="w-full text-left px-4 py-2 text-sm text-gray-300 hover:bg-gray-700 hover:text-white transition-colors flex items-center gap-2"
              onClick={handleShare}
            >
              <i className="fa-regular fa-share-from-square"></i>
              <span>Share</span>
            </button>
          </div>
        </MenuPortal>
      )}
    </>
  );
};