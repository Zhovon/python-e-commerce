import unittest
from app import app, db, User, Product, Order

class CheckoutTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['WTF_CSRF_ENABLED'] = False # Disable CSRF for testing
        self.app = app.test_client()
        self.ctx = app.app_context()
        self.ctx.push()
        
        db.session.remove()
        db.drop_all()
        db.create_all()
        
        # Create Data
        self.user = User(username='testuser', email='test@example.com')
        self.user.set_password('password')
        db.session.add(self.user)
        
        self.admin = User(username='admin', email='admin@example.com', is_admin=True)
        self.admin.set_password('admin')
        db.session.add(self.admin)
        
        self.product = Product(name='Test Product', price=10.0, image='test.jpg', description='Test')
        db.session.add(self.product)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def login(self, email, password):
        return self.app.post('/login', data=dict(
            email=email,
            password=password
        ), follow_redirects=True)

    def test_checkout_flow(self):
        # 1. Login
        self.login('test@example.com', 'password')
        
        # 2. Add to Cart
        self.app.post(f'/add_to_cart/{self.product.id}', follow_redirects=True)
        
        # 3. Checkout
        response = self.app.post('/checkout', data=dict(
            name='Test User',
            email='test@example.com',
            address='123 Test St'
        ), follow_redirects=True)
        
        self.assertIn(b'Order Placed Successfully!', response.data)
        
        # 4. Verify Order in DB
        order = Order.query.first()
        self.assertIsNotNone(order)
        self.assertEqual(order.total_price, 10.0)
        self.assertEqual(order.user_id, self.user.id)
        self.assertEqual(len(order.items), 1)
        
        # 5. Verify Admin View (Access Check)
        self.login('admin@example.com', 'admin')
        response = self.app.get('/admin/order/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Test User', response.data) # Flask-Admin might show user ID or repr
        # Note: Flask-Admin might not show 'Test User' string if it displays User object differently.
        # But we can check if the row exists.

if __name__ == '__main__':
    unittest.main()
