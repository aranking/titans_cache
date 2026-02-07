import api from '@/lib/api';
import type { Supplier } from '@/types';

export const supplierService = {
  async getAll(skip = 0, limit = 100, activeOnly = false): Promise<Supplier[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (activeOnly) params.append('active_only', 'true');
    
    const response = await api.get<Supplier[]>(`/suppliers/?${params}`);
    return response.data;
  },

  async getById(id: number): Promise<Supplier> {
    const response = await api.get<Supplier>(`/suppliers/${id}`);
    return response.data;
  },

  async search(query: string, skip = 0, limit = 100): Promise<Supplier[]> {
    const params = new URLSearchParams({ query, skip: String(skip), limit: String(limit) });
    const response = await api.get<Supplier[]>(`/suppliers/search?${params}`);
    return response.data;
  },

  async create(supplier: {
    name: string;
    contact_person?: string;
    email?: string;
    phone?: string;
    address?: string;
    tax_id?: string;
    notes?: string;
    is_active?: boolean;
  }): Promise<Supplier> {
    const response = await api.post<Supplier>('/suppliers/', supplier);
    return response.data;
  },

  async update(id: number, supplier: Partial<{
    name: string;
    contact_person?: string;
    email?: string;
    phone?: string;
    address?: string;
    tax_id?: string;
    notes?: string;
    is_active?: boolean;
  }>): Promise<Supplier> {
    const response = await api.put<Supplier>(`/suppliers/${id}`, supplier);
    return response.data;
  },

  async delete(id: number): Promise<void> {
    await api.delete(`/suppliers/${id}`);
  },
};
