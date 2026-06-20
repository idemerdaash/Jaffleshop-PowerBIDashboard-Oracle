import pandas as pd
import numpy as np 
import oracledb
from sqlalchemy import create_engine
import os


pd.set_option('display.float_format', lambda x: '{:.15f}'.format(x).rstrip('0').rstrip('.'))

import warnings
warnings.filterwarnings('ignore')



# 1. Define your connection parameters
username = "JFDB"
password = "8080"
host = "localhost" 
port = "1521"
service_name = "XEPDB1"
dsn = f"{host}:{port}/{service_name}"


# 2. List the tables you want to export
tables_to_export = ["CUSTOMER", "PRODUCT", "STORES", "ORDER", "ORDER_ITEMS", "SUPPLIES"]

# 3. Dictionary to store your DataFrames
dataframes = {}

try:
    # Connect to the Oracle Database
    print("Connecting to Oracle Database...")
    connection = oracledb.connect(user=username, password=password, dsn=dsn)
    
    # Loop through each table and read into a DataFrame
    for table in tables_to_export:
        print(f"Exporting {table}...")
        
        # Construct the SQL query
        query = f'SELECT * FROM JFDB."{table}"'
        print(f"Executing query: {query}")
        # Use pandas to read the SQL query directly into a DataFrame
        df = pd.read_sql(query, con=connection)
        
        # Store it in our dictionary
        dataframes[table] = df
        
        print(f"Successfully loaded {table} with {len(df)} rows.")

except Exception as e:
    print(f"An error occurred: {e}")

finally:
    # Clean up the connection
    if 'connection' in locals():
        connection.close()
        print("Database connection closed.")



df_customer_old = dataframes["CUSTOMER"]
df_product_old = dataframes["PRODUCT"]
df_stores_old = dataframes["STORES"]
df_order_old = dataframes["ORDER"]
df_order_items_old = dataframes["ORDER_ITEMS"]
df_supplies_old = dataframes["SUPPLIES"]


# Create DataFrame for CUSTOMER table:

# 1. Pull unique records based on the old UUID to avoid duplicating real people
df_customer_unique = df_customer_old.drop_duplicates(subset=['CUSTOMER_ID']).reset_index(drop=True)

# 2. Build the new DataFrame matching the ERD structure
df_customer = pd.DataFrame()

# 3. Generate the serial PK starting from 1
df_customer['Customer ID'] = np.arange(1, len(df_customer_unique) + 1)
df_customer['Customer Name'] = df_customer_unique['CUSTOMER_NAME']

# --- Step 2: Create the Mapping Link for Later Tables ---
# This links {'old_uuid': new_serial_integer}
customer_id_map = dict(zip(df_customer_unique['CUSTOMER_ID'], df_customer['Customer ID']))

# --- Step 3: Verify the Data ---
print(f"Successfully processed {len(df_customer)} unique customers.")
print("\nThe New df_customer Successfully Created!")


# Create DataFrame for PRODUCT table:

# --- Step 1: Calculate Product Costs from Supplies ---
# Group supplies by SKU and sum up the COST column
product_costs = df_supplies_old.groupby('SKU')['COST'].sum().reset_index()
product_costs.rename(columns={'COST': 'Calculated_Cost'}, inplace=True)

# --- Step 2: Merge Costs back into the Main Product Data ---
# This ensures every SKU gets its correct aggregated cost
df_product_merged = pd.merge(df_product_old, product_costs, on='SKU', how='left')

# Fill any products that don't use supplies with a cost of 0
df_product_merged['Calculated_Cost'] = df_product_merged['Calculated_Cost'].fillna(0)

# --- Step 3: Build the New ERD-Compliant DataFrame ---
df_product = pd.DataFrame()

# 1. Generate serial Primary Key starting from 1
df_product['Product ID'] = np.arange(1, len(df_product_merged) + 1)

# 2. Map structural columns and handle conversions
df_product['Product SKU'] = df_product_merged['SKU']
df_product['Product Category'] = df_product_merged['TYPE']

# Convert cents to dollars (e.g., 1100 cents -> 11.00)
df_product['Product Price'] = df_product_merged['PRICE'] / 100 

# Use our calculated aggregate sum of supplies
df_product['Product Cost'] = df_product_merged['Calculated_Cost'] / 100

df_product['Product Name'] = df_product_merged['PRODUCT_NAME']
df_product['Product Description'] = df_product_merged['DESCRIPTION']

# --- Step 4: Create the Product ID Mapping Link ---
# We will absolutely need this later to build "Order Details" and "Store Product Details"
product_id_map = dict(zip(df_product['Product SKU'], df_product['Product ID']))

# --- Step 5: Verify the Results ---
print(f"Successfully processed {len(df_product)} products matching the ERD schema.")
print("\nThe New df_product Successfully Created!")


# Create DataFrame for STORES table:

# --- Step 1: Build the New ERD-Compliant Store DataFrame ---
df_store = pd.DataFrame()

# 1. Generate serial Primary Key starting from 1
df_store['Store ID'] = np.arange(1, len(df_stores_old) + 1)

# 2. Map old columns directly to the new ERD attribute names
df_store['Store Name'] = df_stores_old['STORE_NAME']
df_store['Store Open Date'] = pd.to_datetime(df_stores_old['OPEN_DATE'])  # Ensuring it's a true date type
df_store['Store Tax Rate'] = df_stores_old['TAX_RATE']

# --- Step 2: Create the Store ID Mapping Link ---
# This links {'old_store_uuid': new_serial_integer}
store_id_map = dict(zip(df_stores_old['STORE_ID'], df_store['Store ID']))

# --- Step 3: Verify the Results ---
print(f"Successfully processed {len(df_store)} store locations matching the ERD schema.")
print("\nThe New df_store Successfully Created!")


# Create DataFrame for STORES PRODUCT DETAILS table:

# --- Step 1: Link Order Items to their respective Stores ---
# Merge order items with orders to bring the STORE_ID column alongside the SKUs
df_merged_sales = pd.merge(
    df_order_items_old[['ORDER_ID', 'SKU']], 
    df_order_old[['ORDER_ID', 'STORE_ID']], 
    on='ORDER_ID', 
    how='inner'
)

# --- Step 2: Aggregate quantities by Store and SKU ---
# Count how many times each SKU was purchased at each stor
df_sales_counts = df_merged_sales.groupby(['STORE_ID', 'SKU']).size().reset_index(name='Quantity')

# --- Step 3: Map old UUIDs/SKUs to the new ERD Serial IDs ---
df_store_product_details = pd.DataFrame()

# 1. Generate the serial Primary Key starting from 1
df_store_product_details['Store Product ID'] = np.arange(1, len(df_sales_counts) + 1)

# 3. Swap out old IDs for the new serial numbers using our saved maps
df_store_product_details['Store ID'] = df_sales_counts['STORE_ID'].map(store_id_map)
df_store_product_details['Product ID'] = df_sales_counts['SKU'].map(product_id_map)


# --- Step 4: Drop any rows that couldn't be mapped (just in case) ---
df_store_product_details.dropna(subset=['Store ID', 'Product ID'], inplace=True)
df_store_product_details['Store ID'] = df_store_product_details['Store ID'].astype(int)
df_store_product_details['Product ID'] = df_store_product_details['Product ID'].astype(int)

# --- Step 5: Verify the Results ---
print(f"Successfully processed {len(df_store_product_details)} store-product relationship rows.")
print("\nThe New df_store_product_details Successfully Created!")


# Create DataFrame for ITEM table:

# 1. Pull unique raw items based on the item name to build the master registry
df_unique_items = df_supplies_old.drop_duplicates(subset=['SUPPLY_ITEM_NAME']).reset_index(drop=True)

df_item = pd.DataFrame()

# 2. Generate the serial PK starting from 1
df_item['Item ID'] = np.arange(1, len(df_unique_items) + 1)

# 3. Map values and convert 'true'/'false' strings to binary numbers (1/0)
df_item['Item Name'] = df_unique_items['SUPPLY_ITEM_NAME']
df_item['Item Cost'] = df_unique_items['COST']/100
df_item['Item Perishable'] = df_unique_items['PERISHABLE'].map({'true': 1, 'false': 0})

# 4. Create an Item Mapping Dictionary so we can build the bridge table next
item_id_map = dict(zip(df_item['Item Name'], df_item['Item ID']))

# --- Verify Item Table ---
print(f"Successfully processed {len(df_item)} items matching the ERD schema.")
print("\nThe New df_item Successfully Created!")


# Create DataFrame for ITEM-PRODUCT-DETAILS Table:

df_item_product_details = pd.DataFrame()

# 1. Generate the serial PK starting from 1 for every relationship row
df_item_product_details['Item Product ID'] = np.arange(1, len(df_supplies_old) + 1)

# 2. Use our map networks to swap text names and SKUs for their new serial IDs
df_item_product_details['Item ID'] = df_supplies_old['SUPPLY_ITEM_NAME'].map(item_id_map)
df_item_product_details['Product ID'] = df_supplies_old['SKU'].map(product_id_map)

# --- Verify Bridge Table ---
print(f"Successfully processed {len(df_item_product_details)} relationships matching the ERD schema.")
print("\nThe New df_item_product_details Successfully Created!")


# Create DataFrame for ORDER table:

# --- Step 1: Create the Clean Order DataFrame ---
df_order = pd.DataFrame()

# 1. Generate the serial Primary Key starting from 1
df_order['Order ID'] = np.arange(1, len(df_order_old) + 1)

# 2. Convert and map the Order Date
df_order['Order Date'] = pd.to_datetime(df_order_old['ORDER_DATE'])

# 3. Use our mapping networks to translate UUIDs into serial integers
# Using .map() is lightning fast even on millions of rows
df_order['Customer ID'] = df_order_old['CUSTOMER_NAME'].map(customer_id_map)
df_order['Store ID'] = df_order_old['STORE_ID'].map(store_id_map)

# --- Step 2: Create the Order ID Mapping Link ---
# CRITICAL: We need this to link df_order_items_old to the new Order IDs!
# Key: 'old_order_uuid' -> Value: new_serial_order_id
order_id_map = dict(zip(df_order_old['ORDER_ID'], df_order['Order ID']))

# --- Step 3: Verify the Results ---
print(f"Successfully processed {len(df_order)} orders matching the ERD schema.")
print("\nThe New df_order Successfully Created!")

# Create DataFrame for ORDER DETAILS table:

# Group by Order and SKU to find the quantity of each product sold per order
df_details_base = df_order_items_old.groupby(['ORDER_ID', 'SKU']).size().reset_index(name='Quantity')


# 1. Merge Product Price and Product Cost from our clean df_product
df_details_merged = pd.merge(
    df_details_base, 
    df_product[['Product SKU', 'Product ID', 'Product Price', 'Product Cost']], 
    left_on='SKU', 
    right_on='Product SKU', 
    how='inner'
)

# 2. Link back to df_order_old to bring in the original STORE_ID (UUID string)
df_details_merged = pd.merge(
    df_details_merged,
    df_order_old[['ORDER_ID', 'STORE_ID']],
    on='ORDER_ID',
    how='inner'
)

# 🌟 FIX: Map the old STORE_ID UUID strings to our new Store ID integers!
df_details_merged['Store ID'] = df_details_merged['STORE_ID'].map(store_id_map)

# 3. Now they are both integers, the merge will work perfectly!
df_details_merged = pd.merge(
    df_details_merged,
    df_store[['Store ID', 'Store Tax Rate']],
    on='Store ID',
    how='inner'
)


df_order_details = pd.DataFrame()

# Primary Key & Foreign Keys
df_order_details['Order Details ID'] = np.arange(1, len(df_details_merged) + 1)
df_order_details['Order ID'] = df_details_merged['ORDER_ID'].map(order_id_map)
df_order_details['Product ID'] = df_details_merged['Product ID']

# Mapping base variables
df_order_details['Order Details Price'] = df_details_merged['Product Price']
df_order_details['Order Details Quantity'] = df_details_merged['Quantity']

# FORMULA 1: Total Price = Price * Quantity * (1 + Tax Rate)
# Note: Usually total retail price includes tax added to it, so we use (1 + tax_rate)
df_order_details['Order Details Total Price'] = (
    df_order_details['Order Details Price'] * df_order_details['Order Details Quantity'] * (1 + df_details_merged['Store Tax Rate'])
).round(2)

# FORMULA 2: Profit = Total Price - Tax Amount - Total Base Cost
# Tax Amount = Total Price * (Tax Rate / (1 + Tax Rate)) to back-calculate standard tax collected, 
# or simpler based on your prompt text logic: Total Price - (Total Price * Tax Rate) - (Product Cost * Quantity)
tax_deduction = (df_order_details['Order Details Price'] * df_order_details['Order Details Quantity']) * df_details_merged['Store Tax Rate']
total_manufacturing_cost = df_details_merged['Product Cost'] * df_order_details['Order Details Quantity']

df_order_details['Order Details Profit'] = (
    df_order_details['Order Details Total Price'] - tax_deduction - total_manufacturing_cost
).round(2)

df_order_details['Order Details Cost'] = (total_manufacturing_cost).round(2) 
df_order_details['Order Details Tax'] = (tax_deduction).round(2)
df_order_details['Order Details Tax Rate'] = (df_details_merged['Store Tax Rate'])


# Drop any rows that couldn't map an Order ID safely
df_order_details.dropna(subset=['Order ID'], inplace=True)
df_order_details['Order ID'] = df_order_details['Order ID'].astype(int)

print(f"Successfully processed {len(df_order_details)} order detail lines.")
print("\nThe New df_order_details Successfully Created!")



df_customer = df_customer.dropna(how='all').drop_duplicates(keep='last')
df_customer = df_customer.reset_index(drop=True)


# strip whitespace from the 'Customer Name' column
df_customer['Customer Name'] = df_customer['Customer Name'].str.strip()


df_product = df_product.dropna(how='all').drop_duplicates(keep='last')
df_product = df_product.reset_index(drop=True)

# title and strip whitespace from the columns
df_product['Product SKU'] = df_product['Product SKU'].str.strip()
df_product['Product Category'] = df_product['Product Category'].str.strip().str.title()
df_product['Product Name'] = df_product['Product Name'].str.strip().str.title()
df_product['Product Description'] = df_product['Product Description'].str.strip().str.title()


df_store = df_store.dropna(how='all').drop_duplicates(keep='last')
df_store = df_store.reset_index(drop=True)

# title and strip whitespace from the columns
df_store['Store Name'] = df_store['Store Name'].str.strip().str.title()



df_store_product_details = df_store_product_details.dropna(how='all').drop_duplicates(keep='last')
df_store_product_details = df_store_product_details.reset_index(drop=True)


df_item = df_item.dropna(how='all').drop_duplicates(keep='last')
df_item = df_item.reset_index(drop=True)

# title and strip whitespace from the columns
df_item['Item Name'] = df_item['Item Name'].str.strip().str.title()


df_item_product_details = df_item_product_details.dropna(how='all').drop_duplicates(keep='last')
df_item_product_details = df_item_product_details.reset_index(drop=True)


df_order = df_order.dropna(how='all').drop_duplicates(keep='last')
df_order = df_order.reset_index(drop=True)


df_order_details = df_order_details.dropna(how='all').drop_duplicates(keep='last')
df_order_details = df_order_details.reset_index(drop=True)






# Import Process: 
# 1. Database connection configuration
username = "JAFFLESHOP"
password = "8080"
host = "localhost" 
port = "1521"
service_name = "XEPDB1"
dsn = f"{host}:{port}/{service_name}"

# 2. Configuration mapping: (DataFrame, "Oracle_Table_Name", [Exact DB Column Names])
# Modify the array strings to match your EXACT Oracle table column names!
upload_plan = [
    (df_customer, "CUSTOMER", ["CUSTOMER_ID", "CUSTOMER_NAME"]),
    
    (df_store, "STORE", ["STORE_ID", "STORE_NAME", "STORE_OPEN_DATE", "STORE_TAX_RATE"]),
    
    (df_product, "PRODUCT", ["PRODUCT_ID", "PRODUCT_SKU", "PRODUCT_CATEGORY", 
                             "PRODUCT_PRICE", "PRODUCT_COST", "PRODUCT_NAME", "PRODUCT_DESCRIPTION"]),
    
    (df_item, "ITEM", ["ITEM_ID", "ITEM_NAME", "ITEM_COST", "ITEM_PERISHABLE"]),
    
    (df_item_product_details, "ITEM_PRODUCT_DETAILS", ["ITEM_PRODUCT_ID", "ITEM_ID", "PRODUCT_ID"]),
    
    (df_store_product_details, "STORE_PRODUCT_DETAILS", ["STORE_PRODUCT_ID", "STORE_ID", "PRODUCT_ID"]),
    
    (df_order, 'ORDERS', ["ORDER_ID", "ORDER_DATE", "CUSTOMER_ID", "STORE_ID"]), # Adjust "ORDER_TABLE" if name is different
    
    (df_order_details, "ORDER_DETAILS", ["ORDER_DETAILS_ID", "ORDER_ID", "PRODUCT_ID", 
                                         "ORDER_DETAILS_PRICE", "ORDER_DETAILS_QUANTITY", 
                                         "ORDER_DETAILS_TOTAL_PRICE", "ORDER_DETAILS_PROFIT","ORDER_DETAILS_COST",
                                         "ORDER_DETAILS_TAX","ORDER_DETAILS_TAX_RATE"])
]

BATCH_SIZE = 50000  # Loads 50k rows at a time to keep RAM safe

try:
    print("Connecting to Oracle Database...")
    connection = oracledb.connect(user=username, password=password, dsn=dsn)
    cursor = connection.cursor()
    print("Connected successfully. Starting bulk data migration...\n")
    
    for df, table_name, columns in upload_plan:
        print(f"Preparing upload for table: {table_name} ({len(df)} rows)...")
        
        # Build the dynamic SQL insert statement: INSERT INTO TABLE (col1, col2) VALUES (:1, :2)
        placeholders = ", ".join([f":{i+1}" for i in range(len(columns))])
        col_names = ", ".join(columns)
        sql_query = f'INSERT INTO JAFFLESHOP."{table_name}" ({col_names}) VALUES ({placeholders})'
        
        # Convert DataFrame values to native Python types, replacing NaNs with None (Oracle NULL)
        df_clean = df.replace({np.nan: None})
        
        # Ensure dates are converted to string format that Oracle's auto-timestamp handles well
        for col in df_clean.columns:
            if df_clean[col].dtype == 'datetime64[ns]':
                df_clean[col] = df_clean[col].dt.strftime('%Y-%m-%d %H:%M:%S')
        
        # Convert rows into a list of tuples for executemany
        rows_to_insert = list(df_clean.itertuples(index=False, name=None))
        
        # Execute in batches
        for i in range(0, len(rows_to_insert), BATCH_SIZE):
            batch = rows_to_insert[i:i + BATCH_SIZE]
            cursor.executemany(sql_query, batch)
            
        print(f" Successfully inserted all records into {table_name}.")
        
    # Commit all changes to the database permanently
    print("\nCommitting changes to Oracle DB...")
    connection.commit()
    print("🎉 All data successfully imported! You can now view them instantly inside Toad.")

except Exception as e:
    print(f"\n❌ Migration Failed! Rolling back changes. Error: {e}")
    if 'connection' in locals():
        connection.rollback()

finally:
    if 'cursor' in locals():
        cursor.close()
    if 'connection' in locals():
        connection.close()
        print("Database connection safely closed.")