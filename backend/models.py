from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum

class UserRole(str, Enum):
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    MANAGER = "manager"
    STAFF = "staff"

class ProductBase(BaseModel):
    name: str
    sku: str
    category: str
    size_variant: Optional[str] = None
    cost_price: float
    selling_price: float
    tax_percent: float = 0.0
    stock_quantity: int = 0
    min_stock_alert: int = 10
    supplier: Optional[str] = None
    location: Optional[str] = None
    expiry_date: Optional[str] = None
    image_url: Optional[str] = None

class ProductCreate(ProductBase):
    pass

class Product(ProductBase):
    id: str
    created_at: str
    updated_at: str

class StockLogType(str, Enum):
    STOCK_IN = "stock_in"
    STOCK_OUT = "stock_out"
    ADJUSTMENT = "adjustment"
    SALE = "sale"

class StockLogCreate(BaseModel):
    product_id: str
    type: StockLogType
    quantity: int
    reason: Optional[str] = None
    reference: Optional[str] = None

class StockLog(StockLogCreate):
    id: str
    created_by: str
    created_at: str

class CustomerBase(BaseModel):
    name: str
    email: Optional[str] = None
    phone: str
    address: Optional[str] = None
    credit_limit: float = 0.0

class CustomerCreate(CustomerBase):
    pass

class Customer(CustomerBase):
    id: str
    total_purchases: float = 0.0
    outstanding_balance: float = 0.0
    created_at: str

class InvoiceItem(BaseModel):
    product_id: str
    product_name: str
    quantity: int
    unit_price: float
    tax_percent: float
    total: float

class InvoiceCreate(BaseModel):
    customer_id: str
    items: List[InvoiceItem]
    subtotal: float
    tax_amount: float
    discount: float = 0.0
    total_amount: float
    payment_method: str
    notes: Optional[str] = None

class Invoice(InvoiceCreate):
    id: str
    invoice_number: str
    created_by: str
    created_at: str
    status: str = "paid"

class SettingsBase(BaseModel):
    business_name: str = "Tanya Uniform"
    business_address: Optional[str] = None
    gst_number: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    currency: str = "INR"
    currency_symbol: str = "₹"
    tax_rate: float = 18.0
    invoice_prefix: str = "INV"
    default_profit_margin: float = 30.0
    low_stock_threshold: int = 10
    logo_url: Optional[str] = None

class SettingsUpdate(BaseModel):
    business_name: Optional[str] = None
    business_address: Optional[str] = None
    gst_number: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    currency: Optional[str] = None
    currency_symbol: Optional[str] = None
    tax_rate: Optional[float] = None
    invoice_prefix: Optional[str] = None
    default_profit_margin: Optional[float] = None
    low_stock_threshold: Optional[int] = None
    logo_url: Optional[str] = None

class Settings(SettingsBase):
    id: str = "app_settings"
    updated_at: str
