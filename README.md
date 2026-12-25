#  Supply Chain Analytics & Machine Learning Platform

**An end-to-end Data Engineering and Machine Learning project for supply chain analytics, operational performance monitoring, and predictive modeling.**

This project combines data ingestion, transformation, analytical modeling, cloud data warehousing, and machine learning to turn raw supply chain data into actionable insights.

It demonstrates the integration of modern data engineering practices with predictive analytics, from raw datasets to structured business metrics and trained ML models.

---

##  Table of Contents

* [Overview](#-overview)
* [Key Features](#-key-features)
* [Architecture](#-architecture)
* [Technology Stack](#-technology-stack)
* [Data Engineering Pipeline](#-data-engineering-pipeline)
* [Analytics and KPIs](#-analytics-and-kpis)
* [Machine Learning](#-machine-learning)
* [Data Warehouse and Data Modeling](#-data-warehouse-and-data-modeling)
* [Project Structure](#-project-structure)
* [Getting Started](#-getting-started)
* [Results](#-results)
* [Future Improvements](#-future-improvements)
* [Author](#-author)

---

##  Overview

Supply chain operations generate large volumes of data related to orders, products, customers, shipping, deliveries, and customer interactions. Transforming this data into reliable analytical information is essential for understanding operational performance and anticipating potential disruptions.

This project implements a data platform designed to:

* Ingest and prepare supply chain datasets.
* Clean, transform, and validate operational data.
* Build analytical data models using dbt.
* Store structured data in Google BigQuery.
* Calculate business and logistics performance indicators.
* Apply machine learning to predictive supply chain problems.
* Expose analytical capabilities through an API and web interface.

The project covers multiple stages of the data lifecycle, combining **ETL/ELT, cloud data warehousing, dimensional modeling, business intelligence, and machine learning**.

##  Key Features

### Data Engineering

* Data ingestion and preprocessing with Python.
* Data cleaning and preparation for analytical workloads.
* Parquet-based intermediate datasets.
* Data loading into Google BigQuery.
* Transformation pipelines and data quality tests with dbt.

### Analytics and Business Intelligence

* Revenue and profit analysis.
* Order and product performance monitoring.
* Shipping and delivery delay analysis.
* Geographic and monthly performance analysis.
* Customer behavior and web activity analysis.

### Machine Learning

* Predictive modeling for delivery delays.
* Demand forecasting experiments.
* Model persistence for reuse.
* Prediction outputs designed to support operational analysis.

### Application Integration

* FastAPI backend for exposing data and predictive capabilities.
* Next.js and React frontend for interacting with the platform.
* Docker and Docker Compose for containerized deployment.

---

##  Architecture

The platform follows a layered data architecture that separates ingestion, transformation, analytical storage, predictive modeling, and application delivery.

```mermaid
flowchart TD
    A["Raw Supply Chain Data"] --> B["Python Data Ingestion"]
    B --> C["Cleaning and Validation"]
    C --> D["Parquet Datasets"]
    D --> E["Google BigQuery"]
    E --> F["dbt Transformations"]
    F --> G["Analytical Data Marts"]
    G --> H["Business KPIs and Analytics"]
    G --> I["Machine Learning Models"]
    I --> J["Predictions and Forecasts"]
    H --> K["FastAPI Backend"]
    J --> K
    K --> L["Next.js / React Frontend"]
```

### Pipeline Overview

1. **Ingestion:** Collect raw operational and web analytics data.
2. **Preparation:** Clean and standardize datasets using Python.
3. **Storage:** Persist prepared datasets in Parquet format and load data into BigQuery.
4. **Transformation:** Apply analytical transformations and dimensional modeling with dbt.
5. **Analytics:** Generate metrics and aggregated datasets for business analysis.
6. **Machine Learning:** Train predictive models and save trained artifacts.
7. **Application:** Make analytical results and model capabilities accessible through the application layer.

---

##  Technology Stack

| Category             | Technologies                  |
| -------------------- | ----------------------------- |
| Programming          | Python, SQL                   |
| Data Processing      | Pandas, NumPy, Parquet        |
| Cloud Data Warehouse | Google BigQuery               |
| Data Transformation  | dbt                           |
| Machine Learning     | Scikit-learn, XGBoost         |
| API                  | FastAPI                       |
| Frontend             | Next.js, React, TypeScript    |
| Containerization     | Docker, Docker Compose        |
| Development          | Jupyter Notebook, Git, GitHub |

*The table summarizes the project's technology stack; individual dependencies and versions should be checked against the repository configuration.*

---

##  Data Engineering Pipeline

### 1. Data Ingestion

The pipeline works with supply chain data covering areas such as:

* Orders and sales.
* Products and customers.
* Regional information.
* Shipping and delivery operations.
* Tokenized web analytics events.

These datasets provide the foundation for operational reporting and predictive analysis.

### 2. Data Cleaning and Preparation

Python preprocessing handles the preparation of source data for downstream analytical workloads.

Typical objectives include:

* Standardizing data types and column formats.
* Handling missing and inconsistent values.
* Preparing structured datasets for storage.
* Producing reusable analytical inputs in Parquet format.

### 3. Cloud Data Warehouse

Google BigQuery serves as the analytical storage layer, supporting SQL-based transformations and aggregations over structured datasets.

The warehouse separates prepared source data from downstream analytical models, making the data easier to query and reuse.

### 4. Data Transformation with dbt

dbt organizes SQL transformations into maintainable models and provides automated data quality checks.

The project includes a dimensional modeling layer with models such as:

* `fact_sales`
* `dim_product`
* `dim_customer`
* `dim_region`
* `dim_date`
* `dim_shipping`

This structure supports consistent analytical queries and reporting across different business dimensions.

---

##  Analytics and KPIs

The analytical layer supports several categories of business metrics.

| Category      | Example metrics                              |
| ------------- | -------------------------------------------- |
| Sales         | Revenue, profit, order volume                |
| Products      | Items sold, product performance              |
| Logistics     | Shipping duration, delivery delay rate       |
| Geography     | Regional revenue and operational performance |
| Time          | Monthly trends and performance evolution     |
| Web Analytics | Visits, page views, add-to-cart activity     |

These indicators help investigate operational trends, identify delivery issues, compare product performance, and understand customer interactions.

---

##  Machine Learning

The platform includes predictive modeling experiments focused on supply chain operations.

### Delivery Delay Prediction

A machine learning model is used to estimate delivery delay risk from relevant supply chain features.

Potential applications include:

* Identifying shipments with elevated delay risk.
* Supporting proactive logistics monitoring.
* Investigating factors associated with late deliveries.
* Prioritizing operational follow-up.

The repository includes the trained artifact:

`delivery_delay_model.joblib`

### Demand Forecasting

Demand forecasting models explore the prediction of future demand from historical supply chain data.

Forecasting can support:

* Inventory planning.
* Demand trend analysis.
* Stock availability planning.
* Operational decision support.

The repository includes the trained artifact:

`demand_forecasting_model.joblib`

### Model Evaluation

Model evaluation should be based on the corresponding experiment, target variable, data split, and evaluation metrics documented in the source notebooks or training code.

The project keeps trained models as reusable artifacts, allowing inference workflows to load saved models rather than retraining them for every prediction.

---

##  Data Warehouse and Data Modeling

The analytical warehouse uses a dimensional modeling approach to organize business data.

### Fact Table

**`fact_sales`**

Stores measurable sales-related events and supports aggregations across product, customer, geography, date, and shipping dimensions.

### Dimension Tables

| Dimension      | Purpose                                   |
| -------------- | ----------------------------------------- |
| `dim_product`  | Analyze performance by product            |
| `dim_customer` | Analyze customer-related metrics          |
| `dim_region`   | Compare geographic performance            |
| `dim_date`     | Enable time-based analysis                |
| `dim_shipping` | Analyze shipping and delivery performance |

This design improves query organization and makes business metrics easier to calculate consistently.

### Data Quality

dbt tests are used to validate analytical models and their underlying data assumptions. The transformation layer is structured around reusable models and explicit data quality checks.

---

##  Project Structure

The following is a conceptual overview of the main project components. Refer to the actual repository for the precise directory and filename structure.

```text
supply_chain/
├── data/
│   └── cleaned/
│       ├── orders_clean.parquet
│       └── logs_clean.parquet
├── models/
│   ├── delivery_delay_model.joblib
│   └── demand_forecasting_model.joblib
├── dbt/
│   └── models/
│       ├── fact_sales.sql
│       ├── dim_product.sql
│       ├── dim_customer.sql
│       ├── dim_region.sql
│       ├── dim_date.sql
│       └── dim_shipping.sql
├── backend/
│   └── FastAPI services
├── frontend/
│   └── Next.js application
├── notebooks/
│   └── Data exploration and ML experiments
├── Dockerfile
├── docker-compose.yml
└── README.md
```

*Directory names above illustrate the project's logical components and may need adjustment to match the current repository.*

---

##  Getting Started

### Prerequisites

Install the tools required by the components you intend to run:

* Git
* Python
* Node.js and npm, for the frontend
* Docker and Docker Compose, if using containerized services
* A Google Cloud project with BigQuery access, if running the cloud warehouse pipeline

### 1. Clone the Repository

```bash
git clone https://github.com/Meriamsikini/supply_chain.git
cd supply_chain
```

### 2. Set Up Python

Create and activate a virtual environment:

```bash
python -m venv .venv
```

On Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

Install dependencies using the dependency file available in the repository:

```bash
pip install -r requirements.txt
```

If the repository contains separate dependency files for its backend, notebooks, or other components, install the relevant dependencies from those files instead.

### 3. Configure Google Cloud

If the pipeline uses BigQuery, configure the appropriate Google Cloud project and authentication.

For local development, Application Default Credentials can be configured with:

```bash
gcloud auth application-default login
```

Set the project ID and other required configuration values according to the project's actual configuration files.

**Security:** Never commit service-account keys, access tokens, passwords, or populated `.env` files to GitHub.

### 4. Run the Project

Consult the repository's scripts and configuration files to identify the correct commands for:

* Running data preprocessing.
* Executing dbt transformations.
* Training or loading machine learning models.
* Starting the FastAPI backend.
* Starting the Next.js frontend.
* Launching Docker Compose services.

The exact commands depend on the entry points and scripts provided by the repository.

---

##  Results

The project demonstrates an end-to-end workflow connecting data preparation, cloud warehousing, analytical modeling, and predictive machine learning.

Key engineering outcomes include:

* A structured data pipeline for supply chain datasets.
* A BigQuery analytical warehouse with dbt transformations.
* A dimensional model for sales and logistics analytics.
* Reusable machine learning artifacts for predictive workflows.
* An application architecture connecting APIs and a web interface.

For reproducibility, quantitative model performance, dataset sizes, and pipeline execution times should be reported alongside the corresponding experiment or benchmark.


---

##  Author

**Meriam sikini**


---

## 📄 License

Refer to the repository's license file for the applicable usage and distribution terms.
