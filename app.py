from flask import Flask, flash, render_template, request, redirect, url_for, session
import mysql.connector
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "mysecretkey"

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        # ADMIN LOGIN
        if username == "admin" and password == "123":

            session.clear()

            session['admin_logged_in'] = True
            session['admin_name'] = "Administrator"

            return redirect('/admin/orders')

        # USER LOGIN
        cursor.execute("""
            SELECT *
            FROM users
            WHERE email=%s AND password=%s
        """, (username, password))

        user = cursor.fetchone()

        if user:

            session.clear()

            session['user_id'] = user[0]
            session['user_name'] = user[1]
            session['user_email'] = user[2]

            return redirect('/shop')

        return render_template(
            'login.html',
            error='Invalid Username or Password'
        )

    return render_template('login.html')



@app.route('/logout')
def logout():

    session.clear()

    return redirect('/')



UPLOAD_FOLDER = "static/images"

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Srinivas",
    database="myhomebakery"
)

cursor = db.cursor()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/admin/orders')
def admin_orders():

    if 'admin_logged_in' not in session:
        return redirect('/login')

    cursor.execute("""
        SELECT *
        FROM orders
        WHERE status='Pending'
        ORDER BY order_id DESC
    """)

    orders = cursor.fetchall()

    return render_template(
        'orders.html',
        orders=orders
    )


@app.route('/packed_order/<int:order_id>')
def packed_order(order_id):

    if 'admin_logged_in' not in session:
        return redirect('/login')

    cursor.execute(
        """
        UPDATE orders
        SET status='Packed'
        WHERE order_id=%s
        """,
        (order_id,)
    )

    db.commit()

    return redirect('/admin/orders')

@app.route('/order_details/<int:order_id>')
def order_details(order_id):

    if 'admin_logged_in' not in session:
        return redirect('/login')

    cursor.execute(
        """
        SELECT *
        FROM orders
        WHERE order_id=%s
        """,
        (order_id,)
    )

    order = cursor.fetchone()

    return render_template(
        'order_details.html',
        order=order
    )


@app.route('/admin/packed')
def packed():

    if 'admin_logged_in' not in session:
        return redirect('/login')

    cursor.execute("""
        SELECT *
        FROM orders
        WHERE status='Packed'
        ORDER BY order_id DESC
    """)

    orders = cursor.fetchall()

    return render_template(
        'packed.html',
        orders=orders
    )


@app.route('/deliver_order/<int:order_id>')
def deliver_order(order_id):

    if 'admin_logged_in' not in session:
        return redirect('/login')

    cursor.execute(
        """
        UPDATE orders
        SET status='Delivered'
        WHERE order_id=%s
        """,
        (order_id,)
    )

    db.commit()

    return redirect('/admin/packed')

@app.route('/admin/delivered')
def delivered():

    if 'admin_logged_in' not in session:
        return redirect('/login')

    cursor.execute("""
        SELECT *
        FROM orders
        WHERE status='Delivered'
        ORDER BY order_id DESC
    """)

    orders = cursor.fetchall()

    return render_template(
        'delivered.html',
        orders=orders
    )


@app.route('/delete_order/<int:order_id>', methods=['POST'])
def delete_order(order_id):

    if 'admin_logged_in' not in session:
        return redirect('/login')

    admin_password = request.form['admin_password']

    if admin_password != "123":
        return "Incorrect Admin Password"
    cursor.execute(
        "DELETE FROM orders WHERE order_id=%s",
        (order_id,)
    )
    db.commit()
    return redirect('/admin/delivered')




@app.route('/admin/add-items')
def add_items():

    if not session.get('admin_logged_in'):
        return redirect('/login')

    return render_template('add_items.html')


@app.route('/admin/see-items')
def see_items():

    if not session.get('admin_logged_in'):
        return redirect('/login')
    search = request.args.get('search', '')
    category = request.args.get('category', '')
    sort = request.args.get('sort', '')

    query = """
        SELECT *
        FROM items
        WHERE 1=1
    """
    values = []
    if search:
        query += """
            AND (
                name LIKE %s
                OR flavour LIKE %s
            )
        """

        values.append(f"%{search}%")
        values.append(f"%{search}%")
    if category:
        query += " AND category=%s "
        values.append(category)

    if sort == "low_high":
        query += " ORDER BY offer_price ASC "

    elif sort == "high_low":
        query += " ORDER BY offer_price DESC "

    elif sort == "a_z":
        query += " ORDER BY name ASC "

    elif sort == "z_a":
        query += " ORDER BY name DESC "

    cursor.execute(query, values)

    items = cursor.fetchall()

    return render_template(
        "see_items.html",
        items=items
    )

@app.route('/admin/users')
def users():
    if not session.get('admin_logged_in'):
        return redirect('/login')


    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()

    return render_template(
        'users.html',
        users=users
    )


# ---------------- Register ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        address = request.form['address']
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        if password != confirm_password:
            return "Passwords do not match"

        sql = """
        INSERT INTO users
        (name,email,phone,address,password)
        VALUES(%s,%s,%s,%s,%s)
        """

        values = (name, email, phone, address, password)

        cursor.execute(sql, values)
        db.commit()

        return redirect('/login')

    return render_template('register.html')


@app.route('/add_item', methods=['POST'])
def add_item():
    image = request.files['image']
    filename = secure_filename(image.filename)
    image.save(
        os.path.join(
            app.config['UPLOAD_FOLDER'],
            filename
        )
    )

    name = request.form['name']
    flavour = request.form['flavour']
    category = request.form['category']
    price = request.form['price']
    offer_price = request.form['offer_price']

    sql = """
    INSERT INTO items
    (image,name,flavour,category,price,offer_price)
    VALUES(%s,%s,%s,%s,%s,%s)
    """

    values = (
        filename,
        name,
        flavour,
        category,
        price,
        offer_price
    )

    cursor.execute(sql, values)
    db.commit()

    return redirect('/admin/see-items')

@app.route('/admin')
def admin():
    if not session.get('admin_logged_in'):
        return redirect('/login')
    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()
    cursor.execute("SELECT * FROM items")
    items = cursor.fetchall()
    return render_template(
        "admin_dashboard.html",
        users=users,
        items=items
    )

@app.route('/edit_item/<int:id>')
def edit_item(id):

    cursor.execute(
        "SELECT * FROM items WHERE id=%s",
        (id,)
    )

    item = cursor.fetchone()

    return render_template(
        'edit_item.html',
        item=item
    )

@app.route('/update_item/<int:id>', methods=['POST'])
def update_item(id):

    name = request.form['name']
    flavour = request.form['flavour']
    category = request.form['category']
    price = request.form['price']
    offer_price = request.form['offer_price']

    sql = """
    UPDATE items
    SET name=%s,
        flavour=%s,
        category=%s,
        price=%s,
        offer_price=%s
    WHERE id=%s
    """

    cursor.execute(
        sql,
        (
            name,
            flavour,
            category,
            price,
            offer_price,
            id
        )
    )
    db.commit()
    return redirect('/admin/see-items')


@app.route('/delete_item/<int:id>')
def delete_item(id):

    cursor.execute(
        "DELETE FROM items WHERE id=%s",
        (id,)
    )

    db.commit()

    return redirect('/admin/see-items')

@app.route('/buy/<int:id>')
def buy(id):

    if 'user_id' not in session:
        return redirect('/login')

    cursor.execute(
        "SELECT * FROM items WHERE id=%s",
        (id,)
    )

    item = cursor.fetchone()

    return render_template(
        'buy.html',
        item=item
    )



@app.route('/buy_cart')
def buy_cart():
    return render_template('buy.html', cart=session.get('cart', []))



@app.route('/add_to_cart/<int:item_id>')
def add_to_cart(item_id):

    # 🔒 CHECK LOGIN FIRST
    if 'user_id' not in session:
        return redirect('/login')

    cursor.execute("SELECT * FROM items WHERE id=%s", (item_id,))
    item = cursor.fetchone()

    if not item:
        return redirect('/shop')

    cart_item = {
        "id": item[0],
        "image": item[1],
        "name": item[2],
        "flavour": item[3],
        "offer_price": float(item[6]),
        "qty": 1
    }

    # create cart
    if 'cart' not in session:
        session['cart'] = []

    # update qty if exists
    for c in session['cart']:
        if c['id'] == item_id:
            c['qty'] += 1
            session.modified = True
            return redirect('/shop')

    session['cart'].append(cart_item)
    session.modified = True

    return redirect('/cart')






@app.route('/cart')
def cart():

    return render_template(
        'cart.html',
        cart=session.get('cart', [])
    )


@app.route('/remove_from_cart/<int:item_id>')
def remove_from_cart(item_id):

    cart = session.get('cart', [])

    cart = [item for item in cart if item['id'] != item_id]

    session['cart'] = cart
    session.modified = True

    return redirect('/cart')





@app.route('/place_order', methods=['POST'])
def place_order():

    if 'user_id' not in session:
        return redirect('/login')

    cart = session.get('cart', [])

    if len(cart) == 0:
        return "Cart is empty"

    customer_name = request.form['customer_name']
    phone = request.form['phone']
    address = request.form['address']

    email = session['user_email']

    updated_cart = []

    # 🔥 UPDATE QUANTITIES FROM FORM FIRST
    for item in cart:

        qty_key = f"qty_{item['id']}"

        if qty_key in request.form:
            item['qty'] = int(request.form[qty_key])

        updated_cart.append(item)

    # replace session cart with updated values
    session['cart'] = updated_cart
    session.modified = True

    # 🔥 INSERT INTO DB WITH CORRECT QTY
    for item in updated_cart:

        total_price = item['offer_price'] * item['qty']

        cursor.execute("""
            INSERT INTO orders
            (image, product_name, flavour, quantity,
             customer_name, phone, address, total_price, email, status)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,'Pending')
        """, (
            item['image'],
            item['name'],
            item['flavour'],
            item['qty'],
            customer_name,
            phone,
            address,
            total_price,
            email
        ))

    db.commit()

    session['cart'] = []

    return redirect('/user-dashboard')



@app.route('/checkout')
def checkout():

    if 'user_id' not in session:
        return redirect('/login')

    cart = session.get('cart', [])

    if len(cart) == 0:
        return "Cart is empty"

    return render_template('checkout.html', cart=cart)


@app.route('/debug-cart')
def debug_cart():
    return str(session.get('cart'))



@app.route('/shop')
def shop():

    search = request.args.get('search', '')
    sort = request.args.get('sort', '')

    query = "SELECT * FROM items WHERE 1=1"

    values = []

    if search:

        query += """
        AND (
            name LIKE %s
            OR flavour LIKE %s
            OR category LIKE %s
        )
        """

        values.extend([
            f"%{search}%",
            f"%{search}%",
            f"%{search}%"
        ])

    if sort == "low_high":
        query += " ORDER BY offer_price ASC "

    elif sort == "high_low":
        query += " ORDER BY offer_price DESC "

    elif sort == "a_z":
        query += " ORDER BY name ASC "

    elif sort == "z_a":
        query += " ORDER BY name DESC "

    cursor.execute(query, values)

    items = cursor.fetchall()

    return render_template(
        "shop.html",
        items=items
    )

@app.route('/user-dashboard')
def user_dashboard():

    if 'user_id' not in session:
        return redirect('/login')

    cursor.execute(
        """
        SELECT *
        FROM orders
        WHERE email=%s
        ORDER BY order_id DESC
        """,
        (session['user_email'],)
    )

    orders = cursor.fetchall()

    return render_template(
        'user_dashboard.html',
        orders=orders
    )



@app.route('/contact', methods=['GET', 'POST'])
def contact():

    if request.method == 'POST':

        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        message = request.form['message']

        cursor = db.cursor()

        cursor.execute("""
            INSERT INTO contact
            (name, email, phone, message)
            VALUES (%s, %s, %s, %s)
        """, (name, email, phone, message))

        db.commit()

        cursor.close()
        # conn.close()

        flash('Message sent successfully!', 'success')

        return redirect('/contact')

    return render_template('contact.html')


@app.route('/admin/contact-details')
def admin_contact_details():
    if not session.get('admin_logged_in'):
        return redirect('/login')

    cursor = db.cursor()

    cursor.execute("""
        SELECT id, name, email, phone, message, created_at
        FROM contact
        ORDER BY id DESC
    """)

    contacts = cursor.fetchall()

    cursor.close()
    # conn.close()

    return render_template(
        'contact_details.html',
        contacts=contacts
    )

if __name__ == '__main__':
    app.run(debug=True)