# Jaffleshop Power BI Dashboard — Oracle Data Integration

![Dashboard Overview](<Assests/Dashboard Presentation/jaffleshop_dashboard Page 1 JPEG.jpg>)

## Project Overview

This repository presents a professional Oracle-to-Power BI data integration and analytics project for the Jaffleshop retail dataset. It includes data extraction, transformation, ERD modeling, and a Power BI dashboard designed to support store sales, product performance, customer analysis, and supply chain review.

## Key Deliverables

- `Assests/Dashboard Presentation/jaffleshop_dashboard - Oracle.pbix` — Power BI dashboard file for interactive business reporting.
- `Assests/Dashboard Presentation/jaffleshop_dashboard.pdf` — presentation-ready PDF export of dashboard pages.
- `Assests/ERD/jaffleshop-ERD-Oracle.jpg` — entity relationship diagram for the Oracle data model.
- `Assests/data_csv/JAFFLESHOP/` — exported CSV datasets used for reporting and validation.
- `Assests/DB/JFDB/jfdb_db.dmp` — Oracle database dump of the raw source dataset before ETL.
- `Assests/DB/JAFFLESHOP/jaffleshop_db.dmp` — Oracle database dump after ETL and analytics schema preparation.
- `main/jaffleshop_script_python.py` — Python ETL script for extracting Oracle tables and transforming them into the analysis schema.
- `main/jaffleshop_script_jupyter.ipynb` — Jupyter notebook for data preparation, exploration, and transformation.

## Data Sources

The project uses the following Oracle source tables in the `JFDB` schema:

- `CUSTOMER`
- `PRODUCT`
- `STORES`
- `ORDER`
- `ORDER_ITEMS`
- `SUPPLIES`

These tables are transformed into an analytics-ready schema and exported as CSV files for integration with Power BI.

## Solution Architecture

1. Extract data from Oracle using `oracledb` and `pandas`.
2. Transform raw table data into an ERD-compliant analytics schema.
3. Calculate product cost, sales relationships, and store-product detail mappings.
4. Load transformed data into Power BI for interactive dashboards and business insights.

## ETL Workflow

- `Assests/DB/JFDB/jfdb_db.dmp` is the raw Oracle dataset dump before ETL.
- The ETL process cleans, enriches, and restructures the `JFDB` source tables.
- Output is stored in the analytics-ready Oracle dump `Assests/DB/JAFFLESHOP/jaffleshop_db.dmp` after ETL.

## Project Structure

- `Assests/Dashboard Presentation/` — dashboard assets, Power BI file, PDF export, and page images.
- `Assests/data_csv/JAFFLESHOP/` — prepared CSV datasets exported from Oracle.
- `Assests/DB/JFDB/` — raw Oracle dump before ETL (`jfdb_db.dmp`).
- `Assests/DB/JAFFLESHOP/` — analytics-ready Oracle dump after ETL (`jaffleshop_db.dmp`).
- `Assests/ERD/` — database ERD image.
- `main/` — data engineering scripts and notebook.

## How to Use

### 1. Review the Data Assets

Browse the exported CSV files in `Assests/data_csv/JAFFLESHOP` and the ERD in `Assests/ERD/jaffleshop-ERD-Oracle.jpg`.

### 2. Run the ETL Script

Use the Python script in `main/jaffleshop_script_python.py` to connect to the Oracle database, extract source tables, and transform them into analysis-friendly DataFrames.

### 3. Open the Power BI Dashboard

Open `Assests/Dashboard Presentation/jaffleshop_dashboard - Oracle.pbix` in Power BI Desktop to view and interact with the final analytics solution.

## Technical Stack

- Python
- pandas
- NumPy
- oracledb
- Power BI Desktop
- Oracle Database

## Visual Summary

### Dashboard Preview

![Dashboard Page 2](<Assests/Dashboard Presentation/jaffleshop_dashboard Page 2 JPEG.jpg>)


### Additional Dashboard Insights

![Dashboard Page 3](<Assests/Dashboard Presentation/jaffleshop_dashboard Page 3 JPEG.jpg>)

### ERD Diagram

![ERD Overview](<Assests/ERD/jaffleshop-ERD-Oracle.jpg>)

## Notes

- Update database connection settings in `main/jaffleshop_script_python.py` or the notebook before execution.
- The repository includes raw assets and visual snapshots to support review and deployment.
- For GitHub display, the asset preview images are referenced directly from the repository.

