import api from '@/lib/api';
import type { User } from '@/types';

export const userService = {
  async getAll(skip = 0, limit = 100): Promise<User[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    const response = await api.get<User[]>(`/users/?${params}`);
    return response.data;
  },

  async getById(id: number): Promise<User> {
    const response = await api.get<User>(`/users/${id}`);
    return response.data;
  },

  async create(user: {
    email: string;
    username: string;
    full_name: string;
    password: string;
    role?: string;
    is_active?: boolean;
  }): Promise<User> {
    const response = await api.post<User>('/users/', user);
    return response.data;
  },

  async update(id: number, user: Partial<{
    email: string;
    username: string;
    full_name: string;
    role: string;
    is_active: boolean;
    password: string;
  }>): Promise<User> {
    const response = await api.put<User>(`/users/${id}`, user);
    return response.data;
  },

  async delete(id: number): Promise<void> {
    await api.delete(`/users/${id}`);
  },
};
