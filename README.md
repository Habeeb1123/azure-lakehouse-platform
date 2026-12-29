# Olist Azure Lakehouse Platform

An end-to-end data engineering and analytics project built using the Brazilian Olist e-commerce dataset. The platform implements a Bronze–Silver–Gold lakehouse architecture, integrates Azure Data Lake Storage Gen2, applies analytical modelling with dbt and DuckDB, and provides an interactive Streamlit dashboard.

## 1. Project Overview

The objective of this project is to transform raw e-commerce data into structured, quality-checked analytical datasets and make the results accessible through an interactive business intelligence dashboard.

The platform includes:

- Bronze, Silver and Gold data layers.
- Python-based data ingestion and transformation.
- Azure Data Lake Storage Gen2 integration.
- Azure Data Factory Bronze-layer file validation.
- Azure infrastructure deployment using Bicep.
- Gold-layer analytical modelling.
- dbt models and data quality tests.
- DuckDB analytical database.
- Interactive Streamlit dashboard.
- Automated Python and dbt testing.
- GitHub Actions continuous integration.

## 2. System Architecture

![Olist Azure Lakehouse Architecture](docs/architecture.png)

The platform follows the Medallion Architecture.

```mermaid
flowchart TD
    A[Olist Source CSV Data] --> B[Python Ingestion]
    B --> C[Bronze Layer]
    C --> D[Silver Transformation]
    D --> E[Gold Analytical Modelling]
    E --> F[Gold Data Quality Checks]
    F --> G[Azure Data Lake Storage Gen2]

    G --> H[DuckDB and dbt Analytics]
    H --> I[Analytical Data Marts]
    I --> J[Streamlit Dashboard]

    G --> K[Azure Data Factory]
    K --> L[Bronze File Validation]

    M[Azure Bicep] --> N[Azure Infrastructure]
    N --> G

    O[GitHub Actions] --> P[Automated CI Testing]
```

### Bronze Layer

The Bronze layer ingests the original Olist datasets and converts CSV files into Parquet format.

It contains nine source datasets:

- Customers
- Geolocation
- Orders
- Order items
- Order payments
- Order reviews
- Products
- Sellers
- Product category translation

An ingestion manifest records information about the ingestion process.

### Silver Layer

The Silver layer cleans and transforms the Bronze datasets.

Key activities include:

- Reading Bronze Parquet datasets.
- Cleaning and standardising data.
- Removing duplicate geolocation records.
- Preparing structured datasets for analytical modelling.
- Generating a transformation manifest.

The geolocation dataset was reduced from 1,000,163 records to 738,332 records after deduplication.

### Gold Layer

The Gold layer provides analytical fact and dimension tables.

| Dataset | Rows |
|---|---:|
| fact_orders | 99,441 |
| fact_order_items | 112,650 |
| dim_customers | 99,441 |
| dim_products | 32,951 |
| dim_sellers | 3,095 |
| dim_date | 774 |

The Gold layer also includes a data quality report and processing manifest.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data ingestion and transformation |
| Pandas | Data processing |
| PyArrow | Parquet file handling |
| DuckDB | Analytical database |
| dbt | Analytical modelling and data testing |
| Streamlit | Interactive analytics dashboard |
| Plotly | Interactive visualisations |
| Azure Data Lake Storage Gen2 | Cloud data storage |
| Azure Data Factory | Bronze file validation |
| Azure Bicep | Infrastructure as Code |
| Azure CLI | Azure resource management |
| Pytest | Python automated testing |
| Git and GitHub | Version control |
| GitHub Actions | Continuous integration |

## 4. Analytical Dashboard

The project includes an interactive Streamlit dashboard providing business insights from the Olist dataset.

The dashboard contains seven main sections:

1. **Executive Overview** – key business performance indicators.
2. **Sales Analytics** – revenue trends, order volumes and monthly performance.
3. **Product Category Analytics** – category revenue and product performance.
4. **Seller Performance Analytics** – seller revenue and performance comparisons.
5. **Customer Analytics** – customer distribution, repeat purchases and review performance.
6. **Delivery Performance** – delivery times and on-time delivery metrics.
7. **Data Export** – downloadable analytical datasets.

The dashboard supports date-range filtering and data exports.

### Verified Dashboard Results

For the full reporting period, 4 September 2016 to 17 October 2018:

| Metric | Result |
|---|---:|
| Total Revenue | R$15,843,553.24 |
| Total Orders | 99,441 |
| Unique Customers | 96,096 |
| Items Sold | 112,650 |
| Average Order Value | R$159.33 |
| On-Time Delivery | 91.89% |
| Average Delivery Time | 12.56 days |
| Repeat Customer Rate | 3.12% |
| Average Review Score | 4.09 / 5 |

These results demonstrate how the processed datasets can be used to examine sales, customer behaviour, product performance and delivery operations.

## 5. Data Quality and Testing

The project implements automated data quality validation across the analytical datasets.

Quality checks cover:

- Duplicate primary keys.
- Null values in mandatory fields.
- Broken foreign key relationships.
- Incorrect order-item line totals.
- General validation of Gold analytical datasets.

The Python quality-check implementation is located at:

`src/quality/gold_quality_checks.py`

The corresponding tests are located in:

`tests/test_gold_quality_checks.py`

### Final Automated Test Results

| Test Suite | Result |
|---|---:|
| Python automated tests | 24 passed |
| dbt data tests | 38 passed |
| **Total** | **62 passed** |

The latest local validation completed successfully with no failed Python or dbt tests.

## 6. Pipeline Orchestration

The Python orchestration script coordinates the complete data processing workflow.

File:

`src/run_pipeline.py`

Execution stages:

1. Bronze ingestion.
2. Silver transformation.
3. Gold analytical modelling.
4. Data quality validation.
5. Upload to Azure Data Lake Storage Gen2.

Run the pipeline from the project root:

```cmd
python src\run_pipeline.py --storage-account stolistgyugu6xvyllq4
```

The script coordinates the processing stages and uploads the resulting datasets to Azure.

## 7. Azure Data Lake Storage Gen2

The project uses Azure Data Lake Storage Gen2 for cloud data storage.

| Setting | Value |
|---|---|
| Resource Group | rg-olist-lakehouse-dev |
| Region | francecentral |
| Storage Account | stolistgyugu6xvyllq4 |
| Data Factory | adfolistgyugu6xvyllq4 |
| Containers | bronze, silver, gold |

The storage containers are organised by data layer:

```text
bronze/
    olist/

silver/
    olist/

gold/
    olist/
```

The Azure Data Factory managed identity has been assigned the Storage Blob Data Contributor role.

## 8. Azure Data Factory Validation

An Azure Data Factory pipeline named `pl_olist_bronze_validation` validates the required Bronze-layer files.

The pipeline:

1. Retrieves the list of files in the Bronze folder.
2. Checks for the required datasets and ingestion manifest.
3. Evaluates whether the required files are present.
4. Fails with an explicit error if required files are missing.

A successful validation run is recorded in the project evidence.

**Important:** Azure Data Factory currently performs Bronze-layer file validation. The complete Bronze-to-Silver-to-Gold processing workflow is orchestrated by the Python script `src/run_pipeline.py`.

## 9. Infrastructure as Code

Azure infrastructure is defined using Bicep templates in the `infrastructure/` directory.

This approach supports repeatable deployment and reduces the need for manual resource configuration.

The project includes deployment evidence for the Azure infrastructure.

## 10. Repository Structure

```text
azure-lakehouse-platform/
│
├── .github/
│   └── workflows/
│
├── dashboard/
│   └── app.py
│
├── dbt/
│   ├── models/
│   ├── dbt_project.yml
│   └── profiles.yml
│
├── evidence/
│   ├── 01-github/
│   ├── 02-pipeline-execution/
│   ├── 03-testing/
│   ├── 04-azure-storage/
│   ├── 05-data-factory/
│   ├── 06-infrastructure/
│   ├── 07-data-quality/
│   ├── 08-dbt/
│   └── 09-final-validation/
│
├── infrastructure/
│
├── src/
│   ├── quality/
│   ├── ingest_olist.py
│   ├── transform_olist_silver.py
│   ├── build_olist_gold.py
│   ├── upload_to_adls.py
│   └── run_pipeline.py
│
├── tests/
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 11. Environment Setup

### Prerequisites

- Python 3.13
- Git
- Azure CLI
- An Azure subscription with the required permissions

### Clone the Repository

```cmd
git clone https://github.com/Habeeb1123/azure-lakehouse-platform.git
cd azure-lakehouse-platform
```

### Create a Virtual Environment

```cmd
python -m venv .venv
call .venv\Scripts\activate.bat
```

### Install Dependencies

```cmd
python -m pip install -r requirements.txt
```

### Azure Authentication

```cmd
az login
az account show
```

Ensure the authenticated account has the necessary permissions to access the Azure resources.

## 12. Running the Dashboard

From the project root, activate the virtual environment and run:

```cmd
python -m streamlit run dashboard\app.py
```

Open the local Streamlit address displayed in the terminal, normally:

`http://localhost:8501`

## 13. Running Tests

### Python Tests

```cmd
python -m pytest
```

### dbt Tests

```cmd
dbt test --project-dir dbt --profiles-dir dbt
```

The project also uses GitHub Actions to run automated validation when changes are pushed to the main branch.

## 14. Verified Project Evidence

The `evidence/` directory contains records of project execution and validation.

| Evidence Folder | Contents |
|---|---|
| 01-github | GitHub commit evidence |
| 02-pipeline-execution | Bronze and Silver manifests and pipeline execution |
| 03-testing | Python test results |
| 04-azure-storage | Azure storage configuration |
| 05-data-factory | ADF pipeline definition and successful run |
| 06-infrastructure | Infrastructure files and deployment evidence |
| 07-data-quality | Gold quality report and manifest |
| 08-dbt | dbt execution and test evidence |
| 09-final-validation | Final Python and dbt test results |

## 15. Project Objective and Outcome

This project demonstrates the implementation of a cloud-based lakehouse platform that transforms raw e-commerce data into structured analytical datasets.

It brings together data ingestion, transformation, dimensional modelling, data quality validation, Azure cloud storage, infrastructure deployment, automated testing and interactive business intelligence.

The final dashboard provides a practical way to explore business performance and extract analytical insights from the processed Olist dataset.