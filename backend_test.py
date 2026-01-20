import requests
import sys
import json
from datetime import datetime

class InventoryAPITester:
    def __init__(self, base_url="https://inventrack-104.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_result(self, test_name, success, response_data=None, error=None):
        """Log test result"""
        result = {
            "test": test_name,
            "success": success,
            "timestamp": datetime.now().isoformat()
        }
        if error:
            result["error"] = str(error)
        if response_data:
            result["response"] = response_data
        self.test_results.append(result)

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'
        
        if headers:
            test_headers.update(headers)

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    self.log_result(name, True, response_data)
                    return True, response_data
                except:
                    self.log_result(name, True, {"message": "Success but no JSON response"})
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                    self.log_result(name, False, error=f"Status {response.status_code}: {error_data}")
                except:
                    self.log_result(name, False, error=f"Status {response.status_code}: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            self.log_result(name, False, error=str(e))
            return False, {}

    def test_health_check(self):
        """Test API health check (no auth required)"""
        success, response = self.run_test(
            "API Health Check",
            "GET",
            "",
            200
        )
        return success

    def test_with_firebase_token(self, firebase_token):
        """Set Firebase token for authenticated requests"""
        self.token = firebase_token
        print(f"🔑 Using Firebase token for authentication")

    def test_dashboard_stats(self):
        """Test dashboard statistics"""
        success, response = self.run_test(
            "Dashboard Stats",
            "GET",
            "dashboard/stats",
            200
        )
        if success:
            required_fields = ['total_products', 'inventory_value', 'total_revenue', 'total_customers']
            for field in required_fields:
                if field not in response:
                    print(f"⚠️  Missing field in dashboard stats: {field}")
        return success

    def test_create_product(self):
        """Test product creation"""
        product_data = {
            "name": "Test Uniform Shirt",
            "sku": f"TEST-{datetime.now().strftime('%H%M%S')}",
            "category": "Shirts",
            "size_variant": "M",
            "cost_price": 100.0,
            "selling_price": 150.0,
            "tax_percent": 18.0,
            "stock_quantity": 50,
            "min_stock_alert": 10,
            "supplier": "Test Supplier",
            "location": "Warehouse A"
        }
        
        success, response = self.run_test(
            "Create Product",
            "POST",
            "products",
            200,
            data=product_data
        )
        return response.get('id') if success else None

    def test_get_products(self):
        """Test getting all products"""
        success, response = self.run_test(
            "Get Products",
            "GET",
            "products",
            200
        )
        return success, response

    def test_update_product(self, product_id):
        """Test product update"""
        if not product_id:
            return False
            
        update_data = {
            "name": "Updated Test Uniform Shirt",
            "sku": f"UPDATED-{datetime.now().strftime('%H%M%S')}",
            "category": "Updated Shirts",
            "cost_price": 110.0,
            "selling_price": 160.0,
            "tax_percent": 18.0,
            "stock_quantity": 45,
            "min_stock_alert": 10
        }
        
        success, response = self.run_test(
            "Update Product",
            "PUT",
            f"products/{product_id}",
            200,
            data=update_data
        )
        return success

    def test_create_customer(self):
        """Test customer creation"""
        customer_data = {
            "name": f"Test Customer {datetime.now().strftime('%H%M%S')}",
            "email": f"test{datetime.now().strftime('%H%M%S')}@example.com",
            "phone": "+91-9876543210",
            "address": "123 Test Street, Test City",
            "credit_limit": 5000.0
        }
        
        success, response = self.run_test(
            "Create Customer",
            "POST",
            "customers",
            200,
            data=customer_data
        )
        return response.get('id') if success else None

    def test_get_customers(self):
        """Test getting all customers"""
        success, response = self.run_test(
            "Get Customers",
            "GET",
            "customers",
            200
        )
        return success, response

    def test_create_stock_log(self, product_id):
        """Test stock log creation"""
        if not product_id:
            return False
            
        stock_data = {
            "product_id": product_id,
            "type": "stock_in",
            "quantity": 25,
            "reason": "Test stock addition",
            "reference": f"TEST-REF-{datetime.now().strftime('%H%M%S')}"
        }
        
        success, response = self.run_test(
            "Create Stock Log",
            "POST",
            "stock-logs",
            200,
            data=stock_data
        )
        return success

    def test_get_stock_logs(self):
        """Test getting stock logs"""
        success, response = self.run_test(
            "Get Stock Logs",
            "GET",
            "stock-logs",
            200
        )
        return success

    def test_create_invoice(self, customer_id, product_id):
        """Test invoice creation"""
        if not customer_id or not product_id:
            return False
            
        invoice_data = {
            "customer_id": customer_id,
            "items": [
                {
                    "product_id": product_id,
                    "product_name": "Test Uniform Shirt",
                    "quantity": 2,
                    "unit_price": 150.0,
                    "tax_percent": 18.0,
                    "total": 354.0  # (150 * 2) + (300 * 0.18)
                }
            ],
            "subtotal": 300.0,
            "tax_amount": 54.0,
            "discount": 0.0,
            "total_amount": 354.0,
            "payment_method": "cash",
            "notes": "Test invoice"
        }
        
        success, response = self.run_test(
            "Create Invoice",
            "POST",
            "invoices",
            200,
            data=invoice_data
        )
        return success

    def test_get_invoices(self):
        """Test getting invoices"""
        success, response = self.run_test(
            "Get Invoices",
            "GET",
            "invoices",
            200
        )
        return success

    def test_get_settings(self):
        """Test getting settings"""
        success, response = self.run_test(
            "Get Settings",
            "GET",
            "settings",
            200
        )
        return success, response

    def test_update_settings(self):
        """Test updating settings"""
        settings_data = {
            "business_name": "Updated Tanya Uniform",
            "tax_rate": 20.0,
            "invoice_prefix": "TU",
            "low_stock_threshold": 15
        }
        
        success, response = self.run_test(
            "Update Settings",
            "PUT",
            "settings",
            200,
            data=settings_data
        )
        return success

    def test_file_upload(self):
        """Test file upload endpoint (without actual file)"""
        # Note: This will fail without actual file, but tests the endpoint existence
        success, response = self.run_test(
            "Upload Endpoint Check",
            "POST",
            "upload",
            422  # Expected to fail without file
        )
        # We expect this to fail, so mark as success if we get 422 (validation error)
        if not success and "422" in str(response):
            print("✅ Upload endpoint exists and validates correctly")
            return True
        return success

def main():
    print("🚀 Starting Tanya Uniform Inventory System API Tests")
    print("=" * 60)
    
    tester = InventoryAPITester()
    
    # Test 1: Health Check (no auth required)
    if not tester.test_health_check():
        print("❌ API health check failed - stopping tests")
        return 1

    # Note: For Firebase authentication, we need a valid Firebase token
    # This would normally be obtained through Firebase Auth
    print("\n⚠️  Firebase Authentication Required")
    print("To run authenticated tests, you need to:")
    print("1. Login through the frontend with admin@tanyauniform.com")
    print("2. Extract the Firebase ID token")
    print("3. Use tester.test_with_firebase_token(token)")
    
    # For now, let's test what we can without auth
    print("\n📊 Test Summary (Health Check Only)")
    print(f"Tests passed: {tester.tests_passed}/{tester.tests_run}")
    
    # Save test results
    with open('/app/test_reports/backend_api_test_results.json', 'w') as f:
        json.dump({
            'timestamp': datetime.now().isoformat(),
            'total_tests': tester.tests_run,
            'passed_tests': tester.tests_passed,
            'results': tester.test_results
        }, f, indent=2)
    
    return 0 if tester.tests_passed == tester.tests_run else 1

def run_authenticated_tests(firebase_token):
    """Run full test suite with Firebase token"""
    print("🚀 Starting Authenticated API Tests")
    print("=" * 60)
    
    tester = InventoryAPITester()
    tester.test_with_firebase_token(firebase_token)
    
    # Run all tests
    tester.test_health_check()
    tester.test_dashboard_stats()
    
    # Test products
    product_id = tester.test_create_product()
    tester.test_get_products()
    if product_id:
        tester.test_update_product(product_id)
    
    # Test customers
    customer_id = tester.test_create_customer()
    tester.test_get_customers()
    
    # Test stock logs
    if product_id:
        tester.test_create_stock_log(product_id)
    tester.test_get_stock_logs()
    
    # Test invoices
    if customer_id and product_id:
        tester.test_create_invoice(customer_id, product_id)
    tester.test_get_invoices()
    
    # Test settings
    tester.test_get_settings()
    tester.test_update_settings()
    
    # Test upload endpoint
    tester.test_file_upload()
    
    print(f"\n📊 Final Test Summary")
    print(f"Tests passed: {tester.tests_passed}/{tester.tests_run}")
    
    # Save detailed results
    with open('/app/test_reports/backend_full_test_results.json', 'w') as f:
        json.dump({
            'timestamp': datetime.now().isoformat(),
            'total_tests': tester.tests_run,
            'passed_tests': tester.tests_passed,
            'success_rate': (tester.tests_passed / tester.tests_run) * 100,
            'results': tester.test_results
        }, f, indent=2)
    
    return tester.tests_passed / tester.tests_run

if __name__ == "__main__":
    sys.exit(main())