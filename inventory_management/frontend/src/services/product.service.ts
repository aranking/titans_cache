import api from '@/lib/api';
import type { Product, ProductCreate } from '@/types';

export const productService = {
  async getAll(skip = 0, limit = 100, categoryId?: number): Promise<Product[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (categoryId) params.append('category_id', String(categoryId));
    
    const response = await api.get<Product[]>(`/products/?${params}`);
    return response.data;
  },

  async getById(id: number): Promise<Product> {
    const response = await api.get<Product>(`/products/${id}`);
    return response.data;
  },

  async search(query: string, skip = 0, limit = 100): Promise<Product[]> {
    const params = new URLSearchParams({ query, skip: String(skip), limit: String(limit) });
    const response = await api.get<Product[]>(`/products/search?${params}`);
    return response.data;
  },

  async getLowStock(skip = 0, limit = 100): Promise<Product[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    const response = await api.get<Product[]>(`/products/low-stock?${params}`);
    return response.data;
  },

  async getOutOfStock(skip = 0, limit = 100): Promise<Product[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    const response = await api.get<Product[]>(`/products/out-of-stock?${params}`);
    return response.data;
  },

  async create(product: ProductCreate): Promise<Product> {
    const response = await api.post<Product>('/products/', product);
    return response.data;
  },

  async update(id: number, product: Partial<ProductCreate>): Promise<Product> {
    const response = await api.put<Product>(`/products/${id}`, product);
    return response.data;
  },

  async delete(id: number): Promise<void> {
    await api.delete(`/products/${id}`);
  },
};
