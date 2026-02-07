// User types
export type UserRole = 'admin' | 'manager' | 'viewer';

export interface User {
  id: number;
  email: string;
  username: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  is_superuser: boolean;
  created_at: string;
  updated_at?: string;
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface Token {
  access_token: string;
  token_type: string;
  expires_in: number;
}

// Product types
export interface Product {
  id: number;
  sku: string;
  name: string;
  description?: string;
  category_id?: number;
  supplier_id?: number;
  cost_price: number;
  selling_price: number;
  quantity: number;
  min_stock_level: number;
  max_stock_level: number;
  unit_of_measure: string;
  is_active: boolean;
  created_at: string;
  updated_at?: string;
  category?: Category;
  supplier?: Supplier;
}

export interface ProductCreate {
  sku: string;
  name: string;
  description?: string;
  category_id?: number;
  supplier_id?: number;
  cost_price: number;
  selling_price: number;
  quantity: number;
  min_stock_level: number;
  max_stock_level: number;
  unit_of_measure: string;
  is_active?: boolean;
}

// Category types
export interface Category {
  id: number;
  name: string;
  description?: string;
  parent_id?: number;
  created_at: string;
  updated_at?: string;
}

// Supplier types
export interface Supplier {
  id: number;
  name: string;
  contact_person?: string;
  email?: string;
  phone?: string;
  address?: string;
  tax_id?: string;
  notes?: string;
  is_active: boolean;
  created_at: string;
  updated_at?: string;
}

// Inventory movement types
export type MovementType = 'in' | 'out' | 'adjustment' | 'transfer';

export interface InventoryMovement {
  id: number;
  product_id: number;
  user_id: number;
  movement_type: MovementType;
  quantity: number;
  unit_cost: number;
  total_cost: number;
  reference_number?: string;
  notes?: string;
  previous_quantity: number;
  new_quantity: number;
  created_at: string;
  product?: Product;
  user?: User;
}

// API response types
export interface ApiError {
  detail: string;
}

export interface InventoryReport {
  total_products: number;
  total_stock_value: number;
  low_stock_count: number;
  out_of_stock_count: number;
  recent_movements: InventoryMovement[];
}
