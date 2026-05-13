
export interface MessageContentPart {
  type: string;
  text?: string;
  index?: number;
  thinking?: string; // 对应报错中的 thinking 键
  [key: string]: any; 
}

// Types for our data
export interface Message {
  id: string;
  sender: 'user' | 'ai';
  content: string;
  created_at: Date;
  expectStyle: string;
}

export interface Conversation {
  id: string;
  title: string;
  created_at: Date;
  isActive?: boolean;
  // messages: Message[];
}

export interface StyleOption {
  id: string;
  title: string;
  subtitle: string;
  icon: string;
  color: string;
  borderColor: string;
  hasArrow?: boolean;
} 