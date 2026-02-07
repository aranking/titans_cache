# Inventory Management System

A comprehensive inventory management system built with Python, FastAPI, and SQLite. Features product tracking, stock control, category management, supplier management, and user authentication with role-based access control.

## Features

- **User Management**: Role-based access control (Admin, Manager, Viewer)
- **Product Management**: SKU tracking, pricing, stock levels
- **Category Management**: Hierarchical category organization
- **Supplier Management**: Supplier information and contact details
- **Inventory Tracking**: Stock movements (IN, OUT, Adjustments)
- **Low Stock Alerts**: Automatic detection of low stock products
- **RESTful API**: Complete API with automatic documentation
- **JWT Authentication**: Secure token-based authentication

## Architecture

The project follows Clean Architecture principles with clear separation of concerns:

```
inventory_management/
├── app/
│   ├── api/              # API layer (FastAPI routers)
│   ├── core/             # Security and exceptions
│   ├── models/           # SQLAlchemy database models
│   ├── repositories/     # Data access layer (Repository pattern)
│   ├── schemas/          # Pydantic validation models
│   ├── services/         # Business logic layer
│   ├── config.py         # Application configuration
│   ├── database.py       # Database configuration
│   ├── dependencies.py   # FastAPI dependencies
│   └── main.py           # Application entry point
├── requirements.txt      # Python dependencies
├── .env.example          # Environment variables template
└── README.md             # This file
```

## Quick Start

### 1. Installation

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copy environment file
cp .env.example .env

# Edit .env with your settings (optional for development)
```

### 3. Run the Application

```bash
# Run with uvicorn
uvicorn app.main:app --reload

# Or run directly
python -m app.main
```

The API will be available at `http://localhost:8000`

### 4. Access API Documentation

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Default Credentials

On first startup, an admin user is automatically created:

- **Username**: `admin`
- **Password**: `admin123`

**Important**: Change the default password in production!

## API Endpoints

### Authentication
- `POST /api/v1/auth/login` - Login and get access token
- `POST /api/v1/auth/register` - Register new user

### Users (Admin only)
- `GET /api/v1/users/` - List all users
- `GET /api/v1/users/me` - Get current user
- `GET /api/v1/users/{id}` - Get user by ID
- `POST /api/v1/users/` - Create user
- `PUT /api/v1/users/{id}` - Update user
- `DELETE /api/v1/users/{id}` - Delete user

### Products
- `GET /api/v1/products/` - List products
- `GET /api/v1/products/search` - Search products
- `GET /api/v1/products/low-stock` - Get low stock products
- `GET /api/v1/products/out-of-stock` - Get out of stock products
- `GET /api/v1/products/{id}` - Get product by ID
- `POST /api/v1/products/` - Create product (Manager/Admin)
- `PUT /api/v1/products/{id}` - Update product (Manager/Admin)
- `DELETE /api/v1/products/{id}` - Delete product (Manager/Admin)

### Categories
- `GET /api/v1/categories/` - List categories
- `GET /api/v1/categories/{id}` - Get category by ID
- `GET /api/v1/categories/{id}/subcategories` - Get subcategories
- `POST /api/v1/categories/` - Create category (Manager/Admin)
- `PUT /api/v1/categories/{id}` - Update category (Manager/Admin)
- `DELETE /api/v1/categories/{id}` - Delete category (Manager/Admin)

### Suppliers
- `GET /api/v1/suppliers/` - List suppliers
- `GET /api/v1/suppliers/search` - Search suppliers
- `GET /api/v1/suppliers/{id}` - Get supplier by ID
- `POST /api/v1/suppliers/` - Create supplier (Manager/Admin)
- `PUT /api/v1/suppliers/{id}` - Update supplier (Manager/Admin)
- `DELETE /api/v1/suppliers/{id}` - Delete supplier (Manager/Admin)

### Inventory
- `GET /api/v1/inventory/movements` - List inventory movements
- `GET /api/v1/inventory/movements/recent` - Get recent movements
- `POST /api/v1/inventory/stock-in` - Add stock (Manager/Admin)
- `POST /api/v1/inventory/stock-out` - Remove stock (Manager/Admin)
- `POST /api/v1/inventory/adjust` - Adjust stock (Manager/Admin)
- `GET /api/v1/inventory/report/summary` - Get inventory report
- `GET /api/v1/inventory/product/{id}/summary` - Get product stock summary

## User Roles

- **Admin**: Full access to all features
- **Manager**: Can manage products, categories, suppliers, and inventory
- **Viewer**: Read-only access to view products and inventory

## Example Usage

### Login
```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}'
```

### Create Product
```bash
curl -X POST "http://localhost:8000/api/v1/products/" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "sku": "LAPTOP-001",
    "name": "Laptop Computer",
    "description": "High-performance laptop",
    "cost_price": 800.00,
    "selling_price": 1200.00,
    "quantity": 50,
    "min_stock_level": 10,
    "unit_of_measure": "units"
  }'
```

### Add Stock
```bash
curl -X POST "http://localhost:8000/api/v1/inventory/stock-in?product_id=1&quantity=20" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Development

### Project Structure

The project uses a layered architecture:

1. **API Layer**: FastAPI routers handling HTTP requests
2. **Service Layer**: Business logic and operations
3. **Repository Layer**: Data access abstraction
4. **Model Layer**: SQLAlchemy database models
5. **Schema Layer**: Pydantic validation models

### Adding New Features

1. Define model in `app/models/`
2. Create schema in `app/schemas/`
3. Implement repository in `app/repositories/`
4. Add service logic in `app/services/`
5. Create API endpoints in `app/api/v1/`

## License

MIT License
