import { useEffect, useState } from 'react';
import { Plus, Edit, Trash2 } from 'lucide-react';
import { categoryService } from '@/services/category.service';
import type { Category } from '@/types';
import { useAuthStore } from '@/store/authStore';

export function Categories() {
  const [categories, setCategories] = useState<Category[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const { user } = useAuthStore();
  const canEdit = user?.role === 'admin' || user?.role === 'manager';

  useEffect(() => {
    loadCategories();
  }, []);

  const loadCategories = async () => {
    try {
      const data = await categoryService.getAll();
      setCategories(data);
    } catch (error) {
      console.error('Error loading categories:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('¿Estás seguro de eliminar esta categoría?')) return;
    try {
      await categoryService.delete(id);
      loadCategories();
    } catch (error) {
      console.error('Error deleting category:', error);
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
        <h1 className="text-2xl font-bold text-gray-900">Categorías</h1>
        {canEdit && (
          <button className="btn-primary flex items-center justify-center gap-2">
            <Plus className="w-5 h-5" />
            Nueva Categoría
          </button>
        )}
      </div>

      <div className="card">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Nombre</th>
                <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Descripción</th>
                <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Categoría Padre</th>
                {canEdit && <th className="text-left py-3 px-4 text-sm font-medium text-gray-500">Acciones</th>}
              </tr>
            </thead>
            <tbody>
              {categories.map((category) => (
                <tr key={category.id} className="border-b border-gray-100 hover:bg-gray-50">
                  <td className="py-3 px-4 text-sm text-gray-900">{category.name}</td>
                  <td className="py-3 px-4 text-sm text-gray-500">{category.description || '-'}</td>
                  <td className="py-3 px-4 text-sm text-gray-500">
                    {category.parent_id ? `ID: ${category.parent_id}` : '-'}
                  </td>
                  {canEdit && (
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-2">
                        <button className="p-1 text-blue-600 hover:text-blue-800">
                          <Edit className="w-4 h-4" />
                        </button>
                        <button 
                          onClick={() => handleDelete(category.id)}
                          className="p-1 text-red-600 hover:text-red-800"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {categories.length === 0 && (
          <div className="text-center py-8 text-gray-500">
            No se encontraron categorías
          </div>
        )}
      </div>
    </div>
  );
}
