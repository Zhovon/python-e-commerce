from flask import Flask, render_template, session, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_admin import Admin
from flask_admin.contrib.sqla import ModelView
from flask_migrate import Migrate
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your_secret_key_here' # Replace with a secure key in production
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///shop.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
migrate = Migrate(app, db)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    image = db.Column(db.String(200), nullable=True)
    description = db.Column(db.Text, nullable=True)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date_ordered = db.Column(db.DateTime, default=datetime.utcnow)
    total_price = db.Column(db.Float, nullable=False)
    items = db.relationship('OrderItem', backref='order', lazy=True)

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False) # Price at time of purchase

class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50), nullable=False)  # e.g., 'Credit Card', 'PayPal'
    payment_status = db.Column(db.String(20), default='Pending')  # 'Pending', 'Completed', 'Failed'
    transaction_id = db.Column(db.String(100), nullable=True)
    date_paid = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Admin Views
class AdminModelView(ModelView):
    def is_accessible(self):
        return current_user.is_authenticated and current_user.is_admin

admin = Admin(app, name='Flask Shop Admin')
admin.add_view(AdminModelView(User, db.session))
admin.add_view(AdminModelView(Product, db.session))
admin.add_view(AdminModelView(Order, db.session))
admin.add_view(AdminModelView(Payment, db.session))

# Mock Product Catalog (REMOVED - Now using DB)
# PRODUCTS = ... 

@app.route('/')
def index():
    products = Product.query.all()
    return render_template('index.html', products=products)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'danger')
            return redirect(url_for('register'))
        
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password):
            login_user(user)
            flash('Logged in successfully.', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid email or password', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('index'))

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
    
    # Calculate statistics
    total_users = User.query.count()
    total_products = Product.query.count()
    total_orders = Order.query.count()
    total_revenue = db.session.query(db.func.sum(Order.total_price)).scalar() or 0
    
    # Recent orders
    recent_orders = Order.query.order_by(Order.date_ordered.desc()).limit(5).all()
    
    # Top products (by order count)
    from sqlalchemy import func
    top_products = db.session.query(
        Product.name,
        func.sum(OrderItem.quantity).label('total_sold')
    ).join(OrderItem).group_by(Product.id).order_by(func.sum(OrderItem.quantity).desc()).limit(5).all()
    
    # Sales trend (last 7 days)
    from datetime import timedelta
    today = datetime.utcnow().date()
    sales_trend = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        day_start = datetime.combine(day, datetime.min.time())
        day_end = datetime.combine(day, datetime.max.time())
        daily_revenue = db.session.query(func.sum(Order.total_price)).filter(
            Order.date_ordered >= day_start,
            Order.date_ordered <= day_end
        ).scalar() or 0
        sales_trend.append({
            'date': day.strftime('%m/%d'),
            'revenue': float(daily_revenue)
        })
    
    # Order status breakdown (mock data for now)
    order_status = {
        'completed': total_orders,
        'pending': 0,
        'cancelled': 0
    }
    
    return render_template('admin/dashboard.html',
                         total_users=total_users,
                         total_products=total_products,
                         total_orders=total_orders,
                         total_revenue=total_revenue,
                         recent_orders=recent_orders,
                         top_products=top_products,
                         sales_trend=sales_trend,
                         order_status=order_status)

# Seed Database
def seed_db():
    with app.app_context():
        db.create_all()
        if not Product.query.first():
            products = [
                Product(name="Python T-Shirt", price=19.99, image="tshirt.jpg", description="Cool Python Tee"),
                Product(name="Flask Mug", price=12.50, image="mug.jpg", description="Sip your coffee in style"),
                Product(name="Coding Sticker Pack", price=5.00, image="stickers.jpg", description="Decorate your laptop"),
            ]
            db.session.bulk_save_objects(products)
            db.session.commit()
            print("Database seeded!")

@app.route('/add_to_cart/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    if 'cart' not in session:
        session['cart'] = []
    session['cart'].append(product_id)
    session.modified = True
    return redirect(url_for('index'))

@app.route('/cart')
def view_cart():
    cart_ids = session.get('cart', [])
    cart_items = []
    total_price = 0
    
    # Fetch all products in cart from DB
    if cart_ids:
        products = Product.query.filter(Product.id.in_(cart_ids)).all()
        product_map = {p.id: p for p in products}
        
        processed_ids = []
        for p_id in cart_ids:
            if p_id in product_map and p_id not in processed_ids:
                product = product_map[p_id]
                quantity = cart_ids.count(p_id)
                cart_items.append({
                    'id': product.id,
                    'name': product.name,
                    'price': product.price,
                    'quantity': quantity
                })
                total_price += product.price * quantity
                processed_ids.append(p_id)
    
    return render_template('cart.html', cart_items=cart_items, total_price=total_price)

@app.route('/remove_from_cart/<int:product_id>', methods=['POST'])
def remove_from_cart(product_id):
    if 'cart' in session:
        session['cart'] = [id for id in session['cart'] if id != product_id]
        session.modified = True
    return redirect(url_for('view_cart'))

@app.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    if request.method == 'POST':
        cart_ids = session.get('cart', [])
        if not cart_ids:
            return redirect(url_for('index'))
            
        total_price = 0
        order = Order(user_id=current_user.id, total_price=0)
        db.session.add(order)
        db.session.commit() # Commit to get ID
        
        products = Product.query.filter(Product.id.in_(cart_ids)).all()
        product_map = {p.id: p for p in products}
        
        for p_id in set(cart_ids):
            if p_id in product_map:
                product = product_map[p_id]
                quantity = cart_ids.count(p_id)
                order_item = OrderItem(order_id=order.id, product_id=product.id, quantity=quantity, price=product.price)
                db.session.add(order_item)
                total_price += product.price * quantity
        
        order.total_price = total_price
        db.session.commit()
        
        session.pop('cart', None)
        return render_template('confirmation.html')
    
    # Calculate total for display
    cart_ids = session.get('cart', [])
    total_price = 0
    if cart_ids:
        products = Product.query.filter(Product.id.in_(cart_ids)).all()
        for product in products:
            quantity = cart_ids.count(product.id)
            total_price += product.price * quantity
            
    return render_template('checkout.html', total_price=total_price)

if __name__ == '__main__':
    seed_db()
    app.run(debug=True)
