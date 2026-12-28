from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# ============================================================
# APP CONFIGURATION
# ============================================================
app = Flask(__name__)
app.config['SECRET_KEY'] = 'pureglow-secret-key-2026'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///detergent.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ============================================================
# DATABASE MODELS
# ============================================================
class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    product_name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    icon = db.Column(db.String(50), default='🧴')  # emoji for display

    def __repr__(self):
        return f'<Product {self.product_name}>'


class Customer(db.Model):
    __tablename__ = 'customers'
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(100), nullable=False)
    address = db.Column(db.Text, nullable=False)
    orders = db.relationship('Order', backref='customer', lazy=True)

    def __repr__(self):
        return f'<Customer {self.customer_name}>'


class Order(db.Model):
    __tablename__ = 'orders'
    order_id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    order_status = db.Column(db.String(20), default='Pending')
    order_date = db.Column(db.DateTime, default=datetime.utcnow)

    product = db.relationship('Product')

    def __repr__(self):
        return f'<Order {self.order_id}>'


# ============================================================
# SEED DATA (runs once on first startup)
# ============================================================
def seed_database():
    if Product.query.first() is None:
        sample_products = [
            Product(product_name='PureGlow Liquid Detergent', price=12.99, icon='🧴'),
            Product(product_name='FreshBreeze Powder Wash',   price=9.49,  icon='🧺'),
            Product(product_name='CrystalClean Fabric Softener', price=7.99, icon='💧'),
            Product(product_name='EcoSparkle Dish Soap',     price=5.49,  icon='🫧'),
            Product(product_name='UltraWhite Stain Remover', price=11.25, icon='✨'),
            Product(product_name='GentleCare Baby Wash',     price=14.99, icon='🍼'),
        ]
        db.session.add_all(sample_products)
        db.session.commit()
        print('✅ Sample products added to database.')


# ============================================================
# ROUTES
# ============================================================
@app.route('/')
def index():
    products = Product.query.all()
    return render_template('index.html', products=products)


@app.route('/order', methods=['POST'])
def place_order():
    customer_name = request.form.get('customer_name', '').strip()
    address = request.form.get('address', '').strip()
    product_id = request.form.get('product_id')

    # Validation
    if not customer_name or not address or not product_id:
        flash('⚠️ Please fill in all fields.', 'danger')
        return redirect(url_for('index') + '#order-section')

    try:
        product_id = int(product_id)
    except ValueError:
        flash('⚠️ Invalid product selected.', 'danger')
        return redirect(url_for('index') + '#order-section')

    product = Product.query.get(product_id)
    if not product:
        flash('⚠️ Product not found.', 'danger')
        return redirect(url_for('index') + '#order-section')

    # Create or find customer
    customer = Customer.query.filter_by(
        customer_name=customer_name, address=address
    ).first()

    if not customer:
        customer = Customer(customer_name=customer_name, address=address)
        db.session.add(customer)
        db.session.flush()  # get customer.id

    # Create order
    new_order = Order(
        customer_id=customer.id,
        product_id=product.id,
        order_status='Pending'
    )
    db.session.add(new_order)
    db.session.commit()

    flash(f'✅ Thank you, {customer_name}! Your order for {product.product_name} has been placed successfully.', 'success')
    return redirect(url_for('index') + '#order-section')


@app.route('/admin/orders')
def view_orders():
    orders = Order.query.order_by(Order.order_date.desc()).all()
    return render_template('index.html', orders=orders, show_orders=True)


@app.route('/admin/orders/<int:order_id>/update', methods=['POST'])
def update_order_status(order_id):
    new_status = request.form.get('status')
    order = Order.query.get(order_id)
    if order and new_status in ['Pending', 'Shipped', 'Delivered']:
        order.order_status = new_status
        db.session.commit()
        flash(f'🔄 Order #{order_id} updated to {new_status}.', 'info')
    return redirect(url_for('view_orders'))


# ============================================================
# RUN APP
# ============================================================
with app.app_context():
    db.create_all()
    seed_database()

if __name__ == '__main__':
    app.run(debug=True)