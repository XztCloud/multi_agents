import { smartTr } from "@/api/smartTrService";
import { FormEvent, useContext, useEffect, useState } from "react";
import { AuthContext } from '@/contexts/authContext';
import { Agent, AgentCreate, AgentListResponse, AgentStatus, DialogueStyle } from "@/types/data";
import { render } from "react-dom";
import { p } from "framer-motion/client";


interface PaginationState {
  page: number;
  pageSize: number;
  total: number;
}

interface SearchForm {
    name: string;
    status: string;
    role: string;
}


const ConsolePage: React.FC = () => {
    const [useAgentIdx, setUseAgentIdx] = useState(0);
    const [isLoading, setIsLoading] = useState<boolean>(true);
    const [pageination, setPageination] = useState<PaginationState>({
        page:1,
        pageSize: 20,
        total: 0,
    });
    const [searchForm, setSearchForm] = useState<SearchForm>({
        name:'',
        status:'',
        role:'',
    });
    // 添加错误状态
    const [error, setError] = useState<string|null>(null)
    const { logout } = useContext(AuthContext);

    const [agents, setAgents] = useState<Agent[] | null>(null);

    useEffect(() => {
        const fetchData = async () => {
            try {
                setIsLoading(true);
                const data = await smartTr.loadAgents({
                    skip: (pageination.page - 1) * pageination.pageSize,
                    limit: pageination.pageSize,
                    name: searchForm.name|| undefined,
                    status: searchForm.status || undefined,
                    role: searchForm.role || undefined,
                });
                console.log('data is ', data);
                setAgents(data.items);
                setPageination(prev => ({
                    ...prev,
                    total:data.total
                }));
                setError(null);
            } catch (err) {
                console.error('catch error:', err);
                setError(err instanceof Error ? err.message : '加载失败');
                logout();
            } finally {
                setIsLoading(false);
            }
        }
        fetchData();
    }, []);

    console.log('welcome to console page.')


    const defaultFormData = (): AgentCreate => ({
        name: '',
        role: 'ai assistant',
        emoji: '🤖',
        color: '#409EFF',
        description: '',
        expertise_domain: '',
        dialogue_style: DialogueStyle.FORMAL,
        vibe: 'friendly',
        avatar_url: '',
        status: AgentStatus.IDLE,
        model_name: 'gpt-3.5-turbo',
        temperature: 0.1,
        api_endpoint: '',
        api_key: '',
        max_context_length: 8192,
        trigger_tokens: 20480,
        keep_tokens: 4096,
        max_iterations: 40,
        timeout_seconds: 300,
        retry_count: 3,
        system_prompt: '',
        tools: '[]',
        skills: '[]',
    })

    const [newAgent, setNewAgent] = useState<AgentCreate>(defaultFormData())

    
    const handleSubmit = async (e: React.FormEvent) => {
        // 1. 阻止网页的默认刷新行为（非常重要！）
        e.preventDefault();
        await smartTr.createAgent(newAgent)
    }



    return (
        <div style={{ padding: '40px', maxWidth: '1200px' }}>
            <h2>Agent列表</h2>
            <table style={{ width: '100%', borderCollapse: 'collapse', marginTop: '10px' }}>
                <thead>
                <tr style={{ backgroundColor: '#f2f2f2', textAlign: 'left' }}>
                    <th style={cellStyle}>ID</th>
                    <th style={cellStyle}>姓名</th>
                    <th style={cellStyle}>角色</th>
                    <th style={cellStyle}>emoji</th>
                    <th style={cellStyle}>description</th>
                    <th style={cellStyle}>dialogue_style</th>
                    <th style={cellStyle}>status</th>
                    <th style={cellStyle}>model_name</th>
                    <th style={cellStyle}>temperature</th>
                    <th style={cellStyle}>api_endpoint</th>
                    <th style={cellStyle}>api_key</th>
                    <th style={cellStyle}>max_context_length</th>
                    <th style={cellStyle}>trigger_tokens</th>
                    <th style={cellStyle}>keep_tokens</th>
                    <th style={cellStyle}>max_iterations</th>
                    <th style={cellStyle}>timeout_seconds</th>
                    <th style={cellStyle}>retry_count</th>
                    <th style={cellStyle}>skills</th>
                    <th style={cellStyle}>system_prompt</th>
                </tr>
                </thead>
                <tbody>
                {/* 3. 使用 map 循环渲染数据行 */}
                {agents?.map((agent) => (
                    <tr key={agent.id} style={{ borderBottom: '1px solid #ddd' }}>
                    <td style={cellStyle}>{agent.id}</td>
                    <td style={cellStyle}>{agent.name}</td>
                    <td style={cellStyle}>{agent.role}</td>
                    <td style={cellStyle}>{agent.emoji}</td>
                    <td style={cellStyle}>{agent.description}</td>
                    <td style={cellStyle}>{agent.dialogue_style}</td>
                    <td style={cellStyle}>{agent.status}</td>
                    <td style={cellStyle}>{agent.model_name}</td>
                    <td style={cellStyle}>{agent.temperature}</td>
                    <td style={cellStyle}>{agent.api_endpoint}</td>
                    <td style={cellStyle}>{agent.api_key}</td>
                    <td style={cellStyle}>{agent.max_context_length}</td>
                    <td style={cellStyle}>{agent.trigger_tokens}</td>
                    <td style={cellStyle}>{agent.keep_tokens}</td>
                    <td style={cellStyle}>{agent.max_iterations}</td>
                    <td style={cellStyle}>{agent.timeout_seconds}</td>
                    <td style={cellStyle}>{agent.retry_count}</td>
                    <td style={cellStyle}>{agent.skills}</td>
                    <td style={cellStyle}>{agent.system_prompt}</td>
                </tr>
                ))}
                </tbody>
            </table>
            <h3>编辑Agent信息（对象结构）</h3>
            <form onSubmit={handleSubmit} style={{ padding: '20px', maxWidth: '1200px' }}>
                {/* 学号输入框：只改变 idCard 字段 */}
                <div style={{ marginBottom: '10px' }}>
                    <label>name：</label>
                    <input 
                    type="text" 
                    value={newAgent.name} 
                    onChange={(e) => setNewAgent({
                        ...newAgent,            // 复制原对象的所有字段（保证 name 和 dream 不丢）
                        name: e.target.value  // 用新值覆盖掉旧的 idCard
                    })} 
                    />
                </div>

                {/* 姓名输入框：只改变 name 字段 */}
                <div style={{ marginBottom: '10px' }}>
                    <label>role：</label>
                    <input 
                    type="text" 
                    value={newAgent.role} 
                    onChange={(e) => setNewAgent({
                        ...newAgent,            // 复制原对象
                        role: e.target.value    // 只修改 name
                    })} 
                    />
                </div>

                {/* 理想输入框：只改变 dream 字段 */}
                <div style={{ marginBottom: '10px' }}>
                    <label>emoji：</label>
                    <input 
                    value={newAgent.emoji} 
                    onChange={(e) => setNewAgent({
                        ...newAgent,            // 复制原对象
                        emoji: e.target.value   // 只修改 dream
                    })} 
                    />
                </div>

                <div style={{ marginBottom: '10px' }}>
                    <label>color：</label>
                    <input 
                    value={newAgent.color} 
                    onChange={(e) => setNewAgent({
                        ...newAgent,            // 复制原对象
                        color: e.target.value   // 只修改 dream
                    })} 
                    />
                </div>

                <div style={{ 
                width: '100%',          // 100% 宽度，充满外层 div 的宽度
                boxSizing: 'border-box',// 加上这个，防止边框导致宽度溢出
                minHeight: '80px',      // 设定一个初始的最小高度
                padding: '8px',         // 加点内边距，打字更舒适
                resize: 'vertical'      // 只允许用户上下拉伸高度，禁止左右拉伸破坏布局
                }}>
                    <label>description：</label>
                    <textarea style={{ width: '500px' }}
                    value={newAgent.description} 
                    onChange={(e) => setNewAgent({
                        ...newAgent,            // 复制原对象
                        description: e.target.value   // 只修改 dream
                    })} 
                    />
                </div>

                <div style={{ marginBottom: '10px' }}>
                    <label>model_name：</label>
                    <input 
                    value={newAgent.model_name} 
                    onChange={(e) => setNewAgent({
                        ...newAgent,            // 复制原对象
                        model_name: e.target.value   // 只修改 dream
                    })} 
                    />
                </div>

                <div style={{ marginBottom: '10px' }}>
                    <label>api_endpoint</label>
                    <input 
                    value={newAgent.api_endpoint} 
                    onChange={(e) => setNewAgent({
                        ...newAgent,            // 复制原对象
                        api_endpoint: e.target.value   // 只修改 dream
                    })} 
                    />
                </div>

                <div style={{ marginBottom: '10px' }}>
                    <label>api_key</label>
                    <input 
                    value={newAgent.api_key} 
                    onChange={(e) => setNewAgent({
                        ...newAgent,            // 复制原对象
                        api_key: e.target.value   // 只修改 dream
                    })} 
                    />
                </div>

                <div style={{ marginBottom: '10px' }}>
                    <label>temperature</label>
                    <input 
                    value={newAgent.temperature} 
                    onChange={(e) => setNewAgent({
                        ...newAgent,            // 复制原对象
                        temperature: parseFloat(e.target.value) || 0// 只修改 dream
                    })} 
                    />
                </div>

                <div style={{ marginBottom: '10px' }}>
                    <label>max_context_length</label>
                    <input 
                    value={newAgent.max_context_length} 
                    onChange={(e) => setNewAgent({
                        ...newAgent,            // 复制原对象
                        max_context_length: parseInt(e.target.value) || 0// 只修改 dream
                    })} 
                    />
                </div>

                <div style={{ marginBottom: '10px' }}>
                    <label>trigger_tokens</label>
                    <input 
                    value={newAgent.trigger_tokens} 
                    onChange={(e) => setNewAgent({
                        ...newAgent,            // 复制原对象
                        trigger_tokens: parseInt(e.target.value) || 0// 只修改 dream
                    })} 
                    />
                </div>

                <div style={{ marginBottom: '10px' }}>
                    <label>keep_tokens</label>
                    <input 
                    value={newAgent.keep_tokens} 
                    onChange={(e) => setNewAgent({
                        ...newAgent,            // 复制原对象
                        keep_tokens: parseInt(e.target.value) || 0// 只修改 dream
                    })} 
                    />
                </div>

                <div style={{ marginBottom: '10px' }}>
                    <label>max_iterations</label>
                    <input 
                    value={newAgent.max_iterations} 
                    onChange={(e) => setNewAgent({
                        ...newAgent,            // 复制原对象
                        max_iterations: parseInt(e.target.value) || 0// 只修改 dream
                    })} 
                    />
                </div>


                <div style={{ marginBottom: '10px' }}>
                    <label>retry_count</label>
                    <input 
                    value={newAgent.retry_count} 
                    onChange={(e) => setNewAgent({
                        ...newAgent,            // 复制原对象
                        retry_count: parseInt(e.target.value) || 0// 只修改 dream
                    })} 
                    />
                </div>

                <div style={{ marginBottom: '10px' }}>
                    <label>skills (多个技能请用逗号隔开)：</label>
                    <input 
                        type="text"
                        // 🌟 显示给用户看时，把数组用逗号拼接成一个字符串展示出来
                        value={(() => {
                            try {
                                // 如果 skills 有值且是 JSON 字符串，解析它
                                const arr = newAgent.skills ? JSON.parse(newAgent.skills) : [];
                                return Array.isArray(arr) ? arr.join(',') : '';
                            } catch (e) {
                                // 容错处理：如果解析失败，直接显示原文本
                                return newAgent.skills || '';
                            }
                        })()} 
                        onChange={(e) => {
                            const inputValue = e.target.value;
    
                            // 如果用户清空了输入框，存入字符串形式的空数组 "[]"
                            if (inputValue.trim() === '') {
                                setNewAgent({ ...newAgent, skills: '[]' });
                                return;
                            }

                            // 用户打字时：用逗号切开，去除每个元素的空格，再转成满足后端的 JSON 字符串
                            const newArray = inputValue.split(/[,，]/).map(item => item.trim());
                            
                            setNewAgent({
                                ...newAgent,            
                                skills: JSON.stringify(newArray)
                            });
                        }} 
                        placeholder="例如: 聊天,翻译,搜索"
                        style={{ width: '300px', padding: '5px' }}
                    />
                </div>

                <div style={{ marginBottom: '10px' }}>
                    <label>system_prompt</label>
                    <textarea  style={{ width: '1200px' }}
                    value={newAgent.system_prompt} 
                    onChange={(e) => setNewAgent({
                        ...newAgent,            // 复制原对象
                        system_prompt: e.target.value // 只修改 dream
                    })} 
                    />
                </div>
                
                {/* 🌟 核心：在最底部放置提交按钮 */}
                <div style={{ 
                marginTop: '30px', 
                paddingTop: '20px', 
                borderTop: '1px solid #eee',
                display: 'flex',
                justifyContent: 'flex-end' // 让按钮靠右对齐，符合网页习惯
                }}>
                    <button 
                        type="submit" // 🌟 必须是 type="submit" 才能触发 form 的 onSubmit
                        style={{
                        background: '#409EFF', // 呼应你默认数据里的蓝颜色
                        color: '#fff',
                        border: 'none',
                        padding: '10px 24px',
                        borderRadius: '4px',
                        fontSize: '16px',
                        fontWeight: 'bold',
                        cursor: 'pointer',
                        boxShadow: '0 2px 4px rgba(64, 159, 255, 0.2)',
                        transition: 'all 0.2s'
                        }}
                        // 简单写个鼠标悬停的小变色（可选）
                        onMouseOver={(e) => (e.currentTarget.style.background = '#66b1ff')}
                        onMouseOut={(e) => (e.currentTarget.style.background = '#409EFF')}
                    >
                        立即创建智能体
                    </button>
                </div>

            </form>
            {/* 实时查看数据结构的变化 */}
            <h4 style={{ marginTop: '20px' }}>后台变量 formData 的实时数据：</h4>
            <pre style={{ background: '#f5f5f5', padding: '10px', borderRadius: '4px' }}>
                {JSON.stringify(newAgent, null, 2)}
            </pre>


        </div>
    )
}

// 简单的内联样式对象
const cellStyle: React.CSSProperties = {
  padding: '12px',
  border: '1px solid #ddd',
};

export default ConsolePage;