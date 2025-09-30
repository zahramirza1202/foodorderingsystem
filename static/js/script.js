// Add item to cart
function addToCart(id, name, price, restaurant_id) {
  let cart = JSON.parse(localStorage.getItem("cart")) || [];
  let existing = cart.find(i => i.id === id);

  if (existing) {
    existing.qty += 1;
  } else {
    cart.push({ 
      id, 
      name, 
      price: parseFloat(price), 
      qty: 1, 
      restaurant_id  // ✅ store restaurant ID
    });
  }

  localStorage.setItem("cart", JSON.stringify(cart));
  alert(`${name} added to cart!`);
}

// Load cart (for cart.html)
function loadCart() {
  let cart = JSON.parse(localStorage.getItem("cart")) || [];
  let list = document.getElementById("cart-list");
  let totalElement = document.getElementById("total");
  let total = 0;

  if (!list || !totalElement) return; // safeguard if called outside cart page

  list.innerHTML = "";

  if (cart.length === 0) {
    list.innerHTML = "<li>Your cart is empty</li>";
    totalElement.innerText = "";
    return;
  }     

  cart.forEach((item, index) => {
    let price = parseFloat(item.price) || 0;
    let qty = item.qty || 1;
    total += price * qty;

    let li = document.createElement("li");
    li.innerHTML = `
      ${item.name} - $${price.toFixed(2)} x ${qty}
      <button onclick="removeItem(${index})">❌</button>
    `;
    list.appendChild(li);
  });

  totalElement.innerText = "Total: $" + total.toFixed(2);
}

// Remove item (decrement qty or delete)
function removeItem(index) {
  let cart = JSON.parse(localStorage.getItem("cart")) || [];
  if (cart[index].qty > 1) {
    cart[index].qty -= 1;
  } else {
    cart.splice(index, 1);
  }
  localStorage.setItem("cart", JSON.stringify(cart));
  loadCart();
}

// Clear cart completely
function clearCart() {
  localStorage.removeItem("cart");
  loadCart();
}

// Checkout
async function checkout() {
  let cart = JSON.parse(localStorage.getItem("cart")) || [];
  if (cart.length === 0) {
    alert("Your cart is empty!");
    return;
  }

  let user_id = 1; // hardcoded for now

  // ✅ Group items by restaurant
  let grouped = {};
  cart.forEach(item => {
    if (!grouped[item.restaurant_id]) grouped[item.restaurant_id] = [];
    grouped[item.restaurant_id].push({
      menu_item_id: item.id,
      qty: item.qty
    });
  });

  try {
    // ✅ Send multiple orders
    for (let [restaurant_id, items] of Object.entries(grouped)) {
      let order = { user_id, restaurant_id, items };
      console.log("Sending order:", order);

      let res = await fetch("/api/orders", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(order),
      });

      if (!res.ok) {
        let err = await res.json();
        alert("❌ Failed to place order for restaurant " + restaurant_id + ": " + (err.error || "Unknown error"));
        return; // stop if one fails
      }
    }

    alert("✅ Orders placed successfully!");
    localStorage.removeItem("cart"); 
    window.location.href = "/orders"; 

  } catch (err) {
    console.error("Checkout error:", err);
    alert("Something went wrong while checking out");
  }
}