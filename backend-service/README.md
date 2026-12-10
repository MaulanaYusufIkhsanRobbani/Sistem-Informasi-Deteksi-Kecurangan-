# Suspicious Customer Analysis API

A FastAPI-based backend service for analyzing suspicious customers using BigQuery data from Pegadaian.

## Features

- **Dual Authentication**: JWT tokens and Basic Auth support
- **Customer Analysis**: Comprehensive customer data analysis with advanced filtering and pagination
- **Business Hierarchy Filters**: Cascading filters for region → area → branch → sub_branch → outlet
- **Symptom Analysis**: Dynamic symptom filtering from BigQuery data
- **Client-side Pagination**: Fetch up to 1000 records and paginate in-memory for better UX
- **Analytics Dashboard**: Multiple analytics endpoints for business intelligence
- **BigQuery Integration**: Direct integration with Google BigQuery for large-scale data processing
- **RESTful API**: Well-structured REST API with comprehensive documentation
- **CORS Support**: Cross-Origin Resource Sharing enabled for frontend integration

## Backend Architecture Diagrams

### 🏗️ FastAPI Backend Architecture
```mermaid
graph TB
    subgraph "FastAPI Application"
        A[FastAPI Server]
        B[JWT Authentication]
        C[BigQuery Service]
        D[Pydantic Models]
        E[CORS Middleware]
    end

    subgraph "Data Layer"
        F[BigQuery Client]
        G[Data Processing]
        H[Query Builder]
        I[Result Formatter]
    end

    subgraph "Security"
        J[JWT Token Validation]
        K[Basic Auth Handler]
        L[Password Hashing]
    end

    subgraph "External Services"
        M[Google BigQuery]
        N[Google Cloud Run]
        O[Artifact Registry]
    end

    A --> B
    A --> C
    A --> D
    A --> E
    C --> F
    F --> G
    F --> H
    G --> I
    B --> J
    B --> K
    K --> L
    F --> M
    A --> N
    N --> O

    style A fill:#e1f5fe
    style F fill:#f3e5f5
    style M fill:#fff3e0
```

### 🔄 API Request Processing Flow
```mermaid
sequenceDiagram
    participant C as Client
    participant F as FastAPI
    participant J as JWT Auth
    participant B as BigQuery
    participant P as Pydantic

    C->>F: HTTP Request with JWT
    F->>J: Validate JWT Token
    J-->>F: Token Valid
    F->>P: Validate Request Data
    P-->>F: Data Valid
    F->>B: Execute BigQuery Query
    B-->>F: Raw Data Results
    F->>P: Format Response
    P-->>F: Structured JSON
    F-->>C: HTTP Response
```

### 📊 Backend Data Processing Pipeline
```mermaid
graph TD
    A[API Request] --> B{Validate JWT}
    B -->|Invalid| C[Return 401]
    B -->|Valid| D[Parse Query Params]
    D --> E[Build BigQuery SQL]
    E --> F[Execute Query]
    F --> G{Query Success?}
    G -->|No| H[Handle BigQuery Error]
    G -->|Yes| I[Process DataFrame]
    I --> J[Convert to JSON]
    J --> K[Apply Pydantic Models]
    K --> L[Return Response]

    H --> M{Error Type}
    M -->|Timeout| N[Return 504]
    M -->|Permission| O[Return 403]
    M -->|Other| P[Return 500]

    style F fill:#e8f5e8
    style I fill:#fff3e0
    style L fill:#c8e6c9
    style C fill:#ffebee
    style N fill:#ffebee
    style O fill:#ffebee
    style P fill:#ffebee
```

### 🔐 Backend Authentication Flow
```mermaid
stateDiagram-v2
    [*] --> NoAuth
    NoAuth --> LoginRequest: POST /auth/login
    LoginRequest --> BasicAuthCheck: Validate Basic Auth
    BasicAuthCheck --> InvalidCreds: Invalid credentials
    BasicAuthCheck --> ValidCreds: Valid credentials
    ValidCreds --> GenerateJWT: Create JWT token
    GenerateJWT --> ReturnToken: Return JWT + user info
    ReturnToken --> Authenticated: User authenticated
    Authenticated --> APIRequest: Make API call with JWT
    APIRequest --> JWTValidation: Validate JWT token
    JWTValidation --> TokenValid: Token valid
    TokenValid --> ProcessRequest: Process API request
    JWTValidation --> TokenExpired: Token expired
    TokenExpired --> Return401: Return 401 Unauthorized
    InvalidCreds --> Return401

    note right of BasicAuthCheck
        Check username/password
        against database
    end note

    note right of GenerateJWT
        Create JWT with 30min expiry
        Include user info in payload
    end note
```

### 🏢 Business Data Query Flow
```mermaid
graph TD
    A[Business Filters Request] --> B[Parse Request]
    B --> C[Build Hierarchy Query]
    C --> D[Execute BigQuery]
    D --> E[Get Raw Results]
    E --> F[Extract Distinct Values]
    F --> G[Build Hierarchy Structure]
    G --> H[Format JSON Response]
    H --> I[Return Business Data]

    J[Customer List Request] --> K[Parse Filters]
    K --> L[Build Customer Query]
    L --> M[Apply Business Filters]
    M --> N[Execute Query]
    N --> O[Process Results]
    O --> P[Return Paginated Data]

    style D fill:#e8f5e8
    style N fill:#e8f5e8
    style I fill:#c8e6c9
    style P fill:#c8e6c9
```

### 📈 Analytics Query Flow
```mermaid
graph TD
    A[Analytics Request] --> B{Request Type}
    B -->|Statistics| C[Build Stats Query]
    B -->|Distribution| D[Build Distribution Query]
    B -->|Geographic| E[Build Geographic Query]
    B -->|Trend| F[Build Trend Query]
    B -->|Risk| G[Build Risk Query]

    C --> H[Execute Query]
    D --> H
    E --> H
    F --> H
    G --> H

    H --> I[Process Results]
    I --> J[Format Analytics Data]
    J --> K[Return Analytics Response]

    style H fill:#e8f5e8
    style K fill:#c8e6c9
```

### 🚀 Backend Deployment Flow
```mermaid
graph TD
    A[Code Changes] --> B[Git Push to Backend Repo]
    B --> C[Cloud Build Triggered]
    C --> D[Build Docker Image]
    D --> E[Push to Artifact Registry]
    E --> F[Deploy to Cloud Run]
    F --> G[Backend Service Updated]
    G --> H[Health Check /health]
    H --> I{Status}
    I -->|PASS| J[Update Frontend Config]
    I -->|FAIL| K[Check Logs & Rollback]

    style J fill:#c8e6c9
    style K fill:#ffebee
```

## Tech Stack

- **FastAPI**: Modern, fast web framework for building APIs
- **Google BigQuery**: Data warehouse for analytics
- **JWT Authentication**: Secure token-based authentication
- **Pydantic**: Data validation and serialization
- **Pandas**: Data manipulation and analysis
- **Docker**: Containerization for easy deployment

## Quick Start

### Prerequisites

- Python 3.8+
- Google Cloud Platform account with BigQuery access
- Service account key for BigQuery authentication

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd backend
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp ENV .env
# Edit .env with your configuration
```

5. Place your BigQuery service account key:
```bash
# Place your service account JSON file in app/cred/
cp your-service-account-key.json app/cred/bq_dev.json
```

6. Run the application:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Docker Deployment

```bash
# Build the Docker image
docker build -t suspicious-customer-api .

# Run the container
docker run -p 8000:8000 suspicious-customer-api
```

## API Documentation

### Authentication

#### Login
```http
POST /api/customers/auth/login
Content-Type: application/json

{
  "username": "data-user",
  "password": "1234567891"
}
```

**Response:**
```json
{
  "success": true,
  "user": {
    "id": "1",
    "username": "data-user",
    "email": "data-user@pegadaian.co.id",
    "name": "Data User"
  },
  "token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer"
}
```

#### Get Current User
```http
GET /api/customers/auth/me
Authorization: Bearer <token>
```

### Customer Management

#### Get Customers List
```http
GET /api/customers/
```

**Query Parameters:**
- `page` (int): Page number (default: 1)
- `page_size` (int): Items per page (default: 20, max: 1000 for client-side pagination)
- `search_term` (str): Search by CIF, contract, or branch
- `region` (str): Filter by region
- `area` (str): Filter by area
- `branch` (str): Filter by branch name
- `sub_branch` (str): Filter by sub branch name
- `outlet` (str): Filter by outlet code
- `branch_code` (str): Filter by branch code
- `symptom` (str): Filter by symptom type
- `start_date` (datetime): Start date filter
- `end_date` (datetime): End date filter

**Response:**
```json
{
  "success": true,
  "data": [
    {
      "cif": "6007158973",
      "symptom": "HIGH_RISK_TRANSACTION",
      "branch_nm": "Jakarta Pusat",
      "area_nm": "Jakarta",
      "region_nm": "DKI Jakarta",
      "violation_value": 15000000,
      "waktu_terdetect": "2024-01-15T10:30:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total_count": 150,
    "total_pages": 8
  }
}
```

#### Get Customer Detail
```http
GET /api/customers/{cif}
```

**Response:**
```json
{
  "success": true,
  "customer": {
    "cif": "6007158973",
    "symptom": "HIGH_RISK_TRANSACTION",
    "branch_nm": "Jakarta Pusat",
    "area_nm": "Jakarta",
    "region_nm": "DKI Jakarta",
    "violation_value": 15000000,
    "waktu_terdetect": "2024-01-15T10:30:00Z",
    "create_date": "2024-01-15T08:00:00Z"
  },
  "evidence": {
    "credit_transactions": 5,
    "te_transactions": 3,
    "total_violation_value": 45000000
  }
}
```

#### Get Customer Evidence Graph
```http
GET /api/customers/{cif}/evidence/graph
```

#### Get Symptom List
```http
GET /api/customers/symptoms
```

**Response:**
```json
{
  "success": true,
  "data": {
    "symptoms": [
      "HIGH_RISK_TRANSACTION",
      "MULTIPLE_BRANCHES",
      "VIOLATION_VALUE_OVER_LIMIT"
    ],
    "count": 3
  }
}
```

#### Get Business Filters
```http
GET /api/customers/business-filters
```

**Response:**
```json
{
  "success": true,
  "data": {
    "regions": ["KANWIL SURABAYA", "KANWIL JAKARTA"],
    "areas": ["AREA MALANG", "AREA SURABAYA"],
    "branches": ["CP SINGOSARI", "CP MALANG"],
    "sub_branches": ["UPC LAWANG", "UPC SINGOSARI"],
    "outlets": ["001", "002"],
    "hierarchy": [
      {
        "region": "KANWIL SURABAYA",
        "area": "AREA MALANG",
        "branch": "CP SINGOSARI",
        "sub_branch": "UPC LAWANG",
        "outlet": "001"
      }
    ],
    "total_records": 1
  }
}
```

#### Get Evidence Graph Response
```json
{
  "nodes": [
    {
      "id": "customer_6007158973",
      "label": "Customer 6007158973",
      "type": "customer",
      "properties": {
        "cif": "6007158973",
        "symptom": "HIGH_RISK_TRANSACTION",
        "violation_value": 15000000
      }
    }
  ],
  "links": [],
  "metadata": {
    "customer_cif": "6007158973",
    "total_nodes": 1,
    "total_links": 0,
    "credit_transactions": 0,
    "te_transactions": 0
  }
}
```

### Analytics

#### Statistics Overview
```http
GET /api/customers/statistics/overview
```

**Query Parameters:**
- `start_date` (datetime): Start date for statistics
- `end_date` (datetime): End date for statistics

**Response:**
```json
{
  "success": true,
  "statistics": {
    "total_customers": 1250,
    "total_violations": 340,
    "total_violation_value": 2500000000,
    "period": {
      "start": "2024-01-01",
      "end": "2024-01-31"
    }
  }
}
```

#### Distinct Counts
```http
GET /api/customers/analytics/distinct-counts
```

**Response:**
```json
{
  "success": true,
  "counts": {
    "regions": 12,
    "areas": 45,
    "branches": 234,
    "symptoms": 8
  }
}
```

#### Symptom Distribution
```http
GET /api/customers/analytics/symptom-distribution
```

**Query Parameters:**
- `start_date` (datetime): Start date filter
- `end_date` (datetime): End date filter

**Response:**
```json
{
  "success": true,
  "distribution": [
    {
      "symptom": "HIGH_RISK_TRANSACTION",
      "count": 45,
      "percentage": 13.2
    },
    {
      "symptom": "MULTIPLE_BRANCHES",
      "count": 38,
      "percentage": 11.2
    }
  ]
}
```

#### Geographic Analysis
```http
GET /api/customers/analytics/geographic-analysis
```

**Query Parameters:**
- `start_date` (datetime): Start date filter
- `end_date` (datetime): End date filter
- `kanwil` (str): Regional office filter
- `area` (str): Area filter
- `outlet` (str): Outlet filter

**Response:**
```json
{
  "success": true,
  "geographic_data": [
    {
      "region": "DKI Jakarta",
      "area": "Jakarta Pusat",
      "branch_count": 15,
      "customer_count": 89,
      "total_violation_value": 450000000
    }
  ]
}
```

#### Trend Analysis
```http
GET /api/customers/analytics/trend-analysis
```

**Query Parameters:**
- `start_date` (datetime): Start date filter
- `end_date` (datetime): End date filter
- `group_by` (str): Group by 'day', 'week', or 'month' (default: 'day')

**Response:**
```json
{
  "success": true,
  "trends": [
    {
      "period": "2024-01-15",
      "customer_count": 12,
      "violation_value": 85000000
    }
  ]
}
```

#### Risk Assessment
```http
GET /api/customers/analytics/risk-assessment
```

**Query Parameters:**
- `start_date` (datetime): Start date filter
- `end_date` (datetime): End date filter

**Response:**
```json
{
  "success": true,
  "risk_levels": {
    "high": 25,
    "medium": 45,
    "low": 120
  },
  "recommendations": [
    "Increase monitoring for customers with HIGH_RISK_TRANSACTION",
    "Review transactions in Jakarta area branches"
  ]
}
```

## Authentication

This API uses a **secure two-phase authentication flow**:

### Phase 1: Login (Basic Auth Required)
Login endpoint requires **Basic Authentication** to obtain JWT token.

```bash
# Login with Basic Auth to get JWT token
curl -X POST "http://localhost:8001/api/customers/auth/login" \
  -u "data-user:1234567891" \
  -H "Content-Type: application/json" \
  -d '{"username": "data-user", "password": "1234567891"}'

# Response includes JWT token for subsequent API calls
```

### Phase 2: API Access (JWT Token Required)
All other endpoints require **JWT Bearer token**.

```bash
# Use JWT token for API calls
curl -X GET "http://localhost:8001/api/customers/statistics/overview" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

### Authentication Methods

| Endpoint | Authentication Required | Purpose |
|----------|------------------------|---------|
| `POST /api/customers/auth/login` | Basic Auth | Get JWT token |
| All other endpoints | JWT Bearer Token | API access |

### Complete Flow Example

```bash
# 1. Login with Basic Auth
LOGIN_RESPONSE=$(curl -s -X POST "http://localhost:8001/api/customers/auth/login" \
  -u "data-user:1234567891" \
  -H "Content-Type: application/json" \
  -d '{"username": "data-user", "password": "1234567891"}')

# 2. Extract JWT token
TOKEN=$(echo "$LOGIN_RESPONSE" | jq -r '.token')

# 3. Use JWT for all API calls
curl -X GET "http://localhost:8001/api/customers/statistics/overview" \
  -H "Authorization: Bearer $TOKEN"

curl -X GET "http://localhost:8001/api/customers/" \
  -H "Authorization: Bearer $TOKEN"
```

### Security Features

- **Login Security**: Basic Auth required even for login endpoint
- **Token Expiration**: JWT tokens expire after 30 minutes
- **Password Hashing**: Bcrypt password hashing
- **HTTPS Required**: Always use HTTPS in production

### Error Handling

- **401 Unauthorized**: Invalid credentials or missing authentication
- **403 Forbidden**: Valid credentials but insufficient permissions
- **Token Expired**: JWT tokens require renewal after 30 minutes

## Configuration

### Environment Variables

Create a `.env` file in the backend root directory:

```env
# Application Settings
APP_NAME=Suspicious Customer Analysis API
VERSION=1.0.0
DEBUG=true
HOST=0.0.0.0
PORT=8000

# JWT Settings
JWT_SECRET_KEY=your-super-secret-jwt-key-change-in-production

# BigQuery Settings
GCP_PROJECT_ID=your-gcp-project-id
BIGQUERY_DATASET=your-dataset-name
BIGQUERY_USER_TABLE=your-gcp-project-id.your-dataset-name.user_mngt
```

`BIGQUERY_USER_TABLE` must be a fully qualified `project.dataset.table` ID.
The table must contain `nik`, `nama`, `role_code`, `description`, and
`unit_kerja` columns. User-management create, update, and delete operations use
BigQuery DML; they require a billing-enabled BigQuery project and are not
available in BigQuery Sandbox.

### BigQuery Setup

1. Create a Google Cloud Project
2. Enable BigQuery API
3. Create a service account with BigQuery access
4. Download the service account key JSON file
5. Place it in `app/cred/bq_dev.json`

## Development

### Running Tests

```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_customers.py
```

### Code Quality

```bash
# Format code
black app/

# Check linting
flake8 app/

# Type checking
mypy app/

# Run all quality checks
pre-commit run --all-files
```

### Local Development

```bash
# Run with auto-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Run with specific environment
DEBUG=true uvicorn app.main:app --reload

# Check API documentation
# Visit http://localhost:8001/docs for Swagger UI
# Visit http://localhost:8001/redoc for ReDoc
```


## Deployment

### Google Cloud Run

1. Build and push Docker image to Google Container Registry
2. Deploy to Cloud Run with the following command:

```bash
# Build the Docker image
docker build -t asia-southeast2-docker.pkg.dev/pgd-dev-data-analytics/new-fds/be-new-fds .

# Deploy to Cloud Run
gcloud run deploy be-new-fds \
  --image asia-southeast2-docker.pkg.dev/pgd-dev-data-analytics/new-fds/be-new-fds \
  --platform managed \
  --region asia-southeast2 \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 1 \
  --port 8000 \
  --set-env-vars "GOOGLE_CLOUD_PROJECT=pgd-dev-data-analytics"
```

**Current Backend Service Details:**
- **Service Name**: `be-new-fds`
- **URL**: `https://be-new-fds-7yfhrbby3q-et.a.run.app`
- **Region**: `asia-southeast2`
- **Memory**: `2Gi`
- **CPU**: `1`
- **Port**: `8000`

### Environment Variables for Production

```env
APP_NAME=Suspicious Customer Analysis API
VERSION=1.0.0
DEBUG=false
HOST=0.0.0.0
PORT=8080

JWT_SECRET_KEY=your-production-jwt-secret-key

GOOGLE_CLOUD_PROJECT=your-production-project
BIGQUERY_DATASET=your-production-dataset
```

## Security

- JWT tokens expire after 30 minutes
- Passwords are hashed using bcrypt
- CORS is configured for frontend domain only in production
- Input validation using Pydantic models
- SQL injection prevention through parameterized queries

## Monitoring

The API includes built-in logging and health check endpoints:

- **Health Check**: `GET /health`
- **Root**: `GET /`

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass
6. Submit a pull request

## 📊 Backend Diagrams Summary

| Diagram | Purpose | Key Components |
|---------|---------|----------------|
| 🏗️ **FastAPI Backend Architecture** | System overview | FastAPI, BigQuery, JWT, Pydantic, CORS |
| 🔄 **API Request Processing Flow** | Request processing | Client → JWT Auth → BigQuery → Pydantic → Response |
| 📊 **Backend Data Processing Pipeline** | Data pipeline | Query → Process → Format → Return |
| 🔐 **Backend Authentication Flow** | Security process | Basic Auth → JWT → API Access |
| 🏢 **Business Data Query Flow** | Filter queries | Hierarchy building → Customer filtering |
| 📈 **Analytics Query Flow** | Analytics pipeline | Multiple query types → Formatted results |
| 🚀 **Backend Deployment Flow** | CI/CD pipeline | Code → Build → Deploy → Health Check |

### 🎨 Backend Diagram Features Used:

- **Sequence Diagrams**: For API request flows and authentication processes
- **Flowcharts**: For data processing pipelines and deployment workflows
- **State Diagrams**: For authentication states and security flows
- **Graph Diagrams**: For system architecture and component relationships
- **Custom Styling**: Color coding for different system layers (FastAPI=#e1f5fe, Data=#f3e5f5, External=#fff3e0)

## License

This project is proprietary software owned by Pegadaian.
