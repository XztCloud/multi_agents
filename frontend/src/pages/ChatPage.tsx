import React, { useState, useRef, useEffect, useContext } from 'react';
import { Send, Mic, Upload, Palette, PlusCircle, Menu, X, Settings } from 'lucide-react';
import { toast } from 'sonner';
import { ConversationItem } from '@/components/ConversationItem';
import { MessageBubble } from '@/components/MessageBubble';
import { StyleSelectionBar, HorizontalScrollContainer } from '@/components/StyleSelectionBar';
import { StyleCard } from '@/components/StyleCard';
import SettingsPanel from '@/components/settings/SettingsPanel';
import { Message, Conversation, StyleOption } from '@/types/data'
import { smartTr } from '@/api/smartTrService'
import { AuthContext } from '@/contexts/authContext';

// // Types for our data
// interface Message {
//   id: string;
//   sender: 'user' | 'ai';
//   content: string;
//   time: string;
// }

// interface Conversation {
//   id: string;
//   title: string;
//   time: string;
//   isActive: boolean;
//   messages: Message[];
// }

// interface StyleOption {
//   id: string;
//   title: string;
//   subtitle: string;
//   icon: string;
//   color: string;
//   borderColor: string;
//   hasArrow?: boolean;
// }


// Mock data for style options
const styleOptions: StyleOption[] = [
  { id: 'classical', title: 'Classical Chinese', subtitle: '文言文 Translator', icon: '📜', color: 'bg-emerald-500/20 text-emerald-500', borderColor: 'border-emerald-500/30' },
  { id: 'haiku', title: 'Haiku Composer', subtitle: 'Poetic haikus', icon: '🍃', color: 'bg-teal-500/20 text-teal-500', borderColor: 'border-teal-500/30' },
  { id: 'wuxia', title: 'Wuxia Style', subtitle: 'Martial arts prose', icon: '⚔️', color: 'bg-red-500/20 text-red-500', borderColor: 'border-red-500/30' },
  { id: 'cyberpunk', title: 'Cyberpunk', subtitle: 'Dystopian slang', icon: '🔮', color: 'bg-purple-500/20 text-purple-500', borderColor: 'border-purple-500/30' },
  { id: 'corporate', title: 'Corporate', subtitle: 'Business language', icon: '💼', color: 'bg-blue-500/20 text-blue-500', borderColor: 'border-blue-500/30' },
  { id: 'wong', title: 'Wong Kar-wa', subtitle: 'Visual poetry', icon: '🎨', color: 'bg-yellow-500/20 text-yellow-500', borderColor: 'border-yellow-500/30' },
];

// Mock AI responses based on style
const getAIResponse = (userMessage: string, styleId: string | null): string => {
  const baseResponses = [
    "I understand what you're saying. Let me help you with that.",
    "That's an interesting point. Here's my perspective on it.",
    "I can assist you with this. Let me provide some insights.",
    "Thanks for sharing that with me. I'll do my best to help.",
  ];
  
  const styleResponses: Record<string, string[]> = {
    'classical': [
      "尊驾所言甚是，且容在下为君细细道来。",
      "闻君一席话，胜读十年书。愿为君分忧解难。",
      "此问甚妙，且听在下分解一二。",
    ],
    'haiku': [
      "Thoughts flow like a stream\nSeeking answers in the current\nWisdom waits to be found",
      "Your question floats light\nLike a leaf on autumn water\nI will guide its path",
      "Words carry meaning\nThrough the silence between lines\nUnderstanding grows",
    ],
    'wuxia': [
      "少侠此问，正合我意！且看我以笔为剑，为你拆解其中奥妙。",
      "好一个痛快的问题！某虽不才，愿以手中三寸笔，助你一臂之力。",
      "这位朋友好气魄！且让我为你细说其中的来龙去脉。",
    ],
    'cyberpunk': [
      "The data streams whisper your query. Let me decode the answers from the matrix.",
      "Neural pathways aligning. I've got the intel you need, netrunner.",
      "Your question hacks into my core processes. Let me run an analysis.",
    ],
    'corporate': [
      "Thank you for your inquiry. I'll provide a comprehensive response to address your concerns.",
      "This is a strategic question that requires careful analysis. Here's my professional assessment.",
      "I appreciate your proactive approach. Let me outline the key considerations for this matter.",
    ],
    'wong': [
      "The neon lights flicker with answers, painting the night with understanding.",
      "In the rain-soaked streets of conversation, clarity emerges like a distant lantern.",
      "Your words dance in the shadows, and I will illuminate their meaning with soft light.",
    ]
  };
  
  if (styleId && styleResponses[styleId]) {
    const responses = styleResponses[styleId];
    return responses[Math.floor(Math.random() * responses.length)];
  }
  
  return baseResponses[Math.floor(Math.random() * baseResponses.length)];
};

// Generate current time in format "HH:MM AM/PM"
const getCurrentTime = (): string => {
  const now = new Date();
  const hours = now.getHours();
  const minutes = now.getMinutes();
  const ampm = hours >= 12 ? 'PM' : 'AM';
  const formattedHours = hours % 12 || 12;
  const formattedMinutes = minutes < 10 ? `0${minutes}` : minutes;
  return `${formattedHours}:${formattedMinutes} ${ampm}`;
};

// Generate a default title for a new conversation
const generateConversationTitle = (message: string): string => {
  if (message.length <= 40) return message;
  return message.substring(0, 40) + '...';
};



const ChatPage: React.FC = () => {
  // Initialize with mock conversations
  const { logout } = useContext(AuthContext)
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [currentMessages, setCurrentMessages] = useState<Message[]>([]);
  // 添加加载状态
  const [isLoading, setIsLoading] = useState<boolean>(true);
  // 添加错误状态
  const [error, setError] = useState<string|null>(null)
  // 发送中状态
  const [isSending, setIsSending] = useState<boolean>(false);
  
  const [currentConversationId, setCurrentConversationId] = useState<string>('');
  const [showStyleBar, setShowStyleBar] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [selectedStyle, setSelectedStyle] = useState<string | null>(null);
  const [newMessage, setNewMessage] = useState('');
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [isMobile, setIsMobile] = useState(false);
  const [selectedAgent, setSelectedAgent] = useState({
    name: 'AI 聊天助手',
    description: 'Your sophisticated AI companion for creative and linguistic tasks',
    avatar: ''
  });
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // 添加当前打开的菜单ID状态，用于控制所有子菜单的显示
  const [currentOpenMenuId, setCurrentOpenMenuId] = useState<string | null>(null);

  // Get current conversation
  // const currentConversation = conversations.find(conv => conv.id === currentConversationId)
  //                             || null;
  // const currentMessages: Message[] = [];

  const setConsActive = (counter: number) => {
    setConversations(prev => 
      prev.map((conv, index) => 
        index === counter ? { ...conv, isActive: true } : { ...conv, isActive: false }
      )
    );
  }  

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    const fetchData = async () => {
      try {
        setIsLoading(true);
        const data = await smartTr.loadConversations();
        console.log('data is ', data)
        if (data && data.length > 0) {
          const consId = data[0].id
          setCurrentConversationId(consId)
          console.log('current cons id is ', consId)
          
          setConversations(data);
          setConsActive(0)
          const msgs = await smartTr.loadMessages(consId)
          setCurrentMessages(msgs)
        }
        // data.map( conv => {
        //   if (conv.isActive) {
        //     setCurrentConversationId(conv.id)
        //     return;
        //   }
        // });
        
        
        setError(null);
      } catch (err) {
        console.error('catch error:', err)
        setError(err instanceof Error ? err.message : '加载失败')
        // localStorage.removeItem('token')
        logout()
        // localStorage.clear()
        // setIsLoading(false)
        // navigate("/login")
      } finally {
        setIsLoading(false);
      }
    };
    fetchData();
  }, []);

 
  // Scroll to bottom whenever messages change
  useEffect(() => {
    scrollToBottom();
  }, [currentMessages]);

  // Check if screen is mobile and handle sidebar visibility
  useEffect(() => {
    const handleResize = () => {
      const mobileWidth = 768; // Standard breakpoint for mobile
      const currentWidth = window.innerWidth;
      
      if (currentWidth < mobileWidth) {
        setIsMobile(true);
        setSidebarOpen(false); // Hide sidebar on mobile by default
      } else {
        setIsMobile(false);
        setSidebarOpen(true); // Show sidebar on desktop by default
      }
    };

    // Initial check
    handleResize();
    
    // Add resize event listener
    window.addEventListener('resize', handleResize);
    
    // Cleanup
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  // 添加点击外部关闭菜单的逻辑
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      // 如果点击的不是菜单按钮或下拉菜单，关闭所有菜单
      // 注意：这里的实现方式需要根据实际DOM结构调整
      const target = e.target as HTMLElement;
      if (!target.closest('.relative') || !target.closest('button') && !target.closest('.w-36')) {
        setCurrentOpenMenuId(null);
      }
    };

    // 添加点击事件监听器
    document.addEventListener('click', handleClickOutside);
    
    // 清理函数
    return () => {
      document.removeEventListener('click', handleClickOutside);
    };
  }, []);

  if (isLoading) return <div className="p-6">加载对话列表中...</div>;
  if (error) return <div className="p-6 text-red-500">{error}</div>;



  const handleStyleSelect = (styleId: string) => {
    setSelectedStyle(styleId);
    setShowStyleBar(false);
    toast(`Style selected: ${styleOptions.find(style => style.id === styleId)?.title}`);
  };

  const handleClearStyle = () => {
    setSelectedStyle(null);
    toast('Style cleared');
  };

  const handleSendMessage = async () => {
    if (!newMessage.trim() || isSending) return;
    setNewMessage('')
    setIsSending(true)
    const userMessage: Message = {
      id: Date.now().toString(),
      sender: 'user',
      content: newMessage,
      created_at:new Date(),
      expectStyle: selectedStyle !== null ? selectedStyle : '',
    };

    const aiMessageId = (Date.now() + 1).toString()
    // Generate AI response
    const aiResponse: Message = {
      id: aiMessageId,
      sender: 'ai',
      content: '',
      created_at: new Date(),
      expectStyle: '',
    };

    // Update conversations
    setConversations(prevConversations => 
      prevConversations.map(conv => {
        if (conv.id === currentConversationId) {
          // If this is the first message in the conversation, update the title
          const updatedTitle = currentMessages.length === 0 
            ? generateConversationTitle(userMessage.content)
            : conv.title;
          
          return {
            ...conv,
            title: updatedTitle,
            time: new Date(),
            // messages: [...conv.messages, userMessage, aiResponse]
          };
        }
        return conv;
      })
    );

    // setCurrentMessages(preMessages => 
    //   preMessages.map(msg => {
        
    //   })
    // );

    setCurrentMessages(prevMessages => [...prevMessages, userMessage, aiResponse])

    try {
      await smartTr.postStream('chat',
        {
          original_text: userMessage.content,
          target_style: selectedStyle,
          conversation_id: currentConversationId,
          // user_id: user.e,
        }, (chunk) => {

          setCurrentMessages(prevMessages => 
            prevMessages.map(msg =>
              msg.id == aiMessageId
                ? { ...msg, content: msg.content + chunk } // 核心：字符串追加
                : msg
            )
          );
      });
    } catch (error) {
      console.error("发送失败:", error);
      // 可选：在此处更新一条“发送失败”的 AI 回复
    } finally {
      setIsSending(false); // 5. 结束后恢复 Flag 状态
    }



    
    // setIsSending(false)
    
    // Clear style selection after sending message (optional)
    // setSelectedStyle(null);
  
  };

  const handleNewChat = async () => {

    try{
      const newConv = await smartTr.createConversation('新建对话')
      // Add new conversation and set all others to inactive
      console.log(`create conversation, new cons is `, newConv);
      newConv.isActive = true;

      setConversations(prevConversations => 
        [newConv, ...prevConversations.map(conv => ({ ...conv, isActive: false }))]
      );
      
      setCurrentConversationId(newConv.id);
      setSelectedStyle(null);
      setNewMessage('');
      setCurrentMessages([]);
      // 关闭所有菜单
      setCurrentOpenMenuId(null);
      toast('New conversation started');
    } catch(err) {
      console.error("创建失败:", error);
      toast('Create new conversation failed');
    }
  };

  // Handle conversation deletion
  const handleDeleteConversation = async (conversationId: string) => {
    // If deleting the current active conversation, switch to another one
    const updatedConversations = conversations.filter(conv => conv.id !== conversationId);
    await smartTr.deleteConversation(conversationId)
    if (updatedConversations.length > 0) {
      setConversations(updatedConversations);
      
      // If the deleted conversation was the active one, switch to the first available
      if (conversationId === currentConversationId) {
        const newActiveId = updatedConversations[0].id;
        setCurrentConversationId(newActiveId);
        // Update active status of all conversations
        setConversations(prevConversations => 
          prevConversations.map(conv => ({
            ...conv,
            isActive: conv.id === newActiveId
          }))
        );
      }
    } else {
      // If all conversations are deleted, set conversations to empty array
      setConversations([]);
      setCurrentConversationId('');
    }
    
    // 关闭所有菜单
    setCurrentOpenMenuId(null);
  };

  // 处理菜单切换逻辑
  const handleMenuToggle = (conversationId: string) => {
    // 如果点击的是已经打开的菜单，则关闭它；否则，关闭其他所有菜单并打开当前菜单
    if (currentOpenMenuId === conversationId) {
      setCurrentOpenMenuId(null);
    } else {
      setCurrentOpenMenuId(conversationId);
    }
  };

  // 关闭所有菜单
  const handleMenuClose = () => {
    setCurrentOpenMenuId(null);
  };

  const handleSelectConversation = async (conversationId: string) => {
    // Update active status of all conversations
    setConversations(prevConversations => 
      prevConversations.map(conv => ({
        ...conv,
        isActive: conv.id === conversationId
      }))
    );
    setCurrentMessages([])
    
    setCurrentConversationId(conversationId);
    setSelectedStyle(null);
    setShowStyleBar(false);
    
    const msgs = await smartTr.loadMessages(conversationId)
    setCurrentMessages(msgs)

    // 关闭所有菜单
    setCurrentOpenMenuId(null);

    // Close sidebar on mobile after selecting a conversation
    if (isMobile) {
      setSidebarOpen(false);
    }
  };

  // Toggle sidebar visibility
  const toggleSidebar = () => {
    setSidebarOpen(!sidebarOpen);
  };

  return (
    <div className="flex h-screen bg-[#0f0f0f] text-gray-100 font-sans overflow-hidden">
      {/* Mobile sidebar toggle button */}
      {isMobile && (
        <button 
          className={`fixed top-4 left-4 z-50 p-2 rounded-full bg-blue-600 text-white shadow-lg transition-transform duration-300 ${
            sidebarOpen ? 'transform rotate-180' : ''
          }`}
          onClick={toggleSidebar}
          aria-label="Toggle sidebar"
        >
          {sidebarOpen ? <X size={20} /> : <Menu size={20} />}
        </button>
      )}
      
      {/* Mobile sidebar overlay - placed before sidebar for proper stacking */}
      {isMobile && sidebarOpen && (
        <div 
          className="fixed inset-0 bg-black/50 z-40"
          onClick={toggleSidebar}
        />
      )}
      
      {/* Left Sidebar - Conversation History */}
      <div 
        className={`w-72 border-r border-gray-800 flex flex-col bg-[#0a0a0a] transition-all duration-300 transform ${
          isMobile 
            ? sidebarOpen 
              ? 'absolute inset-y-0 left-0 z-50' 
              : 'absolute -translate-x-full z-10' 
            : 'relative'
        }`}
        onClick={(e) => e.stopPropagation()} // Prevent closing when clicking inside sidebar
      >
        <div className="p-4 border-b border-gray-800 z-10 relative">
          <button 
            className="w-full py-2 px-4 bg-blue-600 hover:bg-blue-700 rounded-md text-white font-medium flex items-center justify-center gap-2 transition-colors"
            onClick={(e) => {
              e.stopPropagation(); // Prevent event from reaching sidebar container
              handleNewChat();
            }}
          >
            <PlusCircle size={16} />
            <span>新对话</span>
          </button>
        </div>
        
        <div className="flex-1 overflow-y-auto z-10 relative">
          {conversations.map((conversation) => (
            <div 
              key={conversation.id}
              onClick={(e) => {
                e.stopPropagation(); // Prevent event from reaching sidebar container
                handleSelectConversation(conversation.id);
              }}
              className="relative"
            >
              <ConversationItem 
                id={conversation.id}
                title={conversation.title}
                time={conversation.created_at.toLocaleString()}
                isActive={conversation?.isActive || false}
                onDelete={handleDeleteConversation}
                isMenuOpen={currentOpenMenuId === conversation.id}
                onMenuToggle={handleMenuToggle}
                onMenuClose={handleMenuClose}
                isAnyMenuOpen={currentOpenMenuId !== null}
              />
            </div>
          ))}
        </div>
        
        <div className="p-4 border-t border-gray-800 bg-[#080808] z-10 relative">
          <div className="text-xs text-gray-400">Advanced AI Assistant</div>
          <div className="text-[10px] text-gray-500">Powered by cutting-edge AI</div>
        </div>
      </div>
      
      {/* Right Main Area - Chat */}
        {/* Right Main Area - Chat */}
        <div className={`flex-1 flex flex-col bg-[#0f0f0f] transition-all duration-300 ${
         isMobile && !sidebarOpen ? 'ml-0' : ''
       }`}>
         {/* Chat Header */}
        <div className="p-4 border-b border-gray-800 flex justify-between items-center">
          {isMobile && !sidebarOpen && (
            <div>
              <button 
                className="p-2 rounded-md hover:bg-gray-800 transition-colors text-gray-300"
                onClick={toggleSidebar}
                aria-label="Open conversations"
              >
                <Menu size={18} />
              </button>
            </div>
          )}
          <div className="text-center flex-1">
            <h1 className="text-xl font-semibold text-blue-400 truncate">{selectedAgent.name}</h1>
            <p className="text-xs text-gray-400 mt-1 truncate">{selectedAgent.description.length > 60 ? selectedAgent.description.substring(0, 60) + '...' : selectedAgent.description}</p>
          </div>
          <div>
            <button 
              className="p-2 rounded-md hover:bg-gray-800 transition-colors text-gray-300"
              onClick={() => setShowSettings(!showSettings)}
              aria-label="Settings"
            >
              <Settings size={18} />
            </button>
          </div>
        </div>
        
        {/* Chat Messages Area */}
        <div className="flex-1 overflow-y-auto p-6">
          {currentMessages.map((message) => (
            <MessageBubble
              key={message.id}
              sender={message.sender}
              content={message.content}
              time={message.created_at.toLocaleString()}
              aiAvatar={selectedAgent.avatar}
            />
          ))}
          <div ref={messagesEndRef} />
        </div>
        
        {/* Input Area */}
        <div className="p-4 border-t border-gray-800 bg-[#0a0a0a]">
          <div className="flex items-center gap-2 mb-2">
            <button 
              className={`p-2 rounded-md hover:bg-gray-800 transition-all ${
                selectedStyle ? 'bg-blue-600/20 text-blue-400 border border-blue-600/30' : 'text-gray-300'
              }`}
              onClick={() => setShowStyleBar(true)}
              aria-label="Style selection"
            >
              <Palette size={18} />
              {selectedStyle && (
                <span className="ml-2 text-xs font-medium">
                  {styleOptions.find(style => style.id === selectedStyle)?.title}
                </span>
              )}
            </button>
            <button 
              className="p-2 rounded-md hover:bg-gray-800 transition-colors text-gray-300"
              onClick={() => toast('Upload feature coming soon')}
              aria-label="Upload file"
            >
              <Upload size={18} />
            </button>
          </div>
          
          <div className="flex items-center gap-2">
            <input
              type="text"
              className="flex-1 bg-[#1e1e1e] border border-gray-700 rounded-md py-2 px-4 focus:outline-none focus:ring-1 focus:ring-blue-500 text-gray-100"
              placeholder={isSending ? "正在发送..." : "输入问题..."}
              value={newMessage}
              onChange={(e) => setNewMessage(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && !isSending && handleSendMessage()}
              disabled={isSending}
            />
            <button 
              className="p-2 text-gray-400 hover:bg-gray-800 transition-colors"
              onClick={() => toast('Voice input coming soon')}
              aria-label="Voice input"
            >
              <Mic size={18} />
            </button>
            <button 
              className={`p-2 bg-blue-600 hover:bg-blue-700 rounded-md text-white transition-colors ${
                          isSending ? "opacity-50 cursor-not-allowed" : ""
                        }`}
              onClick={handleSendMessage}
              aria-label="Send message"
              disabled={isSending}
            >
              <Send size={18} />
            </button>
          </div>
          
          <div className="text-xs text-gray-500 mt-2 text-center">
            Press Enter to send, Shift + Enter for new line
          </div>
        </div>
      </div>
      
        {/* Style Selection Bar */}
      {/* Style Selection Bar */}
      <StyleSelectionBar 
        isOpen={showStyleBar} 
        onClose={() => setShowStyleBar(false)}
        selectedStyleId={selectedStyle}
      >
        <div className="flex flex-col">
          <div className="flex items-center justify-center gap-2 mb-6">
            <span className="text-blue-400">❖</span>
            <h2 className="text-lg font-medium text-white">Select a Style Transformation</h2>
            <span className="text-blue-400">❖</span>
          </div>
          
          {selectedStyle && (
            <div className="flex justify-center mb-4">
              <button 
                className="text-sm text-blue-400 hover:text-blue-300 flex items-center gap-1 transition-colors"
                onClick={handleClearStyle}
              >
                <span>Clear selection</span>
                <span className="text-xs">✕</span>
              </button>
            </div>
          )}
          
           <HorizontalScrollContainer selectedStyleId={selectedStyle}>
            {styleOptions.map((style) => (
              <div 
                key={style.id} 
                data-style-id={style.id}
                className="flex-shrink-0" // 确保每个卡片不会被压缩
              >
                <StyleCard
                  title={style.title}
                  subtitle={style.subtitle}
                  icon={style.icon}
                  color={style.color}
                  borderColor={style.borderColor}
                  isSelected={selectedStyle === style.id}
                  onClick={() => handleStyleSelect(style.id)}
                />
              </div>
            ))}
          </HorizontalScrollContainer>
        </div>
      </StyleSelectionBar>

      {/* Settings Panel */}
      <SettingsPanel 
        isOpen={showSettings} 
        onClose={() => setShowSettings(false)}
        onAgentSelect={(agent) => {
          setSelectedAgent({
            name: agent.name,
            description: agent.description,
            avatar: agent.avatar || ''
          });
          setShowSettings(false);
        }}
      />
    </div>
  );
};

export default ChatPage;