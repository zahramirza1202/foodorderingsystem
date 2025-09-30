from flask import Flask,request, jsonify
from flask_cors import CORS 
import sqlite3
from datetime import datetime

app = Flask(__name__)
CORS(app)

DB="food.db"

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = db()
    c = conn.cursor()


    # --- Users table ---
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        address TEXT
    )""")
    
    # --- Restaurants table ---
    c.execute("""CREATE TABLE IF NOT EXISTS restaurants(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        location TEXT,
        image_url TEXT
    )""")
    
    # --- Menu Items table ---
    c.execute("""CREATE TABLE IF NOT EXISTS menu_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        restaurant_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        price REAL NOT NULL,
        image TEXT,
        FOREIGN KEY (restaurant_id) REFERENCES restaurants(id)
    )""")
    
    # --- Orders table ---
 # --- Orders table ---
    c.execute("""CREATE TABLE IF NOT EXISTS orders(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        restaurant_id INTEGER,                -- ✅ allow NULL for mixed orders
        status TEXT NOT NULL DEFAULT 'PLACED',
        created_at TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id),
        FOREIGN KEY(restaurant_id) REFERENCES restaurants(id)
    )""")

    # --- Order Items table ---
    c.execute("""CREATE TABLE IF NOT EXISTS order_items(
        order_id INTEGER NOT NULL,
        menu_item_id INTEGER NOT NULL,
        qty INTEGER NOT NULL,
        FOREIGN KEY(order_id) REFERENCES orders(id),
        FOREIGN KEY(menu_item_id) REFERENCES menu_items(id)
    )""")
    
    # --- Seed users ---
    if c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        c.executemany("INSERT INTO users(name,address) VALUES(?,?)", [
            ("Alice","221B Baker St"),
            ("Bob","742 Evergreen Ter")
        ])
   
    # --- Seed restaurants ---
    if c.execute("SELECT COUNT(*) FROM restaurants").fetchone()[0] == 0:
        c.executemany("INSERT INTO restaurants(name,location,image_url) VALUES(?,?,?)", [
           ("Pizza Planet","Downtown","https://media-assets.swiggy.com/swiggy/image/upload/fl_lossy,f_auto,q_auto,w_300,h_300,c_fit/FOOD_CATALOG/IMAGES/CMS/2024/8/30/59eeedeb-8786-4930-ae99-6fadb01051d5_b5bdc8c2-8bdf-4249-a65d-525f08fb3ecc.jpg"),
           ("Curry House","Riverside","https://b.zmtcdn.com/data/pictures/chains/9/21403929/dd6c751c68908b3fe2227904eaf8fad0.jpg?fit=around|750:500&crop=750:500;*,*")
    ])
        conn.commit()
    
    # --- Seed menu items ---
   
        rp = c.execute("SELECT id FROM restaurants WHERE name='Pizza Planet'").fetchone()
        rc = c.execute("SELECT id FROM restaurants WHERE name='Curry House'").fetchone()
        
        if rp and rc:
         rp = rp[0]
         rc = rc[0]
        
    if c.execute("SELECT COUNT(*) FROM menu_items").fetchone()[0] == 0:
     c.executemany("INSERT INTO menu_items(restaurant_id,name,price,image) VALUES(?,?,?,?)", [
        (rp, "Margherita", 400, "https://cookingitalians.com/wp-content/uploads/2024/11/Margherita-Pizza.jpg"),
        (rp, "Pepperoni", 379, "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcT2tIfPZPVKR5G4QuzGK8Nui5-xdgbr10ZNJN3hC_t3YmltygxxcVYRIvVfKT2ToG5Q_zE&usqp=CAU"),
        (rp, "Veggie", 349, "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQzWTJcVZiVZ6K3fNt4O_k0BclH38Y8RNCPscgZyxgUbR4audFUClBQWcDYNlApIvn78JE&usqp=CAU"),
        (rc, "Butter Chicken", 200, "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRx4A9StxvzeIe4OIqlMVOG6riYYQUsRKQFW33Wj3CTPxXomHAPXmw4nRFj_wYflz7Db-I&usqp=CAU"),
        (rc, "Chana Masala", 160, "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcS6NZudyMI2-zE4MIesxF6s8w8E5Svt2V0Dc3bqhMiNG-br10cE1t8ygf4AoIcyY_ZYXwc&usqp=CAU"),
        (rc, "Garlic Naan", 80, "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcS5BDZ2FVQ1FR4pin3twJdE8NLZMiyL204rdm58eJiL8VTKtdfKMZDMIn6iq3UKKEWan_4&usqp=CAU")
    ])
    
    conn.commit()
    conn.close()

# ----------- REST: Restaurants -----------
@app.route("/api/restaurants", methods=["GET"])
def restaurants():
    conn = db()
    rows = conn.execute("SELECT id,name,location,image_url FROM restaurants").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/restaurants/<int:rid>/menu", methods=["GET"])
def restaurant_menu(rid):
    conn = db()
    if not conn.execute("SELECT 1 FROM restaurants WHERE id=?", (rid,)).fetchone():
        conn.close()
        return jsonify({"error":"Restaurant not found"}), 404
    items = conn.execute("SELECT id,name,price,image FROM menu_items WHERE restaurant_id=?", (rid,)).fetchall()
    conn.close()
    return jsonify([dict(i) for i in items])

# ----------- REST: Orders -----------
@app.route("/api/orders", methods=["POST"])
def create_order():
    """
    Accepts JSON:
    { "user_id": 1, "items": [{"menu_item_id":5,"qty":2}, ...] }
    Optional: "restaurant_id": N  (if you want single-restaurant validation)
    """
    data = request.get_json() or {}
    app.logger.info("Create order payload: %s", data)

    user_id = data.get("user_id")
    items = data.get("items", [])
    restaurant_id = data.get("restaurant_id", None)  # optional

    if not user_id or not items:
        return jsonify({"error": "user_id and items required"}), 400

    conn = db()
    c = conn.cursor()
    try:
        # user exists?
        if not c.execute("SELECT 1 FROM users WHERE id=?", (user_id,)).fetchone():
            return jsonify({"error": "User not found"}), 404

        # validate items exist, optionally validate they belong to restaurant_id if provided
        for it in items:
            mid = it.get("menu_item_id")
            try:
                qty = int(it.get("qty", 0))
            except:
                qty = 0
            if not mid or qty <= 0:
                return jsonify({"error": "Each item needs menu_item_id and positive qty"}), 400

            row = c.execute("SELECT restaurant_id FROM menu_items WHERE id=?", (mid,)).fetchone()
            if not row:
                return jsonify({"error": f"Menu item {mid} not found"}), 404

            if restaurant_id is not None:
                # force numeric comparison
                if int(row["restaurant_id"]) != int(restaurant_id):
                    return jsonify({"error": f"Menu item {mid} not in restaurant {restaurant_id}"}), 400

        # insert order (restaurant_id can be NULL for mixed orders)
        created_at = datetime.utcnow().isoformat()
        c.execute(
            "INSERT INTO orders(user_id, restaurant_id, status, created_at) VALUES(?,?,?,?)",
            (user_id, restaurant_id if restaurant_id is not None else None, "PLACED", created_at)
        )
        oid = c.lastrowid

        # insert order items
        c.executemany(
            "INSERT INTO order_items(order_id, menu_item_id, qty) VALUES(?,?,?)",
            [(oid, int(it["menu_item_id"]), int(it["qty"])) for it in items]
        )

        conn.commit()
        return jsonify({"message": "Order placed", "order_id": oid}), 201

    except Exception as e:
        conn.rollback()
        app.logger.exception("Order creation failed")
        return jsonify({"error": "Internal server error", "details": str(e)}), 500
    finally:
        conn.close()

@app.route("/api/users/<int:uid>/orders", methods=["GET"])
def user_orders(uid):
    conn = db()
    orders = conn.execute("""
      SELECT o.id, o.restaurant_id, r.name AS restaurant, o.status, o.created_at
      FROM orders o 
      JOIN restaurants r ON r.id = o.restaurant_id
      WHERE o.user_id = ? 
      ORDER BY o.id DESC
    """, (uid,)).fetchall()

    orders_data = []
    for o in orders:
        items = conn.execute("""
          SELECT m.name, m.price, oi.qty
          FROM order_items oi 
          JOIN menu_items m ON m.id = oi.menu_item_id
          WHERE oi.order_id = ?
        """, (o["id"],)).fetchall()

        items_list = [dict(i) for i in items]
        total = round(sum(i["price"] * i["qty"] for i in items_list), 2)
        
        restaurants=list({i["restaurant"] for i in items_list})
        orders_data.append({
            "id": o["id"],
            "status": o["status"],
            "restaurant": o["restaurant"],   # ✅ include restaurant name
            "created_at": o["created_at"],
            "items": items_list,
            "total": total
        })

    conn.close()
    return jsonify(orders_data)

# ----------- (Optional) Admin: CRUD menu items -----------
@app.route("/api/restaurants/<int:rid>/menu", methods=["POST"])
def admin_add_menu(rid):
    data = request.get_json() or {}
    name = data.get("name"); price = data.get("price")
    if not name or price is None: return jsonify({"error":"name & price required"}), 400
    conn = db()
    if not conn.execute("SELECT 1 FROM restaurants WHERE id=?", (rid,)).fetchone():
        conn.close(); return jsonify({"error":"Restaurant not found"}), 404
    conn.execute("INSERT INTO menu_items(restaurant_id,name,price) VALUES(?,?,?)",(rid,name,float(price)))
    conn.commit(); conn.close()
    return jsonify({"message":"Menu item added"}), 201

@app.route("/api/menu/<int:item_id>", methods=["PUT","DELETE"])
def admin_update_or_delete(item_id):
    conn = db()
    if not conn.execute("SELECT 1 FROM menu_items WHERE id=?", (item_id,)).fetchone():
        conn.close(); return jsonify({"error":"Menu item not found"}), 404
    if request.method == "DELETE":
        conn.execute("DELETE FROM menu_items WHERE id=?", (item_id,))
        conn.commit(); conn.close()
        return jsonify({"message":"Menu item deleted"})
    data = request.get_json() or {}
    name = data.get("name"); price = data.get("price")
    if not name or price is None: conn.close(); return jsonify({"error":"name & price required"}), 400
    conn.execute("UPDATE menu_items SET name=?, price=? WHERE id=?", (name, float(price), item_id))
    conn.commit(); conn.close()
    return jsonify({"message":"Menu item updated"})

@app.route("/api/orders", methods=["GET"])
def get_orders():
    conn = db()
    c = conn.cursor()
    c.execute("""
        SELECT o.id, o.user_id, u.name as user_name, 
               o.restaurant_id, r.name as restaurant_name,
               o.status, o.created_at
        FROM orders o
        JOIN users u ON u.id = o.user_id
        LEFT JOIN restaurants r ON r.id = o.restaurant_id   -- ✅ LEFT JOIN (restaurant_id may be NULL)
        ORDER BY o.id DESC
    """)
    rows = c.fetchall()

    orders = []
    for row in rows:
        # fetch items for this order
        items = conn.execute("""
            SELECT m.name, m.price, oi.qty, m.restaurant_id
            FROM order_items oi
            JOIN menu_items m ON m.id = oi.menu_item_id
            WHERE oi.order_id=?
        """, (row["id"],)).fetchall()
        items = [dict(i) for i in items]

        total = round(sum(i["price"] * i["qty"] for i in items), 2)

        # ✅ Decide restaurant name
        restaurant_name = row["restaurant_name"]
        if not restaurant_name:  # if NULL, derive from items
            restaurant_ids = [i["name"] for i in items]  
            restaurant_name = ", ".join(set(restaurant_ids))

        # append order
        orders.append({
            "id": row["id"],
            "user": {"id": row["user_id"], "name": row["user_name"]},
            "restaurant": restaurant_name,
            "status": row["status"],
            "created_at": row["created_at"],
            "items": items,
            "total": total
        })

    conn.close()
    return jsonify(orders)
from flask import render_template

@app.route("/restaurants")
def restaurants_page():
    return render_template("index.html")

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/menu")
def menu_page():
    rid=request.args.get("rid")
    return render_template("menu.html",rid=rid)

@app.route("/cart")
def cart_page():
    return render_template("cart.html")

@app.route("/orders")
def orders_page():
    return render_template("orders.html")



if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5500)