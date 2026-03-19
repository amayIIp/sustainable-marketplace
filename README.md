# 🌿 Sustainable Marketplace

A full-stack e-commerce platform with integrated **carbon footprint tracking**, enabling eco-conscious shopping. Built with **Flask** and **MySQL**, featuring dual dashboards for customers and vendors, complete order lifecycle management, and sustainability analytics.

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=flat&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-2.x-000000?style=flat&logo=flask)
![MySQL](https://img.shields.io/badge/MySQL-8.0-4479A1?style=flat&logo=mysql&logoColor=white)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=flat&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=flat&logo=css3&logoColor=white)

---

## ✨ Features

### 🛒 Customer Side
- **Product Browsing** — Search and filter products by name or category
- **Carbon Footprint Comparison** — View manufacturing, packing, and shipping emissions per product
- **Shopping Cart** — Add/remove items with real-time subtotal and carbon impact
- **Checkout & Payment** — Complete order flow with payment method selection
- **Order History** — Track past orders, delivery status, and cumulative carbon footprint

### 🏪 Vendor Side
- **Product Management** — Add, edit, and delete products with pricing and emission data
- **Order Tracking** — View and manage incoming orders
- **Sustainability Analytics** — Dashboard showing total sales, carbon emissions breakdown, and environmental impact metrics
- **Carbon Ranking** — Vendor sustainability scoring and ranking

### 🌍 Sustainability
- **Per-Product Carbon Tracking** — Manufacturing + Packing + Shipping emissions
- **Order-Level Aggregation** — Total carbon footprint per transaction
- **Vendor Analytics** — Emissions breakdown by product to identify improvement areas

## 🏗️ Architecture

```
sustainable_marketplace/
├── app.py                          # Flask backend (routes, DB queries, session mgmt)
├── templates/
│   ├── base.html                   # Base template with navigation and styling
│   ├── home.html                   # Landing page
│   ├── login.html                  # Role-based login (customer / vendor)
│   ├── customer_dashboard.html     # Product listing with search
│   ├── cart.html                   # Shopping cart view
│   ├── checkout.html               # Payment and order summary
│   ├── order_confirmation.html     # Post-checkout confirmation
│   ├── order_history.html          # Customer order history
│   ├── order_details.html          # Individual order breakdown
│   ├── vendor_dashboard.html       # Vendor product management
│   ├── vendor_orders.html          # Vendor incoming orders
│   ├── vendor_analytics.html       # Sales and carbon analytics
│   ├── add_product.html            # Add new product form
│   ├── edit_product.html           # Edit product details
│   ├── product_details.html        # Product detail modal
│   └── compare_product.html        # Cross-vendor product comparison
├── static/
│   ├── css/                        # Stylesheets
│   └── js/                         # Client-side scripts
├── schema.sql                      # MySQL database schema + sample data
└── requirements.txt                # Python dependencies
```

## 🗄️ Database Schema

```
┌──────────┐     ┌───────────────┐     ┌──────────┐
│ Customer │     │ VendorProduct │     │  Vendor  │
├──────────┤     ├───────────────┤     ├──────────┤
│ ID       │     │ VendorProdID  │     │ ID       │
│ Username │     │ ProductID ────┼──┐  │ Username │
│ Password │     │ VendorID ─────┼──┼──│          │
└────┬─────┘     │ Price         │  │  └──────────┘
     │           │ Quantity      │  │
     │           └───────┬───────┘  │
     │                   │          │
┌────▼─────┐     ┌───────▼───────┐  │  ┌─────────────────┐
│   Cart   │     │   Product     │◄─┘  │ CarbonFootprint  │
├──────────┤     ├───────────────┤     ├─────────────────┤
│ CartID   │     │ ProductID ────┼─────│ ProductID       │
│ CustID   │     │ ProductName   │     │ Manufacturing   │
│ ProdID   │     │ Category      │     │ Packing         │
│ Quantity │     └───────┬───────┘     │ Shipping        │
└──────────┘             │             │ TotalFootprint  │
                 ┌───────▼───────┐     └─────────────────┘
                 │    Orders     │
                 ├───────────────┤
                 │ OrderID       │
                 │ CustomerID    │
                 │ TotalCost     │
                 │ TotalFootprint│
                 │ PaymentMethod │
                 │ DeliveryStatus│
                 └───────┬───────┘
                         │
                 ┌───────▼───────┐
                 │ OrderProduct  │
                 ├───────────────┤
                 │ OrderID       │
                 │ ProductID     │
                 │ Quantity      │
                 │ VendorProdID  │
                 └───────────────┘
```

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, Flask |
| Database | MySQL 8.0, PyMySQL |
| Frontend | HTML5, CSS3, JavaScript |
| Templating | Jinja2 |
| Sessions | Flask sessions (server-side) |

## 🚀 Getting Started

### Prerequisites
- Python 3.9+
- MySQL 8.0+

### Installation

```bash
# Clone the repository
git clone https://github.com/amayIIp/sustainable-marketplace.git
cd sustainable-marketplace

# Create virtual environment
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows

# Install dependencies
pip install -r requirements.txt

# Set up the database
mysql -u root -p < schema.sql

# Run the application
python app.py
```

Open `http://localhost:5000` to access the marketplace.

### Default Credentials
| Role | Username | Password |
|---|---|---|
| Customer | `customer1` | `pass123` |
| Vendor | `vendor1` | `pass123` |

> **Note:** Update `app.py` with your MySQL credentials before running.

## 📸 Screenshots

> Screenshots can be added here after deployment.

## 📄 License

This project is for educational and demonstration purposes.
