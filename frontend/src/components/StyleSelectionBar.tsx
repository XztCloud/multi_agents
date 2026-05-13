import React, { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ChevronLeft, ChevronRight } from 'lucide-react';

interface StyleSelectionBarProps {
  isOpen: boolean;
  onClose: () => void;
  children: React.ReactNode;
  selectedStyleId?: string | null;
}

export const StyleSelectionBar: React.FC<StyleSelectionBarProps> = ({
  isOpen,
  onClose,
  children,
  selectedStyleId
}) => {
  // 注意：这里的containerRef用于整个StyleSelectionBar，而不是滚动容器
  const containerRef = useRef<HTMLDivElement>(null);

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/50 z-40"
            onClick={onClose}
          />
          
          <motion.div
            ref={containerRef}
            initial={{ y: '100%' }}
            animate={{ y: 0 }}
            exit={{ y: '100%' }}
            transition={{ type: 'spring', stiffness: 300, damping: 30 }}
            className="fixed bottom-0 left-0 right-0 bg-[#151515] border-t border-gray-800 z-50 p-6"
            onClick={(e) => e.stopPropagation()}
          >
            {children}
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
};

// 水平滑动容器组件
interface HorizontalScrollContainerProps {
  children: React.ReactNode;
  selectedStyleId?: string | null;
}

export const HorizontalScrollContainer: React.FC<HorizontalScrollContainerProps> = ({
  children,
  selectedStyleId
}) => {
  const [scrollPosition, setScrollPosition] = useState(0);
  const [showLeftButton, setShowLeftButton] = useState(true); // 默认为true，确保始终显示
  const [showRightButton, setShowRightButton] = useState(true); // 默认为true，确保始终显示
  const containerRef = useRef<HTMLDivElement>(null);
  const contentRef = useRef<HTMLDivElement>(null);
  
  const scrollAmount = 200; // 每次滑动的距离
  
  const handleScroll = () => {
    if (!containerRef.current || !contentRef.current) return;
    
    const scrollLeft = containerRef.current.scrollLeft;
    const maxScrollLeft = contentRef.current.offsetWidth - containerRef.current.offsetWidth;
    
    setScrollPosition(scrollLeft);
    
    // 使用更宽松的条件判断按钮显示
    setShowLeftButton(scrollLeft > 10); // 小幅滚动后显示左按钮
    setShowRightButton(scrollLeft < maxScrollLeft - 10); // 距离最大滚动位置还有一点距离时显示右按钮
  };
  
  const scrollLeft = () => {
    if (containerRef.current) {
      containerRef.current.scrollTo({
        left: scrollPosition - scrollAmount,
        behavior: 'smooth'
      });
    }
  };
  
  const scrollRight = () => {
    if (containerRef.current) {
      containerRef.current.scrollTo({
        left: scrollPosition + scrollAmount,
        behavior: 'smooth'
      });
    }
  };
  
  // 修复：当选择栏打开且有选中项时，滚动到选中项
  useEffect(() => {
    if (selectedStyleId) {
      // 使用requestAnimationFrame确保DOM渲染完成后再执行滚动
      const handleScrollToSelected = () => {
        // 尝试找到选中的元素
        const selectedElement = document.querySelector(`[data-style-id="${selectedStyleId}"]`);
        
        if (selectedElement && containerRef.current) {
          // 修复：计算元素相对于滚动容器的位置
          const selectedElementRect = selectedElement.getBoundingClientRect();
          const containerRect = containerRef.current.getBoundingClientRect();
          
          // 计算需要滚动的距离，使选中项居中
          const scrollDistance = 
            selectedElementRect.left - 
            containerRect.left - 
            (containerRect.width - selectedElementRect.width) / 2;
            
          // 执行滚动
          containerRef.current.scrollTo({
            left: scrollDistance,
            behavior: 'smooth'
          });
        }
      };
      
      // 增加延迟时间以确保动画完全完成
      const timer = setTimeout(() => {
        window.requestAnimationFrame(() => {
          handleScrollToSelected();
        });
      }, 400); // 增加到400ms以确保动画完成
      
      return () => clearTimeout(timer);
    }
  }, [selectedStyleId]);
  
  // 确保方向键在组件挂载和更新时正确显示
  useEffect(() => {
    // 使用定时器和requestAnimationFrame确保DOM完全渲染后计算
    const timer = setTimeout(() => {
      window.requestAnimationFrame(() => {
        handleScroll();
      });
    }, 100);
    
    const container = containerRef.current;
    if (container) {
      container.addEventListener('scroll', handleScroll);
      
      return () => {
        container.removeEventListener('scroll', handleScroll);
        clearTimeout(timer);
      };
    }
    
    return () => clearTimeout(timer);
  }, [scrollPosition]);
  
  // 监听窗口大小变化，重新计算按钮显示状态
  useEffect(() => {
    const handleResize = () => {
      handleScroll();
    };
    
    window.addEventListener('resize', handleResize);
    
    // 组件挂载时触发一次计算
    handleScroll();
    
    return () => {
      window.removeEventListener('resize', handleResize);
    };
  }, []);
  
  return (
    <div className="relative">
      {/* 左滚动按钮 - 使用z-index确保按钮在顶层 */}
      <motion.button
        initial={{ opacity: showLeftButton ? 1 : 0 }}
        animate={{ opacity: showLeftButton ? 1 : 0 }}
        className="absolute left-0 top-1/2 -translate-y-1/2 z-30 bg-black/50 hover:bg-black/70 text-white w-10 h-10 rounded-full flex items-center justify-center backdrop-blur-sm transition-all"
        onClick={scrollLeft}
        style={{ pointerEvents: showLeftButton ? 'auto' : 'none' }}
      >
        <ChevronLeft size={20} />
      </motion.button>
      
      {/* 右滚动按钮 - 使用z-index确保按钮在顶层 */}
      <motion.button
        initial={{ opacity: showRightButton ? 1 : 0 }}
        animate={{ opacity: showRightButton ? 1 : 0 }}
        className="absolute right-0 top-1/2 -translate-y-1/2 z-30 bg-black/50 hover:bg-black/70 text-white w-10 h-10 rounded-full flex items-center justify-center backdrop-blur-sm transition-all"
        onClick={scrollRight}
        style={{ pointerEvents: showRightButton ? 'auto' : 'none' }}
      >
        <ChevronRight size={20} />
      </motion.button>
      
      {/* 滚动容器 */}
      <div 
        ref={containerRef}
        className="w-full overflow-x-hidden py-4"
        style={{ scrollbarWidth: 'none' }} // Firefox
      >
        <div 
          ref={contentRef}
          className="flex gap-4 pl-12 pr-12 min-w-max" // 为按钮留出空间
        >
          {children}
        </div>
        
        {/* 隐藏滚动条 (Webkit browsers) */}
        <style jsx>{`
          ::-webkit-scrollbar {
            display: none;
          }
        `}</style>
      </div>
    </div>
  );
};