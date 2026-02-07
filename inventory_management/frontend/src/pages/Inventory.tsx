import { useEffect, useState } from 'react';
import { Plus, Minus, AlertTriangle, Package, TrendingUp, TrendingDown, Activity } from 'lucide-react';
import { inventoryService } from '@/services/inventory.service';
import type { InventoryMovement, InventoryReport } from '@/types';
import { formatCurrency, formatNumber, formatDate } from '@/lib/utils';
import { useAuthStore } from '@/store/authStore';

export function Inventory() {
  const [movements, setMovements] = useState<InventoryMovement[]>([]);
  const [report, setReport] = useState<InventoryReport | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const { user } = useAuthStore();
  const canEdit = user?.role === 'admin' || user?.role === 'manager';

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [movementsData, reportData] = await Promise.all([
        inventoryService.getRecentMovements(20),
        inventoryService.getReport(),
      ]);
      setMovements(movementsData);
      setReport(reportData);
    } catch (error) {
      console.error('Error loading inventory data:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const getMovementIcon = (type: string) => {
    switch (type) {
      case 'in':
        return <TrendingUp className="w-4 h-4 text-green-600" />;
      case 'out':
        return <TrendingDown className="w-4 h-4 text-red-600" />;
      case 'adjustment':
        return <Activity className="w-4 h-4 text-yellow-600" />;
      default:
        return <Package className="w-4 h-4 text-gray-600" />;
    }
  };

  const getMovementTypeLabel = (type: string) => {
    switch (type) {
      case 'in':
        return 'Entrada';
      case 'out':
        return 'Salida';
      case 'adjustment':
        return 'Ajuste';
      case 'transfer':
        return 'Transferencia';
      default:
        return type;
    }
  };

  const getMovementTypeClass = (type: string) => {
    switch (type) {
      case 'in':
        return 'bg-green-100 text-green-800';
      case 'out':
        return 'bg-red-100 text-red-800';
      case 'adjustment':
        return 'bg-yellow-100 text-yellow-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <h1 className="text-2xl font-bold text-gray-900">Inventario</h1>
        {canEdit && (
          <div className="flex gap-2">
            <button className="btn-primary flex items-center justify-center gap-2">
              <Plus className="w-5 h-5" />
              Entrada
            </button>
            <button className="btn-secondary flex items-center justify-center gap-2">
              <Minus className="w-5 h-5" />
              Salida
            </button>
          </div>
        )}
      </div>

      {/* Stats */}
      {report && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="card">
            <div className="flex items-center gap-3">
              <div className="p-3 bg-blue-100 rounded-lg">
                <Package className="w-6 h-6 text-blue-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500">Total Productos</p>
                <p className="text-2xl font-bold text-gray-900">{formatNumber(report.total_products)}</p>
              </div>
            </div>
          </div>
          <div className="card">
            <div className="flex items-center gap-3">
              <div className="p-3 bg-green-100 rounded-lg">
                <TrendingUp className="w-6 h-6 text-green-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500">Valor Total</p>
                <p className="text-2xl font-bold text-gray-900">{formatCurrency(report.total_stock_value)}</p>
              </div>
            </div>
          </div>
          <div className="card">
            <div className="flex items-center gap-3">
              <div className="p-3 bg-yellow-100 rounded-lg">
                <AlertTriangle className="w-6 h-6 text-yellow-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500">Stock Bajo</p>
                <p className="text-2xl font-bold text-gray-900">{formatNumber(report.low_stock_count)}</p>
              </div>
            </div>
          </div>
          <div className="card">
            <div className="flex items-center gap-3">
              <div className="p-3 bg-red-100 rounded-lg">
                <Package className="w-6 h-6 text-red-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500">Sin Stock</p>
                <p className="text-2xl font-bold text-gray-900">{formatNumber(report.out_of_stock_count)}</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Recent Movements */}
      <div className="card">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Movimientos Recientes</h2>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Fecha</th>
                <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Producto</th>
                <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Tipo</th>
                <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Cantidad</th>
                <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Stock Anterior</th>
                <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Stock Nuevo</th>
                <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Notas</th>
              </tr>
            </thead>
            <tbody>
              {movements.map((movement) => (
                <tr key={movement.id} className="border-b border-gray-100 hover:bg-gray-50">
                  <td className="py-3 px-4 text-sm text-gray-500">
                    {formatDate(movement.created_at)}
                  </td>
                  <td className="py-3 px-4 text-sm text-gray-900">
                    {movement.product?.name || `Producto #${movement.product_id}`}
                  </td>
                  <td className="py-3 px-4">
                    <div className="flex items-center gap-2">
                      {getMovementIcon(movement.movement_type)}
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${getMovementTypeClass(movement.movement_type)}`}>
                        {getMovementTypeLabel(movement.movement_type)}
                      </span>
                    </div>
                  </td>
                  <td className="py-3 px-4 text-sm text-gray-900">
                    {formatNumber(movement.quantity)}
                  </td>
                  <td className="py-3 px-4 text-sm text-gray-500">
                    {formatNumber(movement.previous_quantity)}
                  </td>
                  <td className="py-3 px-4 text-sm text-gray-900">
                    {formatNumber(movement.new_quantity)}
                  </td>
                  <td className="py-3 px-4 text-sm text-gray-500">
                    {movement.notes || '-'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {movements.length === 0 && (
          <div className="text-center py-8 text-gray-500">
            No se encontraron movimientos
          </div>
        )}
      </div>
    </div>
  );
}
