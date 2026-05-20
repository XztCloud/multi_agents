import { smartTr } from "@/api/smartTrService";
import { useContext, useEffect, useState } from "react";
import { AuthContext } from '@/contexts/authContext';
import { Agent, AgentListResponse } from "@/types/data";
import { render } from "react-dom";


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

    return (
        <div>
            <p>你好</p>
            <input v-model="text"></input>
        </div>
    )
}

export default ConsolePage;