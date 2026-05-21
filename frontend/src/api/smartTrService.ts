import type { AgentCreate, AgentListResponse, Conversation, Message } from '@/types/data';
import axios from 'axios'

// 1. 定义数据接口 (与 Python 类对应)
interface UserBase {
    email: string;
    is_active?: boolean;
    is_superuser?: boolean;
    full_name?: string | null;
}

interface UserCreate extends UserBase {
    password: string;
}

interface UserPublic extends UserBase {
    id: string; // UUID 在 TS 中通常存为 string
    created_at?: string | null;
}

interface Token {
    access_token: string;
    token_type: string;
}

interface BaseResponse {
    status: 'success' | 'failed';
    message?: string;
}

const http = axios.create({
    baseURL: '/api/v1',
    timeout: 60000,
    headers: { 'Content-Type': 'application/json' },
})

class SmartTrService {
    private baseUrl = 'api/v1';

    

    // 提取一个获取 Headers 的私有方法，供所有请求复用
    private getHeaders(extraHeaders: Record<string, string> = {}): Headers {
        const token = localStorage.getItem('token');
        const headers = new Headers(extraHeaders);
        if (token) {
            headers.set('Authorization', `Bearer ${token}`);
        }
        return headers;
    }

    private async request<T>(url: string, options: RequestInit = {}): Promise<T> {
        const token = localStorage.getItem('token');
        
        // 1. 自动注入 Token
        const headers = new Headers(options.headers || {});
        if (token) {
            headers.set('Authorization', `Bearer ${token}`);
        }

        const response = await fetch(url, { ...options, headers });

        // 2. 统一处理 401 (Token 过期)n
        if (response.status === 401) {
            localStorage.clear()
            throw new Error('会话已过期，请重新登录');
        }

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.detail || '请求失败');
        }

        return response.json();
    }

    // GET
    async get<T>(url: string, options?: RequestInit): Promise<T> {
        return this.request<T>(url, { ...options, method: 'GET' });
    }

    // POST
    public async post<T>(url: string, data?: any, options?: RequestInit): Promise<T> {
        return this.request<T>(url, {
            ...options,
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                ...options?.headers,
            },
            body: data ? JSON.stringify(data) : undefined,
        });
    }

    // PATCH
    public async patch<T>(url: string, data?: any, options?: RequestInit): Promise<T> {
        return this.request<T>(url, {
            ...options,
            method: 'PATCH',
            headers: {
                'Content-Type': 'application/json',
                ...options?.headers,
            },
            body: data ? JSON.stringify(data) : undefined,
        });
    }

    // DELETE
    public async delete<T>(url: string, options?: RequestInit): Promise<T> {
        return this.request<T>(url, { ...options, method: 'DELETE' });
    }

    // async createConversation(title: string): Promise<Conversation> {

    // }

    async loadAgents(params?: {
        skip?: number,
        limit?: number,
        name?: string,
        status?: string,
        role?: string,
    }): Promise<AgentListResponse> {

        //  const params = new URLSearchParams({
        //         offset: offset.toString(),
        //         limit: limit.toString()
        //     });
            // 使用封装好的this.request
        const response = await this.request<any>(`${this.baseUrl}/agents?${params}`);

        // const res = await http.get('/agents', { params });
        console.log(`loadAgents response is `, response)
        
        return response as AgentListResponse;
    }

    async createAgent(createAgent: AgentCreate): Promise<boolean> {
        try{
            // const payload = {
            //     ...createAgent,
            //     tools: createAgent.tools ? JSON.stringify(createAgent.tools) : "[]",
            //     skills: createAgent.skills ? JSON.stringify(createAgent.skills) : "[]"
            // };

            const response = await this.post(
                `${this.baseUrl}/agents`, 
                createAgent
            )
            console.log(`create_agent response is ${response}`)
            return true
        } catch (err) {
            // 统一错误处理，抛出自定义信息
            const errorMsg = err instanceof Error 
                ? `加载对话列表失败：${err.message}` 
                : '加载对话列表失败：未知错误';
            console.error(errorMsg);
            // throw new Error(errorMsg); // 抛出错误，让组件层捕获
            return false
        }

       
    }

    async loadConversations(
        offset: number = 0,
        limit: number = 20
    ): Promise<Conversation[]> {
        try {
            // 拼接参数
            const params = new URLSearchParams({
                offset: offset.toString(),
                limit: limit.toString()
            });
            // 使用封装好的this.request
            const response = await this.request<any>(`${this.baseUrl}/conversations?${params}`);
            
            if (response && response.status == 'failed') {
                const errorMsg = response.message || '未知错误';
                throw new Error(`获取对话失败：${errorMsg}`);
            }
            const numConversations = response.num
            console.log(`all conversion num is `, numConversations)
            // 4. 返回核心数据 (假设后端返回结构是 { status: 'success', message: [...] })
            return response.conversations as Conversation[];
        } catch (err) {
            // 统一错误处理，抛出自定义信息
            const errorMsg = err instanceof Error 
                ? `加载对话列表失败：${err.message}` 
                : '加载对话列表失败：未知错误';
            console.error(errorMsg);
            throw new Error(errorMsg); // 抛出错误，让组件层捕获
        }
    }

    async createConversation(title: string):  Promise<Conversation> {
        try {
            const response = await this.post(
                `${this.baseUrl}/conversations`, 
                {'title': title}
            )
            return response as Conversation
        } catch (err) {
            // 统一错误处理，抛出自定义信息
            const errorMsg = err instanceof Error 
                ? `创建对话表失败：${err.message}` 
                : '创建对话表失败：未知错误';
            console.error(errorMsg);
            throw new Error(errorMsg); // 抛出错误，让组件层捕获
        }
    }

    async deleteConversation(conversation_id: string):  Promise<void> {
        try {
            const params = new URLSearchParams({
                conversation_id: conversation_id,
            });
            const response = await this.delete<BaseResponse>(`${this.baseUrl}/conversations?${params}`);

            if (response && response.status == 'failed') {
                const errorMsg = response.message || '未知错误';
                console.log(`获取对话失败：${errorMsg}`)
                throw new Error(`获取对话失败：${errorMsg}`);
            }
        } catch (err) {
            // 统一错误处理，抛出自定义信息
            const errorMsg = err instanceof Error 
                ? `创建对话表失败：${err.message}` 
                : '创建对话表失败：未知错误';
            console.error(errorMsg);
            throw new Error(errorMsg); // 抛出错误，让组件层捕获
        }
    }

    async loadMessages(
        cons_id: string,
        limit: number = 50
    ): Promise<Message[]> {
        try {
            // 拼接参数
            const params = new URLSearchParams({
                cons_id: cons_id,
                limit: limit.toString()
            });
            // 使用封装好的this.request
            const response = await this.request<any>(`${this.baseUrl}/messages?${params}`);
            
            if (response && response.status == 'failed') {
                const errorMsg = response.messages || '未知错误';
                throw new Error(`获取对话失败：${errorMsg}`);
            }
            console.log(`loadMessages is `, response.messages)
            // 4. 返回核心数据 (假设后端返回结构是 { status: 'success', message: [...] })
            

            const processedMessages = response.messages.map((raw: any) => {
            let extractedContent = "";
            let extractedThinking = "";

            if (Array.isArray(raw.content)) {
                raw.content.forEach((part: any) => {
                if (part.type === "thinking") {
                    extractedThinking += part.thinking;
                } else if (part.type === "text") {
                    extractedContent += part.text;
                } else if (part.type === "tool_use") {
                    // 工具调用通常不直接展示给用户，或者转为 JSON 文本
                    extractedContent += `\n[系统执行工具: ${part.name}]`;
                }
                });
            } else {
                extractedContent = raw.content;
            }

            return {
                ...raw,
                content: extractedContent || "解析中...", // 确保 content 始终是字符串
                thinking: extractedThinking,           // 将思考过程单独保存
                created_at: new Date(raw.created_at)   // 顺便转换时间格式
            } as Message;
            });

            return processedMessages;

            // return response.messages as Message[];
        } catch (err) {
            // 统一错误处理，抛出自定义信息
            const errorMsg = err instanceof Error 
                ? `加载对话列表失败：${err.message}` 
                : '加载对话列表失败：未知错误';
            console.error(errorMsg);
            throw new Error(errorMsg); // 抛出错误，让组件层捕获
        }
    }
    
    async postStream<T>(url: string, data: T, onChunk: (chunk: string) => void) {
        const response = await fetch(`${this.baseUrl}/${url}`, {
            method: 'POST',
            headers: this.getHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify(data),
        })

        // 统一处理 401 (保持登录状态一致性)
        if (response.status === 401) {
            localStorage.removeItem('token');
            throw new Error('会话已过期');
        }

        if (!response.body) return;

        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        if (!reader) return
        
        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            
            const words = decoder.decode(value);
            // const words = chunk.replace("data: ", "")
            console.log("word is ", words)
            if (words) {
                onChunk(words); // 通过回调函数实时返回数据块
            }
        }
    }

    /**
     * 用户注册接口
     * @param userData 符合 UserCreate 结构的用户信息
     * @returns 返回 UserPublic 结构的 Promise
     */
    async register(userData: UserCreate): Promise<UserPublic> {
        const response = await fetch(`${this.baseUrl}/users`, { // 假设路由前缀是 /users
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(userData),
        });

        if (!response.ok) {
            // 解析 FastAPI 抛出的 HTTPException 错误信息
            const errorDetail = await response.json();
            throw new Error(errorDetail.detail || 'Registration failed');
        }

        return response.json();
    }

    async login(username: string, password: string): Promise<Token> {
        // 1. 准备 Form Data (FastAPI OAuth2 必须)
        const formData = new URLSearchParams();
        formData.append('username', username);
        formData.append('password', password);

        const response = await fetch(`${this.baseUrl}/login/access-token`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: formData,
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Login failed');
        }

        const data: Token = await response.json();
        
        // 2. 实现登录保持：存入本地存储
        localStorage.setItem('token', data.access_token);
        
        return data;
    }

    async getMe(): Promise<UserPublic> {
        // 直接调用内部的 this.request
        return this.request<UserPublic>(`${this.baseUrl}/users/me`);
    }

    // 辅助方法：获取 Token
    getToken(): string | null {
        return localStorage.getItem('token');
    }

    // 退出登录
    logout(): void {
        localStorage.removeItem('token');
        // window.location.href = '/login'; // 或跳转到首页
    }
}

export const smartTr = new SmartTrService();