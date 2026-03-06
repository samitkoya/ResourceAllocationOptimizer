import axios from 'axios';

const API_URL = 'http://127.0.0.1:8000';

export interface Panchayat {
    panchayat_id: string;
    name: string;
    population: number;
    rural_classification: boolean;
}

export interface RequestData {
    request_id: string;
    panchayat_id: string;
    amount_requested: number;
    purpose: string;
    urgency_level?: string;
}

export interface Solution {
    solution_id: string;
    allocations: Record<string, number>;
    impact_score?: number;
    equity_score?: number;
    efficiency_score?: number;
    approval_date?: string;
}

export interface BiasReport {
    gini_coefficient: number;
    disparate_impact_ratio: number;
    demographic_parity_difference: number;
    rural_allocation_percentage: number;
    flagged: boolean;
}

export interface Explanation {
    solution_id: string;
    text: string;
    agent_contributions: Record<string, number>;
}

export interface AllocationPayload {
    solutions: Solution[];
    explanations: Explanation[];
    bias_metrics: BiasReport;
    agent_rationales: Record<string, string>;
    negotiation_rounds: number;
    converged: boolean;
}

export const api = {
    getStates: async (): Promise<string[]> => {
        const res = await axios.get(`${API_URL}/states`);
        return res.data;
    },

    getPanchayats: async (state: string = "ALL"): Promise<Panchayat[]> => {
        const res = await axios.get(`${API_URL}/panchayats?state=${state}`);
        return res.data;
    },

    getRequests: async (state: string = "ALL"): Promise<RequestData[]> => {
        const res = await axios.get(`${API_URL}/requests?state=${state}`);
        return res.data;
    },

    createRequest: async (request: Omit<RequestData, 'request_id'>) => {
        const res = await axios.post(`${API_URL}/requests`, request);
        return res.data;
    },

    getSolutions: async (): Promise<Solution[]> => {
        const res = await axios.get(`${API_URL}/solutions`);
        return res.data;
    },

    getLatestSolution: async (): Promise<Solution | null> => {
        const solutions = await api.getSolutions();
        if (!solutions || solutions.length === 0) return null;
        return solutions[solutions.length - 1];
    },

    getBiasReport: async (solutionId: string): Promise<BiasReport> => {
        const res = await axios.get(`${API_URL}/bias/${solutionId}`);
        return res.data;
    },

    getExplanation: async (solutionId: string): Promise<Explanation> => {
        const res = await axios.get(`${API_URL}/explain/${solutionId}`);
        return res.data;
    },

    runAllocation: async (budget: number, state: string = "ALL"): Promise<AllocationPayload> => {
        const panchayats = await api.getPanchayats(state);
        const pIds = panchayats.map(p => p.panchayat_id);
        const payload = {
            panchayat_ids: pIds,
            budget: {
                total_amount: budget,
                fiscal_year: "2025-26"
            },
            alpha: 0.4,
            beta: 0.35,
            gamma: 0.25,
            max_negotiation_rounds: 5
        };
        const res = await axios.post(`${API_URL}/allocate`, payload);
        return res.data;
    }
};
