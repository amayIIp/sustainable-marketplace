-- ===================================================
-- Sustainable Marketplace – Database Schema
-- ===================================================
-- E-commerce platform with carbon footprint tracking
-- for eco-conscious shopping.
-- ===================================================

CREATE DATABASE IF NOT EXISTS sustainable_marketplace;
USE sustainable_marketplace;

-- -------------------------------------------------
-- Customer Table
-- -------------------------------------------------
CREATE TABLE Customer (
    CustomerID      INT AUTO_INCREMENT PRIMARY KEY,
    Username        VARCHAR(50)  NOT NULL UNIQUE,
    Password        VARCHAR(255) NOT NULL,
    Email           VARCHAR(100),
    FullName        VARCHAR(100),
    Address         VARCHAR(255),
    CreatedAt       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- -------------------------------------------------
-- Vendor Table
-- -------------------------------------------------
CREATE TABLE Vendor (
    VendorID        INT AUTO_INCREMENT PRIMARY KEY,
    Username        VARCHAR(50)  NOT NULL UNIQUE,
    Password        VARCHAR(255) NOT NULL,
    Email           VARCHAR(100),
    CompanyName     VARCHAR(100),
    Address         VARCHAR(255),
    CreatedAt       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- -------------------------------------------------
-- Product Table
-- -------------------------------------------------
CREATE TABLE Product (
    ProductID                       INT AUTO_INCREMENT PRIMARY KEY,
    ProductName                     VARCHAR(100) NOT NULL,
    Category                        VARCHAR(50),
    VendorID                        INT,
    ProductionCarbonFootprintCost   DECIMAL(10, 2) DEFAULT 0,
    ProductQuantity                 INT DEFAULT 0,
    ShippingEmissions               DECIMAL(10, 2) DEFAULT 0,
    CreatedAt                       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (VendorID) REFERENCES Vendor(VendorID)
);

-- -------------------------------------------------
-- Carbon Footprint Table
-- -------------------------------------------------
CREATE TABLE CarbonFootprint (
    FootprintID             INT AUTO_INCREMENT PRIMARY KEY,
    ProductID               INT NOT NULL,
    ManufacturingEmissions  DECIMAL(10, 2) DEFAULT 0,
    PackingEmissions        DECIMAL(10, 2) DEFAULT 0,
    ShippingEmissions       DECIMAL(10, 2) DEFAULT 0,
    TotalCarbonFootprint    DECIMAL(10, 2) GENERATED ALWAYS AS 
        (ManufacturingEmissions + PackingEmissions + ShippingEmissions) STORED,
    FOREIGN KEY (ProductID) REFERENCES Product(ProductID)
);

-- -------------------------------------------------
-- VendorProduct Table (many-to-many: Vendor ↔ Product)
-- -------------------------------------------------
CREATE TABLE VendorProduct (
    VendorProductID                 INT AUTO_INCREMENT PRIMARY KEY,
    ProductID                       INT NOT NULL,
    VendorID                        INT NOT NULL,
    Price                           DECIMAL(10, 2) NOT NULL,
    ProductionCarbonFootprintCost   DECIMAL(10, 2) DEFAULT 0,
    ShippingEmissions               DECIMAL(10, 2) DEFAULT 0,
    ProductQuantity                 INT DEFAULT 0,
    FOREIGN KEY (ProductID) REFERENCES Product(ProductID),
    FOREIGN KEY (VendorID)  REFERENCES Vendor(VendorID)
);

-- -------------------------------------------------
-- Cart Table
-- -------------------------------------------------
CREATE TABLE Cart (
    CartID          INT AUTO_INCREMENT PRIMARY KEY,
    CustomerID      INT NOT NULL,
    ProductID       INT NOT NULL,
    VendorProductID INT NOT NULL,
    Quantity        INT DEFAULT 1,
    FOREIGN KEY (CustomerID)      REFERENCES Customer(CustomerID),
    FOREIGN KEY (ProductID)       REFERENCES Product(ProductID),
    FOREIGN KEY (VendorProductID) REFERENCES VendorProduct(VendorProductID)
);

-- -------------------------------------------------
-- Orders Table
-- -------------------------------------------------
CREATE TABLE Orders (
    OrderID         INT AUTO_INCREMENT PRIMARY KEY,
    CustomerID      INT NOT NULL,
    TotalCost       DECIMAL(10, 2) DEFAULT 0,
    TotalFootprint  DECIMAL(10, 2) DEFAULT 0,
    OrderDate       DATE,
    OrderQuantity   INT DEFAULT 0,
    PaymentMethod   VARCHAR(50) DEFAULT 'credit_card',
    DeliveryStatus  ENUM('Pending', 'Shipped', 'Delivered', 'Cancelled') DEFAULT 'Pending',
    FOREIGN KEY (CustomerID) REFERENCES Customer(CustomerID)
);

-- -------------------------------------------------
-- OrderProduct Table (many-to-many: Order ↔ Product)
-- -------------------------------------------------
CREATE TABLE OrderProduct (
    OrderProductID  INT AUTO_INCREMENT PRIMARY KEY,
    OrderID         INT NOT NULL,
    ProductID       INT NOT NULL,
    Quantity        INT DEFAULT 1,
    VendorProductID INT NOT NULL,
    FOREIGN KEY (OrderID)         REFERENCES Orders(OrderID),
    FOREIGN KEY (ProductID)       REFERENCES Product(ProductID),
    FOREIGN KEY (VendorProductID) REFERENCES VendorProduct(VendorProductID)
);

-- ===================================================
-- Sample Data
-- ===================================================

-- Customers
INSERT INTO Customer (Username, Password, Email, FullName) VALUES
('customer1', 'pass123', 'alice@example.com',  'Alice Johnson'),
('customer2', 'pass123', 'bob@example.com',    'Bob Williams');

-- Vendors
INSERT INTO Vendor (Username, Password, Email, CompanyName) VALUES
('vendor1', 'pass123', 'eco@greenco.com',     'GreenCo Supplies'),
('vendor2', 'pass123', 'info@earthgoods.com', 'Earth Goods Inc.');

-- Products
INSERT INTO Product (ProductName, Category, VendorID, ProductionCarbonFootprintCost, ProductQuantity, ShippingEmissions) VALUES
('Organic Cotton T-Shirt',  'Clothing',    1, 2.50, 100, 0.80),
('Bamboo Toothbrush',       'Personal Care', 1, 0.30, 500, 0.10),
('Recycled Notebook',       'Stationery',  2, 0.80, 300, 0.20),
('Solar Phone Charger',     'Electronics', 2, 5.00,  50, 1.50),
('Reusable Water Bottle',   'Lifestyle',   1, 1.20, 200, 0.40);

-- Carbon Footprint
INSERT INTO CarbonFootprint (ProductID, ManufacturingEmissions, PackingEmissions, ShippingEmissions) VALUES
(1, 2.50, 0.30, 0.80),
(2, 0.30, 0.05, 0.10),
(3, 0.80, 0.10, 0.20),
(4, 5.00, 0.50, 1.50),
(5, 1.20, 0.15, 0.40);

-- VendorProduct
INSERT INTO VendorProduct (ProductID, VendorID, Price, ProductionCarbonFootprintCost, ShippingEmissions, ProductQuantity) VALUES
(1, 1, 29.99,  2.50, 0.80, 100),
(2, 1,  4.99,  0.30, 0.10, 500),
(3, 2,  7.49,  0.80, 0.20, 300),
(4, 2, 34.99,  5.00, 1.50,  50),
(5, 1, 14.99,  1.20, 0.40, 200);
