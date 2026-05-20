
export enum DialogueStyle {
  FORMAL = 'formal',
  CASUAL = 'casual',
  HUMOROUS = 'humorous',
  CONCISE = 'concise',
}

export enum AgentStatus {
  IDLE = 'idle',
  BUSY = 'busy',
  ERROR = 'error',
  OFFLINE = 'offline',
}

export const DialogueStyleLabels: Record<DialogueStyle, string> = {
  [DialogueStyle.FORMAL]: '正式',
  [DialogueStyle.CASUAL]: '随意',
  [DialogueStyle.HUMOROUS]: '幽默',
  [DialogueStyle.CONCISE]: '简洁',
}

export const AgentStatusLabels: Record<AgentStatus, string> = {
  [AgentStatus.IDLE]: '空闲',
  [AgentStatus.BUSY]: '忙碌',
  [AgentStatus.ERROR]: '错误',
  [AgentStatus.OFFLINE]: '离线',
}

export const AgentStatusColors: Record<AgentStatus, string> = {
  [AgentStatus.IDLE]: '#67c23a',
  [AgentStatus.BUSY]: '#e6a23c',
  [AgentStatus.ERROR]: '#f56c6c',
  [AgentStatus.OFFLINE]: '#909399',
}

// ============ 数据模型 ============
export interface Agent {
  id: string
  name: string
  role: string
  emoji: string
  color: string
  description: string | null
  expertise_domain: string | null
  dialogue_style: DialogueStyle
  vibe: string | null
  avatar_url: string | null
  status: AgentStatus
  model_name: string
  temperature: number
  api_endpoint: string | null
  api_key: string | null
  max_context_length: number
  trigger_tokens: number
  keep_tokens: number
  max_iterations: number
  timeout_seconds: number
  retry_count: number
  system_prompt: string | null
  tools: string[]
  skills: string[]
  created_at: string
  updated_at: string
}

export interface AgentCreate {
  name: string
  role: string
  emoji?: string
  color?: string
  description?: string
  expertise_domain?: string
  dialogue_style?: DialogueStyle
  vibe?: string
  avatar_url?: string
  status?: AgentStatus
  model_name: string
  temperature?: number
  api_endpoint?: string
  api_key?: string
  max_context_length?: number
  trigger_tokens?: number
  keep_tokens?: number
  max_iterations?: number
  timeout_seconds?: number
  retry_count?: number
  system_prompt?: string
  tools?: string[]
  skills?: string[]
}

export interface AgentUpdate extends Partial<AgentCreate> {}

export interface AgentListResponse {
  items: Agent[]
  total: number
}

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