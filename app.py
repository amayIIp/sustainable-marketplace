from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import pymysql
from pymysql import Error
import json

app = Flask(__name__)
app.secret_key = 'f6264ffc945bad89177864b02cdba7e3'  # Change this to a unique value for session security


# Database connection function
def get_db_connection():
    try:
        return pymysql.connect(
            host='localhost',
            user='root',
            password='root',  # Replace with your MySQL root password
            database='sustainable_marketplace',
            cursorclass=pymysql.cursors.DictCursor
        )
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None


# Routes
@app.route('/')
def home():
    return render_template('home.html', title='Sustainable Marketplace - Home')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']

        conn = get_db_connection()
        if not conn:
            flash('Database connection error. Please try again later.', 'error')
            return render_template('login.html', title='Login')

        try:
            cursor = conn.cursor()
            if role == 'customer':
                query = "SELECT * FROM Customer WHERE Username=%s AND Password=%s"
            elif role == 'vendor':
                query = "SELECT * FROM Vendor WHERE Username=%s AND Password=%s"
            else:
                flash('Invalid role selected!', 'error')
                return render_template('login.html', title='Login')

            cursor.execute(query, (username, password))
            user = cursor.fetchone()

            if user:
                session['username'] = user['Username']
                session['role'] = role
                if role == 'customer':
                    return redirect(url_for('customer_dashboard'))
                elif role == 'vendor':
                    return redirect(url_for('vendor_dashboard'))
            else:
                flash('Invalid credentials!', 'error')
                return render_template('login.html', title='Login')
        except Error as e:
            flash(f'Database error: {str(e)}', 'error')
            return render_template('login.html', title='Login')
        finally:
            conn.close()

    return render_template('login.html', title='Login')


@app.route('/customer_dashboard', methods=['GET'])
def customer_dashboard():
    if 'username' in session and session['role'] == 'customer':
        search_query = request.args.get('search', '')
        conn = get_db_connection()
        if not conn:
            flash('Database connection error. Please try again later.', 'error')
            return redirect(url_for('login'))

        try:
            cursor = conn.cursor()
            if search_query:
                query = """
                SELECT p.ProductID, p.ProductName, p.Category, vp.Price, cf.TotalCarbonFootprint, vp.VendorProductID
                FROM Product p
                JOIN VendorProduct vp ON p.ProductID = vp.ProductID
                LEFT JOIN CarbonFootprint cf ON p.ProductID = cf.ProductID
                WHERE p.ProductName LIKE %s OR p.Category LIKE %s
                """
                cursor.execute(query, (f'%{search_query}%', f'%{search_query}%'))
            else:
                query = """
                SELECT p.ProductID, p.ProductName, p.Category, vp.Price, cf.TotalCarbonFootprint, vp.VendorProductID
                FROM Product p
                JOIN VendorProduct vp ON p.ProductID = vp.ProductID
                LEFT JOIN CarbonFootprint cf ON p.ProductID = cf.ProductID
                """
                cursor.execute(query)

            products = cursor.fetchall()
            return render_template('customer_dashboard.html', 
                                title='Customer Dashboard',
                                username=session['username'], 
                                products=products)
        except Error as e:
            flash(f'Database error: {str(e)}', 'error')
            return redirect(url_for('login'))
        finally:
            conn.close()
    return redirect(url_for('login'))


@app.route('/view_cart')
def view_cart():
    if 'username' in session and session['role'] == 'customer':
        conn = get_db_connection()
        if not conn:
            flash('Database connection error. Please try again later.', 'error')
            return redirect(url_for('customer_dashboard'))

        try:
            cursor = conn.cursor()
            # Get CustomerID from the session
            cursor.execute("SELECT CustomerID FROM Customer WHERE Username = %s", (session['username'],))
            customer_id = cursor.fetchone()['CustomerID']

            # Fetch cart items with all necessary information
            query = """
            SELECT c.CartID as id, p.ProductName as name, v.Username as vendor_name, 
                   vp.Price as price, c.Quantity as quantity, 
                   cf.TotalCarbonFootprint as carbon_footprint,
                   CONCAT('https://via.placeholder.com/100x100?text=', p.ProductName) as image_url
            FROM Cart c
            JOIN VendorProduct vp ON c.VendorProductID = vp.VendorProductID
            JOIN Product p ON vp.ProductID = p.ProductID
            JOIN Vendor v ON vp.VendorID = v.VendorID
            LEFT JOIN CarbonFootprint cf ON p.ProductID = cf.ProductID
            WHERE c.CustomerID = %s
            """
            cursor.execute(query, (customer_id,))
            cart_items = cursor.fetchall()

            # Calculate total and carbon footprint
            total_query = """
            SELECT SUM(vp.Price * c.Quantity) AS subtotal,
                   SUM(cf.TotalCarbonFootprint * c.Quantity) AS total_carbon
            FROM Cart c
            JOIN VendorProduct vp ON c.VendorProductID = vp.VendorProductID
            JOIN Product p ON vp.ProductID = p.ProductID
            LEFT JOIN CarbonFootprint cf ON p.ProductID = cf.ProductID
            WHERE c.CustomerID = %s
            """
            cursor.execute(total_query, (customer_id,))
            totals = cursor.fetchone()
            subtotal = totals['subtotal'] or 0
            total_carbon = totals['total_carbon'] or 0
            total = subtotal  # For now, total is the same as subtotal

            return render_template('cart.html', 
                                title='Shopping Cart',
                                cart_items=cart_items, 
                                subtotal=subtotal,
                                total_carbon=total_carbon,
                                total=total)
        except Error as e:
            flash(f'Database error: {str(e)}', 'error')
            return redirect(url_for('customer_dashboard'))
        finally:
            conn.close()
    return redirect(url_for('login'))


@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'username' in session and session['role'] == 'customer':
        if request.method == 'POST':
            # Process payment (dummy transaction)
            payment_method = request.form.get('payment_method', 'credit_card')
            
            conn = get_db_connection()
            if not conn:
                flash('Database connection error. Please try again later.', 'error')
                return redirect(url_for('view_cart'))

            try:
                cursor = conn.cursor()
                # Get CustomerID from the session
                cursor.execute("SELECT CustomerID FROM Customer WHERE Username = %s", (session['username'],))
                customer_id = cursor.fetchone()['CustomerID']

                # Calculate total cost and total footprint
                cursor.execute("""
                SELECT SUM(vp.Price * c.Quantity) AS TotalCost,
                       SUM(cf.TotalCarbonFootprint * c.Quantity) AS TotalFootprint
                FROM Cart c
                JOIN VendorProduct vp ON c.VendorProductID = vp.VendorProductID
                JOIN Product p ON vp.ProductID = p.ProductID
                LEFT JOIN CarbonFootprint cf ON p.ProductID = cf.ProductID
                WHERE c.CustomerID = %s
                """, (customer_id,))
                totals = cursor.fetchone()
                total_cost = totals['TotalCost'] or 0
                total_footprint = totals['TotalFootprint'] or 0

                # Get total quantity
                cursor.execute("SELECT SUM(Quantity) AS TotalQuantity FROM Cart WHERE CustomerID = %s", (customer_id,))
                total_quantity = cursor.fetchone()['TotalQuantity'] or 0

                # Insert order
                cursor.execute("""
                INSERT INTO Orders (CustomerID, TotalCost, TotalFootprint, OrderDate, OrderQuantity, PaymentMethod, DeliveryStatus)
                VALUES (%s, %s, %s, CURDATE(), %s, %s, 'Pending')
                """, (customer_id, total_cost, total_footprint, total_quantity, payment_method))
                order_id = cursor.lastrowid

                # Insert order products
                cursor.execute("""
                INSERT INTO OrderProduct (OrderID, ProductID, Quantity, VendorProductID)
                SELECT %s, vp.ProductID, c.Quantity, c.VendorProductID
                FROM Cart c
                JOIN VendorProduct vp ON c.VendorProductID = vp.VendorProductID
                WHERE c.CustomerID = %s
                """, (order_id, customer_id))
                
                # Clear the cart
                cursor.execute("DELETE FROM Cart WHERE CustomerID = %s", (customer_id,))
                conn.commit()

                flash('Order placed successfully!', 'success')
                return redirect(url_for('order_confirmation', order_id=order_id))
            except Error as e:
                flash(f'Database error: {str(e)}', 'error')
                return redirect(url_for('view_cart'))
            finally:
                conn.close()
        
        # GET request - show checkout page
        conn = get_db_connection()
        if not conn:
            flash('Database connection error. Please try again later.', 'error')
            return redirect(url_for('view_cart'))

        try:
            cursor = conn.cursor()
            # Get CustomerID from the session
            cursor.execute("SELECT CustomerID FROM Customer WHERE Username = %s", (session['username'],))
            customer_id = cursor.fetchone()['CustomerID']

            # Calculate total cost and total footprint
            cursor.execute("""
            SELECT SUM(vp.Price * c.Quantity) AS TotalCost,
                   SUM(cf.TotalCarbonFootprint * c.Quantity) AS TotalFootprint
            FROM Cart c
            JOIN VendorProduct vp ON c.VendorProductID = vp.VendorProductID
            JOIN Product p ON vp.ProductID = p.ProductID
            LEFT JOIN CarbonFootprint cf ON p.ProductID = cf.ProductID
            WHERE c.CustomerID = %s
            """, (customer_id,))
            totals = cursor.fetchone()
            total_cost = totals['TotalCost'] or 0
            total_footprint = totals['TotalFootprint'] or 0

            # Get cart items
            query = """
            SELECT p.ProductName as name, v.Username as vendor_name, 
                   vp.Price as price, c.Quantity as quantity, 
                   (vp.Price * c.Quantity) as subtotal,
                   cf.TotalCarbonFootprint as carbon_footprint,
                   CONCAT('https://via.placeholder.com/100x100?text=', p.ProductName) as image_url
            FROM Cart c
            JOIN VendorProduct vp ON c.VendorProductID = vp.VendorProductID
            JOIN Product p ON vp.ProductID = p.ProductID
            JOIN Vendor v ON vp.VendorID = v.VendorID
            LEFT JOIN CarbonFootprint cf ON p.ProductID = cf.ProductID
            WHERE c.CustomerID = %s
            """
            cursor.execute(query, (customer_id,))
            cart_items = cursor.fetchall()

            return render_template('checkout.html', 
                                title='Checkout',
                                cart_items=cart_items,
                                subtotal=total_cost,
                                total_carbon=total_footprint,
                                total=total_cost)
        except Error as e:
            flash(f'Database error: {str(e)}', 'error')
            return redirect(url_for('view_cart'))
        finally:
            conn.close()
    return redirect(url_for('login'))


@app.route('/order_confirmation/<int:order_id>')
def order_confirmation(order_id):
    if 'username' in session and session['role'] == 'customer':
        conn = get_db_connection()
        if not conn:
            flash('Database connection error. Please try again later.', 'error')
            return redirect(url_for('customer_dashboard'))

        try:
            cursor = conn.cursor()
            # Get order details
            query = """
            SELECT o.OrderID, o.TotalCost, o.TotalFootprint, o.OrderDate, o.PaymentMethod, o.DeliveryStatus
            FROM Orders o
            JOIN Customer c ON o.CustomerID = c.CustomerID
            WHERE o.OrderID = %s AND c.Username = %s
            """
            cursor.execute(query, (order_id, session['username']))
            order = cursor.fetchone()
            
            if not order:
                flash('Order not found!', 'error')
                return redirect(url_for('customer_dashboard'))
                
            return render_template('order_confirmation.html', 
                                title='Order Confirmation',
                                order=order)
        except Error as e:
            flash(f'Database error: {str(e)}', 'error')
            return redirect(url_for('customer_dashboard'))
        finally:
            conn.close()
    return redirect(url_for('login'))


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/order_history')
def order_history():
    if 'username' in session and session['role'] == 'customer':
        conn = get_db_connection()
        if not conn:
            flash('Database connection error. Please try again later.', 'error')
            return redirect(url_for('customer_dashboard'))

        try:
            cursor = conn.cursor()
            # Get CustomerID from the session
            cursor.execute("SELECT CustomerID FROM Customer WHERE Username = %s", (session['username'],))
            customer_id = cursor.fetchone()['CustomerID']

            # Retrieve order history
            query = """
            SELECT OrderID, TotalCost, TotalFootprint, OrderDate, PaymentMethod, DeliveryStatus
            FROM Orders
            WHERE CustomerID = %s
            ORDER BY OrderDate DESC
            """
            cursor.execute(query, (customer_id,))
            orders = cursor.fetchall()

            return render_template('order_history.html', 
                                title='Order History',
                                orders=orders)
        except Error as e:
            flash(f'Database error: {str(e)}', 'error')
            return redirect(url_for('customer_dashboard'))
        finally:
            conn.close()
    return redirect(url_for('login'))


@app.route('/vendor_dashboard')
def vendor_dashboard():
    if 'username' in session and session['role'] == 'vendor':
        conn = get_db_connection()
        if not conn:
            flash('Database connection error. Please try again later.', 'error')
            return redirect(url_for('login'))

        try:
            cursor = conn.cursor()
            # Get VendorID from the session
            cursor.execute("SELECT VendorID, Username FROM Vendor WHERE Username = %s", (session['username'],))
            vendor = cursor.fetchone()
            vendor_id = vendor['VendorID']
            vendor_name = vendor['Username']

            # Fetch vendor-specific products
            query = """
            SELECT vp.VendorProductID as id, p.ProductName as name, p.Category, vp.Price as price, 
                   vp.ProductQuantity as stock, cf.TotalCarbonFootprint as carbon_footprint,
                   CASE WHEN vp.ProductQuantity > 0 THEN 1 ELSE 0 END as active
            FROM VendorProduct vp
            JOIN Product p ON vp.ProductID = p.ProductID
            LEFT JOIN CarbonFootprint cf ON p.ProductID = cf.ProductID
            WHERE vp.VendorID = %s
            """
            cursor.execute(query, (vendor_id,))
            products = cursor.fetchall()

            # Calculate total sales
            cursor.execute("""
            SELECT COALESCE(SUM(op.Quantity * vp.Price), 0) as total_sales
            FROM OrderProduct op
            JOIN VendorProduct vp ON op.VendorProductID = vp.VendorProductID
            WHERE vp.VendorID = %s
            """, (vendor_id,))
            total_sales = cursor.fetchone()['total_sales']

            # Count active products
            active_products = sum(1 for p in products if p['active'])

            # Calculate carbon saved (compared to industry average)
            cursor.execute("""
            SELECT COALESCE(SUM(op.Quantity * cf.TotalCarbonFootprint), 0) as total_carbon
            FROM OrderProduct op
            JOIN VendorProduct vp ON op.VendorProductID = vp.VendorProductID
            JOIN Product p ON vp.ProductID = p.ProductID
            LEFT JOIN CarbonFootprint cf ON p.ProductID = cf.ProductID
            WHERE vp.VendorID = %s
            """, (vendor_id,))
            total_carbon = cursor.fetchone()['total_carbon']
            
            # Assuming industry average is 2x our carbon footprint
            carbon_saved = total_carbon
            total_carbon_saved = total_carbon * 2
            monthly_carbon_saved = total_carbon_saved / 12  # Assuming data is for a year

            # Calculate vendor rating (placeholder for now)
            rating = 4.5
            carbon_rank = "Top 10%"  # Placeholder
            
            return render_template('vendor_dashboard.html', 
                                title='Vendor Dashboard',
                                vendor_name=vendor_name,
                                products=products,
                                total_sales=total_sales,
                                active_products=active_products,
                                carbon_saved=carbon_saved,
                                rating=rating,
                                total_carbon_saved=total_carbon_saved,
                                monthly_carbon_saved=monthly_carbon_saved,
                                carbon_rank=carbon_rank)
        except Error as e:
            flash(f'Database error: {str(e)}', 'error')
            return redirect(url_for('login'))
        finally:
            conn.close()
    return redirect(url_for('login'))


@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    if 'username' in session and session['role'] == 'customer':
        vendor_product_id = request.form.get('vendor_product_id')
        
        if not vendor_product_id:
            return jsonify({'success': False, 'message': 'Error: No vendor-product selected.'})

        conn = get_db_connection()
        if not conn:
            return jsonify({'success': False, 'message': 'Database connection error. Please try again later.'})

        try:
            cursor = conn.cursor()
            # Get CustomerID from the session
            cursor.execute("SELECT CustomerID FROM Customer WHERE Username = %s", (session['username'],))
            customer_id = cursor.fetchone()['CustomerID']

            # Get ProductID from VendorProduct
            cursor.execute("SELECT ProductID FROM VendorProduct WHERE VendorProductID = %s", (vendor_product_id,))
            product_id = cursor.fetchone()['ProductID']

            # Check if the vendor-product already exists in the cart
            cursor.execute("SELECT Quantity FROM Cart WHERE CustomerID = %s AND VendorProductID = %s", (customer_id, vendor_product_id))
            cart_item = cursor.fetchone()

            if cart_item:
                # Update quantity if the vendor-product exists
                cursor.execute("UPDATE Cart SET Quantity = Quantity + 1 WHERE CustomerID = %s AND VendorProductID = %s", (customer_id, vendor_product_id))
            else:
                # Add new vendor-product to the cart
                cursor.execute("INSERT INTO Cart (CustomerID, ProductID, VendorProductID, Quantity) VALUES (%s, %s, %s, 1)", (customer_id, product_id, vendor_product_id))

            conn.commit()
            
            # Get product name for the notification
            cursor.execute("""
            SELECT p.ProductName 
            FROM Product p
            JOIN VendorProduct vp ON p.ProductID = vp.ProductID
            WHERE vp.VendorProductID = %s
            """, (vendor_product_id,))
            product_name = cursor.fetchone()['ProductName']
            
            return jsonify({
                'success': True, 
                'message': f'{product_name} added to cart successfully!',
                'cart_count': get_cart_count(customer_id)
            })
        except Error as e:
            return jsonify({'success': False, 'message': f'Database error: {str(e)}'})
        finally:
            conn.close()
    return jsonify({'success': False, 'message': 'You must be logged in as a customer.'})


def get_cart_count(customer_id):
    conn = get_db_connection()
    if not conn:
        return 0
    
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT SUM(Quantity) AS Count FROM Cart WHERE CustomerID = %s", (customer_id,))
        result = cursor.fetchone()
        return result['Count'] or 0
    except Error:
        return 0
    finally:
        conn.close()


@app.route('/delete_product/<int:vendor_product_id>', methods=['POST'])
def delete_product(vendor_product_id):
    if 'username' in session and session['role'] == 'vendor':
        conn = get_db_connection()
        if not conn:
            flash('Database connection error. Please try again later.', 'error')
            return redirect(url_for('vendor_dashboard'))

        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM VendorProduct WHERE VendorProductID = %s", (vendor_product_id,))
            conn.commit()
            flash('Product deleted successfully!', 'success')
            return redirect(url_for('vendor_dashboard'))
        except Error as e:
            flash(f'Database error: {str(e)}', 'error')
            return redirect(url_for('vendor_dashboard'))
        finally:
            conn.close()
    return redirect(url_for('login'))


@app.route('/vendor_orders')
def vendor_orders():
    if 'username' in session and session['role'] == 'vendor':
        conn = get_db_connection()
        if not conn:
            flash('Database connection error. Please try again later.', 'error')
            return redirect(url_for('vendor_dashboard'))

        try:
            cursor = conn.cursor()
            # Get VendorID from the session
            cursor.execute("SELECT VendorID FROM Vendor WHERE Username = %s", (session['username'],))
            vendor_id = cursor.fetchone()['VendorID']

            # Retrieve orders related to the vendor's products
            query = """
            SELECT o.OrderID, o.OrderDate, p.ProductName, op.Quantity, 
                   (op.Quantity * vp.Price) AS SubtotalCost, o.DeliveryStatus
            FROM Orders o
            JOIN OrderProduct op ON o.OrderID = op.OrderID
            JOIN VendorProduct vp ON op.VendorProductID = vp.VendorProductID
            JOIN Product p ON vp.ProductID = p.ProductID
            WHERE vp.VendorID = %s
            ORDER BY o.OrderDate DESC
            """
            cursor.execute(query, (vendor_id,))
            orders = cursor.fetchall()
            
            return render_template('vendor_orders.html', 
                                title='Vendor Orders',
                                orders=orders)
        except Error as e:
            flash(f'Database error: {str(e)}', 'error')
            return redirect(url_for('vendor_dashboard'))
        finally:
            conn.close()
    return redirect(url_for('login'))


@app.route('/product_details/<int:product_id>', methods=['GET'])
def product_details(product_id):
    if 'username' in session and session['role'] == 'customer':
        conn = get_db_connection()
        if not conn:
            return jsonify({'success': False, 'message': 'Database connection error. Please try again later.'})

        try:
            cursor = conn.cursor()
            # Fetch product details
            query = """
            SELECT p.ProductName, p.Category, v.Username AS VendorName, vp.Price, 
                   cf.ManufacturingEmissions, cf.PackingEmissions, cf.ShippingEmissions, cf.TotalCarbonFootprint,
                   vp.VendorProductID
            FROM Product p
            JOIN VendorProduct vp ON p.ProductID = vp.ProductID
            JOIN Vendor v ON vp.VendorID = v.VendorID
            LEFT JOIN CarbonFootprint cf ON p.ProductID = cf.ProductID
            WHERE p.ProductID = %s
            """
            cursor.execute(query, (product_id,))
            product_info = cursor.fetchall()
            
            if not product_info:
                return jsonify({'success': False, 'message': 'Product not found.'})
                
            return jsonify({
                'success': True,
                'product_info': product_info
            })
        except Error as e:
            return jsonify({'success': False, 'message': f'Database error: {str(e)}'})
        finally:
            conn.close()
    return jsonify({'success': False, 'message': 'You must be logged in as a customer.'})


@app.route('/compare_product/<int:product_id>', methods=['GET'])
def compare_product(product_id):
    if 'username' in session and session['role'] == 'customer':
        conn = get_db_connection()
        if not conn:
            return jsonify({'success': False, 'message': 'Database connection error. Please try again later.'})

        try:
            cursor = conn.cursor()
            # Fetch vendor-specific details for the product
            query = """
            SELECT vp.VendorProductID, vp.Price, cf.ManufacturingEmissions, cf.PackingEmissions, cf.ShippingEmissions,
                   cf.TotalCarbonFootprint, vp.ProductQuantity, v.Username AS VendorName
            FROM VendorProduct vp
            JOIN Vendor v ON vp.VendorID = v.VendorID
            JOIN Product p ON vp.ProductID = p.ProductID
            LEFT JOIN CarbonFootprint cf ON p.ProductID = cf.ProductID
            WHERE p.ProductID = %s
            """
            cursor.execute(query, (product_id,))
            vendor_info = cursor.fetchall()

            # Fetch product shared details
            cursor.execute("SELECT ProductName, Category FROM Product WHERE ProductID = %s", (product_id,))
            product_info = cursor.fetchone()
            
            if not vendor_info or not product_info:
                return jsonify({'success': False, 'message': 'Product not found.'})
                
            return jsonify({
                'success': True,
                'vendor_info': vendor_info,
                'product_info': product_info
            })
        except Error as e:
            return jsonify({'success': False, 'message': f'Database error: {str(e)}'})
        finally:
            conn.close()
    return jsonify({'success': False, 'message': 'You must be logged in as a customer.'})


@app.route('/edit_product/<int:vendor_product_id>', methods=['GET', 'POST'])
def edit_product(vendor_product_id):
    if 'username' in session and session['role'] == 'vendor':
        conn = get_db_connection()
        if not conn:
            flash('Database connection error. Please try again later.', 'error')
            return redirect(url_for('vendor_dashboard'))

        try:
            cursor = conn.cursor()
            if request.method == 'POST':
                # Get form data
                price = request.form['price']
                production_emissions = request.form['production_emissions']
                shipping_emissions = request.form['shipping_emissions']
                quantity = request.form['quantity']

                # Update VendorProduct table
                query = """
                UPDATE VendorProduct
                SET Price = %s, ProductionCarbonFootprintCost = %s,
                    ShippingEmissions = %s, ProductQuantity = %s
                WHERE VendorProductID = %s
                """
                cursor.execute(query, (price, production_emissions, shipping_emissions, quantity, vendor_product_id))
                conn.commit()
                
                flash('Product updated successfully!', 'success')
                return redirect(url_for('vendor_dashboard'))

            # Fetch product details for the form
            query = """
            SELECT vp.Price, vp.ProductionCarbonFootprintCost, vp.ShippingEmissions, vp.ProductQuantity, p.ProductName
            FROM VendorProduct vp
            JOIN Product p ON vp.ProductID = p.ProductID
            WHERE vp.VendorProductID = %s
            """
            cursor.execute(query, (vendor_product_id,))
            product = cursor.fetchone()
            
            return render_template('edit_product.html', 
                                title='Edit Product',
                                product=product)
        except Error as e:
            flash(f'Database error: {str(e)}', 'error')
            return redirect(url_for('vendor_dashboard'))
        finally:
            conn.close()
    return redirect(url_for('login'))


@app.route('/vendor_analytics')
def vendor_analytics():
    if 'username' in session and session['role'] == 'vendor':
        conn = get_db_connection()
        if not conn:
            flash('Database connection error. Please try again later.', 'error')
            return redirect(url_for('vendor_dashboard'))

        try:
            cursor = conn.cursor()
            # Get VendorID from the session
            cursor.execute("SELECT VendorID FROM Vendor WHERE Username = %s", (session['username'],))
            vendor_id = cursor.fetchone()['VendorID']

            # Fetch analytics data
            query = """
            SELECT p.ProductName, SUM(op.Quantity) AS TotalSales,
                   SUM(op.Quantity * vp.ProductionCarbonFootprintCost) AS TotalManufacturingEmissions,
                   SUM(op.Quantity * vp.ShippingEmissions) AS TotalShippingEmissions
            FROM OrderProduct op
            JOIN VendorProduct vp ON op.VendorProductID = vp.VendorProductID
            JOIN Product p ON vp.ProductID = p.ProductID
            WHERE vp.VendorID = %s
            GROUP BY p.ProductName
            """
            cursor.execute(query, (vendor_id,))
            analytics = cursor.fetchall()
            
            return render_template('vendor_analytics.html', 
                                title='Vendor Analytics',
                                analytics=analytics)
        except Error as e:
            flash(f'Database error: {str(e)}', 'error')
            return redirect(url_for('vendor_dashboard'))
        finally:
            conn.close()
    return redirect(url_for('login'))


@app.route('/add_product', methods=['GET', 'POST'])
def add_product():
    if 'username' in session and session['role'] == 'vendor':
        if request.method == 'POST':
            product_name = request.form['product_name']
            category = request.form['category']
            price = request.form['price']
            production_emissions = request.form['production_emissions']
            shipping_emissions = request.form['shipping_emissions']
            quantity = request.form['quantity']

            conn = get_db_connection()
            if not conn:
                flash('Database connection error. Please try again later.', 'error')
                return redirect(url_for('vendor_dashboard'))

            try:
                cursor = conn.cursor()
                # Get VendorID
                cursor.execute("SELECT VendorID FROM Vendor WHERE Username = %s", (session['username'],))
                vendor_id = cursor.fetchone()['VendorID']

                # Insert into Product table
                cursor.execute("""
                INSERT INTO Product (ProductName, Category, VendorID, ProductionCarbonFootprintCost, ProductQuantity, ShippingEmissions)
                VALUES (%s, %s, %s, %s, %s, %s)
                """, (product_name, category, vendor_id, production_emissions, quantity, shipping_emissions))
                product_id = cursor.lastrowid

                # Insert into CarbonFootprint table
                cursor.execute("""
                INSERT INTO CarbonFootprint (ProductID, ManufacturingEmissions, PackingEmissions, ShippingEmissions)
                VALUES (%s, %s, %s, %s)
                """, (product_id, production_emissions, 0, shipping_emissions))

                # Insert price and vendor-specific details
                cursor.execute("""
                INSERT INTO VendorProduct (ProductID, VendorID, Price, ProductionCarbonFootprintCost, ShippingEmissions, ProductQuantity)
                VALUES (%s, %s, %s, %s, %s, %s)
                """, (product_id, vendor_id, price, production_emissions, shipping_emissions, quantity))

                conn.commit()
                flash('Product added successfully!', 'success')
                return redirect(url_for('vendor_dashboard'))
            except Error as e:
                flash(f'Database error: {str(e)}', 'error')
                return redirect(url_for('vendor_dashboard'))
            finally:
                conn.close()
        else:
            # GET request - show the add product form
            return render_template('add_product.html', title='Add New Product')
    return redirect(url_for('login'))


@app.route('/order_details/<int:order_id>')
def order_details(order_id):
    if 'username' in session and session['role'] == 'customer':
        conn = get_db_connection()
        if not conn:
            flash('Database connection error. Please try again later.', 'error')
            return redirect(url_for('order_history'))

        try:
            cursor = conn.cursor()
            # Get CustomerID from the session
            cursor.execute("SELECT CustomerID FROM Customer WHERE Username = %s", (session['username'],))
            customer_id = cursor.fetchone()['CustomerID']

            # Verify the order belongs to the customer
            cursor.execute("""
            SELECT OrderID, TotalCost, TotalFootprint, OrderDate, PaymentMethod, DeliveryStatus
            FROM Orders
            WHERE OrderID = %s AND CustomerID = %s
            """, (order_id, customer_id))
            order = cursor.fetchone()
            
            if not order:
                flash('Order not found or you do not have permission to view it.', 'error')
                return redirect(url_for('order_history'))
            
            # Get order items
            cursor.execute("""
            SELECT p.ProductName as name, v.Username as vendor_name, 
                   vp.Price as price, op.Quantity as quantity, 
                   (vp.Price * op.Quantity) as subtotal,
                   cf.TotalCarbonFootprint as carbon_footprint,
                   CONCAT('https://via.placeholder.com/100x100?text=', p.ProductName) as image_url
            FROM OrderProduct op
            JOIN VendorProduct vp ON op.VendorProductID = vp.VendorProductID
            JOIN Product p ON vp.ProductID = p.ProductID
            JOIN Vendor v ON vp.VendorID = v.VendorID
            LEFT JOIN CarbonFootprint cf ON p.ProductID = cf.ProductID
            WHERE op.OrderID = %s
            """, (order_id,))
            order_items = cursor.fetchall()
            
            return render_template('order_details.html', 
                                title='Order Details',
                                order=order,
                                order_items=order_items)
        except Error as e:
            flash(f'Database error: {str(e)}', 'error')
            return redirect(url_for('order_history'))
        finally:
            conn.close()
    return redirect(url_for('login'))


if __name__ == '__main__':
    app.run(debug=True)
