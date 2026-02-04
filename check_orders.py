from app import app, db, Order, User

def check_orders():
    with app.app_context():
        orders = Order.query.all()
        print(f"Total Orders: {len(orders)}")
        for order in orders:
            print(f"Order ID: {order.id}, User ID: {order.user_id}, Total: {order.total_price}")
            for item in order.items:
                print(f"  - Product ID: {item.product_id}, Qty: {item.quantity}")

if __name__ == '__main__':
    check_orders()
