import api from '@/lib/api';
import type { InventoryMovement, InventoryReport } from '@/types';

export const inventoryService = {
  async getMovements(skip = 0, limit = 100, productId?: number): Promise<InventoryMovement[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (productId) params.append('product_id', String(productId));
    
    const response = await api.get<InventoryMovement[]>(`/inventory/movements?${params}`);
    return response.data;
  },

  async getRecentMovements(limit = 10): Promise<InventoryMovement[]> {
    const response = await api.get<InventoryMovement[]>(`/inventory/movements/recent?limit=${limit}`);
    return response.data;
  },

  async addStock(
    productId: number,
    quantity: number,
    unitCost?: number,
    referenceNumber?: string,
    notes?: string
  ): Promise<InventoryMovement> {
    const params = new URLSearchParams({
      product_id: String(productId),
      quantity: String(quantity),
    });
    if (unitCost) params.append('unit_cost', String(unitCost));
    if (referenceNumber) params.append('reference_number', referenceNumber);
    if (notes) params.append('notes', notes);

    const response = await api.post<InventoryMovement>(`/inventory/stock-in?${params}`);
    return response.data;
  },

  async removeStock(
    productId: number,
    quantity: number,
    referenceNumber?: string,
    notes?: string
  ): Promise<InventoryMovement> {
    const params = new URLSearchParams({
      product_id: String(productId),
      quantity: String(quantity),
    });
    if (referenceNumber) params.append('reference_number', referenceNumber);
    if (notes) params.append('notes', notes);

    const response = await api.post<InventoryMovement>(`/inventory/stock-out?${params}`);
    return response.data;
  },

  async adjustStock(
    productId: number,
    newQuantity: number,
    reason: string,
    unitCost?: number
  ): Promise<InventoryMovement> {
    const response = await api.post<InventoryMovement>('/inventory/adjust', {
      product_id: productId,
      new_quantity: newQuantity,
      reason,
      unit_cost: unitCost,
    });
    return response.data;
  },

  async getReport(): Promise<InventoryReport> {
    const response = await api.get<InventoryReport>('/inventory/report/summary');
    return response.data;
  },

  async getProductSummary(productId: number): Promise<{
    current_quantity: number;
    stock_value: number;
    total_in: number;
    total_out: number;
    net_movement: number;
  }> {
    const response = await api.get(`/inventory/product/${productId}/summary`);
    return response.data;
  },
};
