import { useEffect, useState } from 'react';
import { Package, AlertTriangle, DollarSign, TrendingUp } from 'lucide-react';
import { inventoryService } from '@/services/inventory.service';
import { productService } from '@/services/product.service';
import type { InventoryReport, Product } from '@/types';
import { formatCurrency, formatNumber } from '@/lib/utils';

export function Dashboard() {
  const [report, setReport] = useState<InventoryReport | null>(null);
  const [lowStockProducts, setLowStockProducts] = useState<Product[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    try {
      const [reportData, lowStockData] = await Promise.all([
        inventoryService.getReport(),
        productService.getLowStock(0, 5),
      ]);
      setReport(reportData);
      setLowStockProducts(lowStockData);
    } catch (error) {
      console.error('Error loading dashboard:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const stats = [
    {
      title: 'Total Productos',
      value: report?.total_products || 0,
      icon: Package,
      color: 'bg-blue-500',
    },
    {
      title: 'Valor del Inventario',
      value: formatCurrency(report?.total_stock_value || 0),
      icon: DollarSign,
      color: 'bg-green-500',
    },
    {
      title: 'Stock Bajo',
      value: report?.low_stock_count || 0,
      icon: AlertTriangle,
      color: 'bg-yellow-500',
    },
    {
      title: 'Sin Stock',
      value: report?.out_of_stock_count || 0,
      icon: TrendingUp,
      color: 'bg-red-500',
    },
  ];

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <div key={stat.title} className="card">
              <div className="flex items-center">
                <div className={`p-3 rounded-lg ${stat.color} bg-opacity-10`}>
                  <Icon className={`w-6 h-6 ${stat.color.replace('bg-', 'text-')}`} />
                </div>
                <div className="ml-4">
                  <p className="text-sm text-gray-500">{stat.title}</p>
                  <p className="text-2xl font-bold text-gray-900">{stat.value}</p>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Low stock products */}
      <div className="card">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">
          Productos con Stock Bajo
        </h2>
        {lowStockProducts.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200">
                  <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">SKU</th>
                  <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Producto</th>
                  <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Stock Actual</th>
                  <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Mínimo</th>
                </tr>
              </thead>
              <tbody>
                {lowStockProducts.map((product) => (
                  <tr key={product.id} className="border-b border-gray-100">
                    <td className="py-3 px-4 text-sm text-gray-900">{product.sku}</td>
                    <td className="py-3 px-4 text-sm text-gray-900">{product.name}</td>
                    <td className="py-3 px-4">
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">
                        {product.quantity}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-sm text-gray-500">{product.min_stock_level}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-gray-500 text-center py-8">
            No hay productos con stock bajo
          </p>
        )}
      </div>

      {/* Recent movements */}
      <div className="card">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">
          Movimientos Recientes
        </h2>
        {report?.recent_movements && report.recent_movements.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200">
                  <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Fecha</th>
                  <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Producto</th>
                  <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Tipo</th>
                  <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Cantidad</th>
                </tr>
              </thead>
              <tbody>
                {report.recent_movements.map((movement) => (
                  <tr key={movement.id} className="border-b border-gray-100">
                    <td className="py-3 px-4 text-sm text-gray-500">
                      {new Date(movement.created_at).toLocaleDateString()}
                    </td>
                    <td className="py-3 px-4 text-sm text-gray-900">
                      {movement.product?.name || `Producto #${movement.product_id}`}
                    </td>
                    <td className="py-3 px-4">
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                        movement.movement_type === 'in' 
                          ? 'bg-green-100 text-green-800'
                          : movement.movement_type === 'out'
                          ? 'bg-red-100 text-red-800'
                          : 'bg-yellow-100 text-yellow-800'
                      }`}>
                        {movement.movement_type === 'in' && 'Entrada'}
                        {movement.movement_type === 'out' && 'Salida'}
                        {movement.movement_type === 'adjustment' && 'Ajuste'}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-sm text-gray-900">
                      {formatNumber(Math.abs(movement.quantity))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-gray-500 text-center py-8">
            No hay movimientos recientes
          </p>
        )}
      </div>
    </div>
  );
}
