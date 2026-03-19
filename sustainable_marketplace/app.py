from flask import Flask, render_template, request, redirect, url_for, session
import pymysql

app = Flask(__name__)
app.secret_key = 'f6264ffc945bad89177864b02cdba7e3'  # Change this to a unique value for session security


# Database connection function
def get_db_connection():
    return pymysql.connect(
        host='localhost',
        user='root',
        password='root',  # Replace with your MySQL root password
        database='sustainable_marketplace',
        cursorclass=pymysql.cursors.DictCursor
    )


# Routes
@app.route('/')
def home():
    return render_template('home.html')  # Landing page


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']

        conn = get_db_connection()
        cursor = conn.cursor()
        if role == 'customer':
            query = "SELECT * FROM Customer WHERE Username=%s AND Password=%s"
        elif role == 'vendor':
            query = "SELECT * FROM Vendor WHERE Username=%s AND Password=%s"
        else:
            return "Invalid role!", 400

        cursor.execute(query, (username, password))
        user = cursor.fetchone()
        conn.close()

        if user:
            session['username'] = user['Username']
            session['role'] = role
            if role == 'customer':
                return redirect(url_for('customer_dashboard'))
            elif role == 'vendor':
                return redirect(url_for('vendor_dashboard'))
        else:
            return "Invalid credentials!", 401

    return render_template('login.html')


@app.route('/customer_dashboard', methods=['GET'])
def customer_dashboard():
    if 'username' in session and session['role'] == 'customer':
        search_query = request.args.get('search', '')
        conn = get_db_connection()
        cursor = conn.cursor()

        # Search for products
        if search_query:
            query = """
            SELECT p.ProductID, p.ProductName, p.Category, p.Price, c.TotalCarbonFootprint
            FROM Product p
            LEFT JOIN CarbonFootprint c ON p.ProductID = c.ProductID
            WHERE p.ProductName LIKE %s OR p.Category LIKE %s
            """
            cursor.execute(query, (f'%{search_query}%', f'%{search_query}%'))
        else:
            query = """
            SELECT p.ProductID, p.ProductName, p.Category, p.Price, c.TotalCarbonFootprint
            FROM Product p
            LEFT JOIN CarbonFootprint c ON p.ProductID = c.ProductID
            """
            cursor.execute(query)

        products = cursor.fetchall()
        conn.close()
        return render_template('customer_dashboard.html', username=session['username'], products=products)
    return redirect(url_for('login'))





@app.route('/view_cart')
def view_cart():
    if 'username' in session and session['role'] == 'customer':
        conn = get_db_connection()
        cursor = conn.cursor()

        # Get CustomerID from the session
        cursor.execute("SELECT CustomerID FROM Customer WHERE Username = %s", (session['username'],))
        customer_id = cursor.fetchone()['CustomerID']

        # Fetch cart items
        query = """
        SELECT p.ProductName, vp.Price, c.Quantity, (vp.Price * c.Quantity) AS Subtotal
        FROM Cart c
        JOIN VendorProduct vp ON c.VendorProductID = vp.VendorProductID
        JOIN Product p ON vp.ProductID = p.ProductID
        WHERE c.CustomerID = %s
        """
        cursor.execute(query, (customer_id,))
        cart_items = cursor.fetchall()

        # Calculate total
        total_query = """
        SELECT SUM(vp.Price * c.Quantity) AS Total
        FROM Cart c
        JOIN VendorProduct vp ON c.VendorProductID = vp.VendorProductID
        WHERE c.CustomerID = %s
        """
        cursor.execute(total_query, (customer_id,))
        total = cursor.fetchone()['Total']

        conn.close()
        return render_template('cart.html', cart_items=cart_items, total=total)
    return redirect(url_for('login'))



@app.route('/checkout', methods=['POST'])
def checkout():
    if 'username' in session and session['role'] == 'customer':
        conn = get_db_connection()
        cursor = conn.cursor()

        # Get CustomerID from the session
        cursor.execute("SELECT CustomerID FROM Customer WHERE Username = %s", (session['username'],))
        customer_id = cursor.fetchone()['CustomerID']

        # Calculate total cost and total footprint
        cursor.execute("""
        SELECT SUM(p.Price * c.Quantity) AS TotalCost,
               SUM(cf.TotalCarbonFootprint * c.Quantity) AS TotalFootprint
        FROM Cart c
        JOIN Product p ON c.ProductID = p.ProductID
        LEFT JOIN CarbonFootprint cf ON p.ProductID = cf.ProductID
        WHERE c.CustomerID = %s
        """, (customer_id,))
        totals = cursor.fetchone()
        total_cost = totals['TotalCost']
        total_footprint = totals['TotalFootprint']

        # Insert order
        cursor.execute("""
        INSERT INTO Orders (CustomerID, TotalCost, TotalFootprint, OrderDate, OrderQuantity, PaymentMethod, DeliveryStatus)
        VALUES (%s, %s, %s, CURDATE(), (SELECT SUM(Quantity) FROM Cart WHERE CustomerID = %s), 'Credit Card', 'Pending')
        """, (customer_id, total_cost, total_footprint, customer_id))
        conn.commit()

        # Clear the cart
        cursor.execute("DELETE FROM Cart WHERE CustomerID = %s", (customer_id,))
        conn.commit()
        conn.close()

        return "Order placed successfully! Redirecting to your dashboard.", 200
    return redirect(url_for('login'))


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/order_history')
def order_history():
    if 'username' in session and session['role'] == 'customer':
        conn = get_db_connection()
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

        conn.close()
        return render_template('order_history.html', orders=orders)
    return redirect(url_for('login'))
@app.route('/vendor_dashboard')
def vendor_dashboard():
    if 'username' in session and session['role'] == 'vendor':
        conn = get_db_connection()
        cursor = conn.cursor()

        # Get VendorID from the session
        cursor.execute("SELECT VendorID FROM Vendor WHERE Username = %s", (session['username'],))
        vendor_id = cursor.fetchone()['VendorID']

        # Fetch vendor-specific products
        query = """
        SELECT vp.VendorProductID, p.ProductName, p.Category, vp.Price, vp.ProductQuantity
        FROM VendorProduct vp
        JOIN Product p ON vp.ProductID = p.ProductID
        WHERE vp.VendorID = %s
        """
        cursor.execute(query, (vendor_id,))
        products = cursor.fetchall()
        conn.close()

        return render_template('vendor_dashboard.html', products=products)
    return redirect(url_for('login'))


@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    if 'username' in session and session['role'] == 'customer':
        vendor_product_id = request.form.get('vendor_product_id')
        print("DEBUG: VendorProductID received:", vendor_product_id)  # Debugging

        if not vendor_product_id:
            return "Error: No vendor-product selected.", 400

        # Get CustomerID from the session
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT CustomerID FROM Customer WHERE Username = %s", (session['username'],))
        customer_id = cursor.fetchone()['CustomerID']

        # Check if the vendor-product already exists in the cart
        cursor.execute("SELECT Quantity FROM Cart WHERE CustomerID = %s AND VendorProductID = %s", (customer_id, vendor_product_id))
        cart_item = cursor.fetchone()

        if cart_item:
            # Update quantity if the vendor-product exists
            cursor.execute("UPDATE Cart SET Quantity = Quantity + 1 WHERE CustomerID = %s AND VendorProductID = %s", (customer_id, vendor_product_id))
        else:
            # Add new vendor-product to the cart
            cursor.execute("INSERT INTO Cart (CustomerID, VendorProductID, Quantity) VALUES (%s, %s, 1)", (customer_id, vendor_product_id))

        conn.commit()
        conn.close()

        return redirect(url_for('view_cart'))
    return redirect(url_for('login'))




@app.route('/delete_product/<int:product_id>', methods=['POST'])
def delete_product(product_id):
    if 'username' in session and session['role'] == 'vendor':
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM VendorProduct WHERE ProductID = %s", (product_id,))
        conn.commit()
        conn.close()
        return redirect(url_for('vendor_dashboard'))
    return redirect(url_for('login'))


@app.route('/vendor_orders')
def vendor_orders():
    if 'username' in session and session['role'] == 'vendor':
        conn = get_db_connection()
        cursor = conn.cursor()

        # Get VendorID from the session
        cursor.execute("SELECT VendorID FROM Vendor WHERE Username = %s", (session['username'],))
        vendor_id = cursor.fetchone()['VendorID']

        # Retrieve orders related to the vendor's products
        query = """
        SELECT o.OrderID, o.OrderDate, p.ProductName, op.Quantity, 
               (op.Quantity * p.Price) AS SubtotalCost, o.DeliveryStatus
        FROM Orders o
        JOIN OrderProduct op ON o.OrderID = op.OrderID
        JOIN Product p ON op.ProductID = p.ProductID
        WHERE p.VendorID = %s
        ORDER BY o.OrderDate DESC
        """
        cursor.execute(query, (vendor_id,))
        orders = cursor.fetchall()
        conn.close()

        return render_template('vendor_orders.html', orders=orders)
    return redirect(url_for('login'))

@app.route('/product_details/<int:product_id>', methods=['GET'])
def product_details(product_id):
    if 'username' in session and session['role'] == 'customer':
        conn = get_db_connection()
        cursor = conn.cursor()

        # Fetch product details
        query = """
        SELECT p.ProductName, p.Category, v.Username AS VendorName, p.Price, 
               p.ProductionCarbonFootprintCost, p.ShippingEmissions
        FROM Product p
        JOIN Vendor v ON p.VendorID = v.VendorID
        WHERE p.ProductID = %s
        """
        cursor.execute(query, (product_id,))
        product_info = cursor.fetchall()
        conn.close()

        # Calculate total carbon footprint for each vendor offering the product
        for product in product_info:
            product['TotalCarbonFootprint'] = product['ProductionCarbonFootprintCost'] + product['ShippingEmissions']

        return render_template('product_details.html', product_info=product_info)
    return redirect(url_for('login'))

@app.route('/compare_product/<int:product_id>', methods=['GET'])
def compare_product(product_id):
    if 'username' in session and session['role'] == 'customer':
        conn = get_db_connection()
        cursor = conn.cursor()

        # Fetch vendor-specific details for the product
        query = """
        SELECT vp.VendorProductID, vp.Price, vp.ProductionCarbonFootprintCost, vp.ShippingEmissions,
               vp.ProductQuantity, v.Username AS VendorName,
               (vp.ProductionCarbonFootprintCost + vp.ShippingEmissions) AS TotalCarbonFootprint
        FROM VendorProduct vp
        JOIN Vendor v ON vp.VendorID = v.VendorID
        WHERE vp.ProductID = %s
        """
        cursor.execute(query, (product_id,))
        vendor_info = cursor.fetchall()

        # Fetch product shared details
        cursor.execute("SELECT ProductName, Category FROM Product WHERE ProductID = %s", (product_id,))
        product_info = cursor.fetchone()

        conn.close()

        return render_template('compare_product.html', vendor_info=vendor_info, product_info=product_info)
    return redirect(url_for('login'))

@app.route('/edit_product/<int:vendor_product_id>', methods=['GET', 'POST'])
def edit_product(vendor_product_id):
    print("DEBUG: VendorProductID received:", vendor_product_id)
    if 'username' in session and session['role'] == 'vendor':
        conn = get_db_connection()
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
            conn.close()

            return redirect(url_for('vendor_dashboard'))

        # Fetch product details for the form
        query = """
        SELECT vp.Price, vp.ProductionCarbonFootprintCost, vp.ShippingEmissions, vp.ProductQuantity
        FROM VendorProduct vp
        WHERE vp.VendorProductID = %s
        """
        cursor.execute(query, (vendor_product_id,))
        product = cursor.fetchone()
        conn.close()

        return render_template('edit_product.html', product=product)
    return redirect(url_for('login'))

@app.route('/vendor_analytics')
def vendor_analytics():
    if 'username' in session and session['role'] == 'vendor':
        conn = get_db_connection()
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
        conn.close()

        return render_template('vendor_analytics.html', analytics=analytics)
    return redirect(url_for('login'))

@app.route('/add_product', methods=['POST'])
def add_product():
    if 'username' in session and session['role'] == 'vendor':
        product_name = request.form['product_name']
        category = request.form['category']
        price = request.form['price']  # For VendorProduct table
        production_emissions = request.form['production_emissions']
        shipping_emissions = request.form['shipping_emissions']
        quantity = request.form['quantity']

        conn = get_db_connection()
        cursor = conn.cursor()

        # Get VendorID
        cursor.execute("SELECT VendorID FROM Vendor WHERE Username = %s", (session['username'],))
        vendor_id = cursor.fetchone()['VendorID']

        # Insert into Product table
        cursor.execute("""
        INSERT INTO Product (ProductName, Category, ProductionCarbonFootprintCost, ProductQuantity, ShippingEmissions)
        VALUES (%s, %s, %s, %s, %s)
        """, (product_name, category, production_emissions, quantity, shipping_emissions))
        product_id = cursor.lastrowid

        # Insert price and vendor-specific details
        cursor.execute("""
        INSERT INTO VendorProduct (ProductID, VendorID, Price)
        VALUES (%s, %s, %s)
        """, (product_id, vendor_id, price))

        conn.commit()
        conn.close()
        return redirect(url_for('vendor_dashboard'))
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)
