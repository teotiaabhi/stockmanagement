from fastapi import FastAPI, APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os
import logging
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Optional
import uuid

from firebase_config import db, bucket
from auth_middleware import verify_firebase_token, get_current_user, require_role
from models import (
    Product, ProductCreate, ProductBase,
    StockLog, StockLogCreate,
    Customer, CustomerCreate,
    Invoice, InvoiceCreate,
    Settings, SettingsUpdate, SettingsBase,
    UserRole
)

def convert_firestore_doc(doc_data, doc_id=None):
    """Convert Firestore document to proper format for Pydantic models"""
    if not doc_data:
        return doc_data
    
    # Convert datetime objects to ISO strings
    for key, value in doc_data.items():
        if hasattr(value, 'isoformat'):  # Firestore datetime
            doc_data[key] = value.isoformat()
    
    # Add document ID if not present
    if doc_id and 'id' not in doc_data:
        doc_data['id'] = doc_id
    
    return doc_data

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

app = FastAPI()
api_router = APIRouter(prefix="/api")

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Health check
@api_router.get("/")
async def root():
    return {"message": "Tanya Uniform Inventory System API", "status": "running"}

# Products endpoints
@api_router.post("/products", response_model=Product)
async def create_product(
    product: ProductCreate,
    current_user: dict = Depends(get_current_user)
):
    product_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    product_data = product.model_dump()
    product_data.update({
        "id": product_id,
        "created_at": now,
        "updated_at": now,
        "created_by": current_user["uid"]
    })
    
    db.collection('products').document(product_id).set(product_data)
    return Product(**product_data)

@api_router.get("/products", response_model=List[Product])
async def get_products(
    current_user: dict = Depends(get_current_user),
    search: Optional[str] = None,
    category: Optional[str] = None
):
    query = db.collection('products')
    
    if category:
        query = query.where('category', '==', category)
    
    products = []
    for doc in query.stream():
        doc_data = convert_firestore_doc(doc.to_dict(), doc.id)
        
        # Ensure required fields exist with defaults
        if 'sku' not in doc_data:
            doc_data['sku'] = f"SKU-{doc.id[:8]}"
        if 'id' not in doc_data:
            doc_data['id'] = doc.id
        if 'created_at' not in doc_data:
            doc_data['created_at'] = datetime.now(timezone.utc).isoformat()
        if 'updated_at' not in doc_data:
            doc_data['updated_at'] = datetime.now(timezone.utc).isoformat()
            
        products.append(doc_data)
    
    if search:
        search_lower = search.lower()
        products = [
            p for p in products 
            if search_lower in p.get('name', '').lower() or 
               search_lower in p.get('sku', '').lower()
        ]
    
    return [Product(**p) for p in products]

@api_router.get("/products/{product_id}", response_model=Product)
async def get_product(
    product_id: str,
    current_user: dict = Depends(get_current_user)
):
    doc = db.collection('products').document(product_id).get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Product not found")
    return Product(**doc.to_dict())

@api_router.put("/products/{product_id}", response_model=Product)
async def update_product(
    product_id: str,
    product_update: ProductBase,
    current_user: dict = Depends(get_current_user)
):
    doc_ref = db.collection('products').document(product_id)
    doc = doc_ref.get()
    
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Product not found")
    
    update_data = product_update.model_dump()
    update_data['updated_at'] = datetime.now(timezone.utc).isoformat()
    
    doc_ref.update(update_data)
    updated_doc = doc_ref.get()
    return Product(**updated_doc.to_dict())

@api_router.delete("/products/{product_id}")
async def delete_product(
    product_id: str,
    current_user: dict = Depends(require_role([UserRole.ADMIN, UserRole.SUPER_ADMIN]))
):
    doc_ref = db.collection('products').document(product_id)
    doc = doc_ref.get()
    
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Product not found")
    
    doc_ref.delete()
    return {"message": "Product deleted successfully"}

# Stock logs endpoints
@api_router.post("/stock-logs", response_model=StockLog)
async def create_stock_log(
    log: StockLogCreate,
    current_user: dict = Depends(get_current_user)
):
    log_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Update product stock
    product_ref = db.collection('products').document(log.product_id)
    product_doc = product_ref.get()
    
    if not product_doc.exists:
        raise HTTPException(status_code=404, detail="Product not found")
    
    product_data = product_doc.to_dict()
    current_stock = product_data.get('stock_quantity', 0)
    
    # Calculate new stock based on log type
    if log.type in ['stock_in', 'adjustment']:
        new_stock = current_stock + log.quantity
    else:  # stock_out, sale
        new_stock = current_stock - log.quantity
    
    if new_stock < 0:
        raise HTTPException(status_code=400, detail="Insufficient stock")
    
    product_ref.update({
        'stock_quantity': new_stock,
        'updated_at': now
    })
    
    log_data = log.model_dump()
    log_data.update({
        "id": log_id,
        "created_by": current_user["uid"],
        "created_at": now
    })
    
    db.collection('stock_logs').document(log_id).set(log_data)
    return StockLog(**log_data)

@api_router.get("/stock-logs", response_model=List[StockLog])
async def get_stock_logs(
    current_user: dict = Depends(get_current_user),
    product_id: Optional[str] = None,
    limit: int = 50
):
    query = db.collection('stock_logs').order_by('created_at', direction='DESCENDING').limit(limit)
    
    if product_id:
        query = query.where('product_id', '==', product_id)
    
    logs = []
    for doc in query.stream():
        doc_data = convert_firestore_doc(doc.to_dict(), doc.id)
        
        # Ensure required fields exist with defaults
        if 'id' not in doc_data:
            doc_data['id'] = doc.id
        if 'created_at' not in doc_data:
            doc_data['created_at'] = datetime.now(timezone.utc).isoformat()
        if 'created_by' not in doc_data:
            doc_data['created_by'] = 'system'
            
        logs.append(doc_data)
    
    return [StockLog(**log) for log in logs]

# Customers endpoints
@api_router.post("/customers", response_model=Customer)
async def create_customer(
    customer: CustomerCreate,
    current_user: dict = Depends(get_current_user)
):
    customer_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    customer_data = customer.model_dump()
    customer_data.update({
        "id": customer_id,
        "total_purchases": 0.0,
        "outstanding_balance": 0.0,
        "created_at": now,
        "created_by": current_user["uid"]
    })
    
    db.collection('customers').document(customer_id).set(customer_data)
    return Customer(**customer_data)

@api_router.get("/customers", response_model=List[Customer])
async def get_customers(
    current_user: dict = Depends(get_current_user),
    search: Optional[str] = None
):
    query = db.collection('customers')
    customers = []
    
    for doc in query.stream():
        doc_data = convert_firestore_doc(doc.to_dict(), doc.id)
        
        # Ensure required fields exist with defaults
        if 'id' not in doc_data:
            doc_data['id'] = doc.id
        if 'created_at' not in doc_data:
            doc_data['created_at'] = datetime.now(timezone.utc).isoformat()
        if 'total_purchases' not in doc_data:
            doc_data['total_purchases'] = 0.0
        if 'outstanding_balance' not in doc_data:
            doc_data['outstanding_balance'] = 0.0
            
        customers.append(doc_data)
    
    if search:
        search_lower = search.lower()
        customers = [
            c for c in customers 
            if search_lower in c.get('name', '').lower() or 
               search_lower in c.get('phone', '').lower()
        ]
    
    return [Customer(**c) for c in customers]

@api_router.get("/customers/{customer_id}", response_model=Customer)
async def get_customer(
    customer_id: str,
    current_user: dict = Depends(get_current_user)
):
    doc = db.collection('customers').document(customer_id).get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Customer not found")
    return Customer(**doc.to_dict())

# Invoices endpoints
@api_router.post("/invoices", response_model=Invoice)
async def create_invoice(
    invoice: InvoiceCreate,
    current_user: dict = Depends(get_current_user)
):
    invoice_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Generate invoice number
    settings_doc = db.collection('settings').document('app_settings').get()
    invoice_prefix = "INV"
    if settings_doc.exists:
        invoice_prefix = settings_doc.to_dict().get('invoice_prefix', 'INV')
    
    # Get count for invoice number
    invoices_count = len(list(db.collection('invoices').stream()))
    invoice_number = f"{invoice_prefix}-{invoices_count + 1:05d}"
    
    invoice_data = invoice.model_dump()
    invoice_data.update({
        "id": invoice_id,
        "invoice_number": invoice_number,
        "created_by": current_user["uid"],
        "created_at": now,
        "status": "paid"
    })
    
    # Update stock for each item
    for item in invoice.items:
        stock_log = StockLogCreate(
            product_id=item.product_id,
            type="sale",
            quantity=item.quantity,
            reference=invoice_number
        )
        await create_stock_log(stock_log, current_user)
    
    # Update customer balance
    customer_ref = db.collection('customers').document(invoice.customer_id)
    customer_doc = customer_ref.get()
    if customer_doc.exists:
        customer_data = customer_doc.to_dict()
        customer_ref.update({
            'total_purchases': customer_data.get('total_purchases', 0) + invoice.total_amount
        })
    
    db.collection('invoices').document(invoice_id).set(invoice_data)
    return Invoice(**invoice_data)

@api_router.get("/invoices", response_model=List[Invoice])
async def get_invoices(
    current_user: dict = Depends(get_current_user),
    customer_id: Optional[str] = None,
    limit: int = 50
):
    query = db.collection('invoices').order_by('created_at', direction='DESCENDING').limit(limit)
    
    if customer_id:
        query = query.where('customer_id', '==', customer_id)
    
    invoices = [doc.to_dict() for doc in query.stream()]
    return [Invoice(**inv) for inv in invoices]

@api_router.get("/invoices/{invoice_id}", response_model=Invoice)
async def get_invoice(
    invoice_id: str,
    current_user: dict = Depends(get_current_user)
):
    doc = db.collection('invoices').document(invoice_id).get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return Invoice(**doc.to_dict())

# Settings endpoints
@api_router.get("/settings", response_model=Settings)
async def get_settings(
    current_user: dict = Depends(get_current_user)
):
    doc = db.collection('settings').document('app_settings').get()
    
    if not doc.exists:
        # Create default settings
        default_settings = SettingsBase(
            business_name="Tanya Uniform",
            currency="INR",
            currency_symbol="₹",
            tax_rate=18.0,
            invoice_prefix="INV",
            default_profit_margin=30.0,
            low_stock_threshold=10
        )
        settings_data = default_settings.model_dump()
        settings_data.update({
            "id": "app_settings",
            "updated_at": datetime.now(timezone.utc).isoformat()
        })
        db.collection('settings').document('app_settings').set(settings_data)
        return Settings(**settings_data)
    
    return Settings(**doc.to_dict())

@api_router.put("/settings", response_model=Settings)
async def update_settings(
    settings_update: SettingsUpdate,
    current_user: dict = Depends(require_role([UserRole.ADMIN, UserRole.SUPER_ADMIN]))
):
    doc_ref = db.collection('settings').document('app_settings')
    
    update_data = {k: v for k, v in settings_update.model_dump().items() if v is not None}
    update_data['updated_at'] = datetime.now(timezone.utc).isoformat()
    
    doc_ref.set(update_data, merge=True)
    updated_doc = doc_ref.get()
    return Settings(**updated_doc.to_dict())

# Dashboard stats
@api_router.get("/dashboard/stats")
async def get_dashboard_stats(
    current_user: dict = Depends(get_current_user)
):
    # Get all products
    products = list(db.collection('products').stream())
    total_products = len(products)
    
    # Calculate total inventory value
    inventory_value = sum(
        p.to_dict().get('cost_price', 0) * p.to_dict().get('stock_quantity', 0)
        for p in products
    )
    
    # Low stock items
    settings_doc = db.collection('settings').document('app_settings').get()
    threshold = 10
    if settings_doc.exists:
        threshold = settings_doc.to_dict().get('low_stock_threshold', 10)
    
    low_stock_items = [
        p.to_dict() for p in products 
        if p.to_dict().get('stock_quantity', 0) <= threshold
    ]
    
    # Get invoices for revenue
    invoices = list(db.collection('invoices').stream())
    total_revenue = sum(inv.to_dict().get('total_amount', 0) for inv in invoices)
    
    # Get customers
    customers = list(db.collection('customers').stream())
    total_customers = len(customers)
    
    return {
        "total_products": total_products,
        "inventory_value": round(inventory_value, 2),
        "low_stock_count": len(low_stock_items),
        "low_stock_items": low_stock_items[:5],
        "total_revenue": round(total_revenue, 2),
        "total_invoices": len(invoices),
        "total_customers": total_customers
    }

# Upload image
@api_router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    try:
        file_id = str(uuid.uuid4())
        file_ext = file.filename.split('.')[-1]
        blob_name = f"products/{file_id}.{file_ext}"
        
        blob = bucket.blob(blob_name)
        contents = await file.read()
        blob.upload_from_string(contents, content_type=file.content_type)
        blob.make_public()
        
        return {
            "url": blob.public_url,
            "filename": file.filename
        }
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

app.include_router(api_router)

@app.on_event("shutdown")
async def shutdown():
    logger.info("Application shutting down")
