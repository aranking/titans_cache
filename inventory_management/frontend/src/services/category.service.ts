import api from '@/lib/api';
import type { Category } from '@/types';

export const categoryService = {
  async getAll(skip = 0, limit = 100, rootOnly = false): Promise<Category[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (rootOnly) params.append('root_only', 'true');
    
    const response = await api.get<Category[]>(`/categories/?${params}`);
    return response.data;
  },

  async getById(id: number): Promise<Category> {
    const response = await api.get<Category>(`/categories/${id}`);
    return response.data;
  },

  async getSubcategories(parentId: number): Promise<Category[]> {
    const response = await api.get<Category[]>(`/categories/${parentId}/subcategories`);
    return response.data;
  },

  async create(category: { name: string; description?: string; parent_id?: number }): Promise<Category> {
    const response = await api.post<Category>('/categories/', category);
    return response.data;
  },

  async update(id: number, category: Partial<{ name: string; description?: string; parent_id?: number }>): Promise<Category> {
    const response = await api.put<Category>(`/categories/${id}`, category);
    return response.data;
  },

  async delete(id: number): Promise<void> {
    await api.delete(`/categories/${id}`);
  },
};
