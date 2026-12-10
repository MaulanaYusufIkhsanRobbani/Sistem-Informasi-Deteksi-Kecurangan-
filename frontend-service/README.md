# New FDS - Fraud Detection System

A comprehensive fraud detection and suspicious customer analysis system built with FastAPI backend and React frontend.

## Architecture

- **Backend**: FastAPI + BigQuery (Python)
- **Frontend**: React + Material-UI + Recharts
- **Database**: Google BigQuery
- **Deployment**: Google Cloud Run
- **CI/CD**: Google Cloud Build

## Frontend Architecture Diagrams

### 🖥️ Frontend System Architecture (SSO Enhanced)
```mermaid
graph TB
    subgraph "React Application"
        A[App.tsx] --> B[Router]
        B --> C[Dashboard]
        B --> D[Customers]
        B --> E[Analytics]
        B --> F[Login - SSO Auto Redirect]
    end

    subgraph "Authentication & SSO"
        G[SSO Service] --> H[OAuth2 Flow]
        G --> I[Token Exchange]
        G --> J[User Profile Fetch]
        K[Auth Context] --> L[JWT + SSO Data Storage]
        K --> M[SSO Session Management]
        K --> N[Auto Redirect Logic]
    end

    subgraph "UI Components"
        O[Material-UI] --> P[DataGrid]
        O --> Q[Charts]
        O --> R[Form Controls]
        O --> S[SSO User Profile Display]
    end

    subgraph "State Management"
        T[React Query] --> U[API Cache]
        T --> V[Data Fetching]
        K --> W[SSO User State]
    end

    subgraph "External Services"
        X[SSO] --> Y[OAuth2 Provider]
        Z[Backend API] --> AA[JWT Authentication]
        Z --> BB[SSO Data Integration]
    end

    F --> G
    G --> K
    C --> T
    D --> T
    E --> T
    A --> K
    T --> Z
    K --> X

    style A fill:#e1f5fe
    style G fill:#fff3e0
    style K fill:#e8f5e8
    style X fill:#ffebee
    style Z fill:#f3e5f5
```

### 🔐 SSO Authentication Flow
```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant S as SSO Provider
    participant B as Backend

    U->>F: Access Application (/login)
    F->>F: Check Environment Variables
    F->>S: Redirect to SSO Login
    S-->>U: SSO Authentication Page
    U->>S: Enter Credentials
    S-->>F: Authorization Code + State
    F->>S: Exchange Code for Access Token
    S-->>F: Access Token + User Info
    F->>S: GET /oauth/check_token (User Profile)
    S-->>F: Complete User Profile (NIK, Name, Email, etc.)
    F->>B: POST /auth/login (Basic Auth + SSO Data)
    B-->>F: JWT Token + Enhanced User Info
    F->>F: Store JWT + SSO User Data
    F->>F: Set Auth Context
    F->>F: Redirect to Dashboard
    F->>B: GET /customers (with JWT)
    B-->>F: Protected Data with SSO Context

    Note over F,S: OAuth2 Authorization Code Flow
    Note over F,B: SSO Data Integration
```

### 🎯 Business Filter Cascade Logic
```mermaid
stateDiagram-v2
    [*] --> InitialLoad
    InitialLoad --> LoadBusinessFilters: Fetch /business-filters
    LoadBusinessFilters --> PopulateRegionDropdown
    PopulateRegionDropdown --> UserSelectsRegion: User selects region
    UserSelectsRegion --> FilterAreasByRegion: Filter areas array
    FilterAreasByRegion --> UpdateAreaDropdown
    UpdateAreaDropdown --> UserSelectsArea: User selects area
    UserSelectsArea --> FilterBranchesByArea: Filter branches array
    FilterBranchesByArea --> UpdateBranchDropdown
    UpdateBranchDropdown --> UserSelectsBranch: User selects branch
    UserSelectsBranch --> FilterSubBranchesByBranch: Filter sub-branches array
    FilterSubBranchesByBranch --> UpdateSubBranchDropdown
    UpdateSubBranchDropdown --> UserSelectsSubBranch: User selects sub-branch
    UserSelectsSubBranch --> FilterOutletsBySubBranch: Filter outlets array
    FilterOutletsBySubBranch --> UpdateOutletDropdown
    UpdateOutletDropdown --> AllFiltersApplied: All filters selected
    AllFiltersApplied --> ExecuteCustomerQuery: Call /customers API
    ExecuteCustomerQuery --> [*]: Display results

    note right of LoadBusinessFilters
        One-time API call
        Caches hierarchy data
    end note

    note right of FilterAreasByRegion
        Frontend filtering
        No additional API calls
    end note
```

### 📄 Client-Side Pagination Flow
```mermaid
graph TD
    A[User Applies Filters] --> B[API Call to Backend]
    B --> C[Receive up to 1000 records]
    C --> D[Store in React Query Cache]
    D --> E[Slice for Current Page]
    E --> F[Display 15 items per page]
    F --> G[User navigates pages]
    G --> H{Cache Hit?}
    H -->|Yes| I[Slice different portion]
    H -->|No| J[New API call]
    I --> F
    J --> C

    style D fill:#e8f5e8
    style F fill:#fff3e0
```

### 💾 Frontend Caching Strategy
```mermaid
graph TD
    subgraph "React Query Cache"
        A[Business Filters] --> B[Cache for 30 minutes]
        C[Symptom List] --> D[Cache for 30 minutes]
        E[Customer Data] --> F[Cache for 5 minutes]
        G[Statistics] --> H[Cache for 5 minutes]
    end

    subgraph "In-Memory Storage"
        I[Filtered Customer Results] --> J[Up to 1000 records]
        J --> K[Client-side pagination]
        K --> L[15 items per page]
    end

    subgraph "Browser Storage"
        M[JWT Token] --> N[localStorage]
        O[User Preferences] --> P[localStorage]
    end

    style A fill:#e3f2fd
    style I fill:#fff3e0
    style M fill:#f3e5f5
```

### 🚨 Frontend Error Handling
```mermaid
graph TD
    A[API Error Response] --> B{Error Type}
    B -->|401 Unauthorized| C[Clear JWT Token]
    B -->|403 Forbidden| D[Show Permission Error]
    B -->|404 Not Found| E[Show Not Found Error]
    B -->|500 Server Error| F[Show Server Error]
    B -->|Network Error| G[Show Connection Error]

    C --> H[Redirect to Login]
    D --> I[Show Error Message]
    E --> I
    F --> I
    G --> I

    I --> J[Allow Retry]

    style C fill:#ffebee
    style H fill:#ffebee
    style I fill:#ffebee
```

### ⚡ React Component Lifecycle
```mermaid
stateDiagram-v2
    [*] --> ComponentMount
    ComponentMount --> LoadInitialData: Fetch business filters
    LoadInitialData --> RenderLoadingState
    RenderLoadingState --> DataLoaded: Data received
    DataLoaded --> RenderComponent
    RenderComponent --> UserInteraction: User applies filters
    UserInteraction --> UpdateState: Update component state
    UpdateState --> TriggerAPI: Call API with filters
    TriggerAPI --> ShowLoading: Show loading indicator
    ShowLoading --> ReceiveData: API response received
    ReceiveData --> UpdateCache: Update React Query cache
    UpdateCache --> ReRender: Re-render component
    ReRender --> [*]

    note right of LoadInitialData
        Loads business hierarchy
        and symptom options
    end note

    note right of TriggerAPI
        Debounced API calls
        to prevent spam requests
    end note
```

### 🧩 Frontend Component Architecture (SSO Enhanced)
```mermaid
graph TB
    subgraph "Page Components"
        A[Dashboard.tsx] --> B[Statistics Cards]
        A --> C[Date Range Picker]
        C --> D[Quick Actions]
        E[Login.tsx] --> F[SSO Auto Redirect]
        E --> G[Environment Validation]
    end

    subgraph "Authentication Components"
        H[SSO Service] --> I[OAuth2 Flow Handler]
        H --> J[Token Exchange Service]
        H --> K[User Profile Fetcher]
        L[Auth Context] --> M[JWT + SSO Data Manager]
        L --> N[Session State Controller]
        L --> O[Auto Redirect Manager]
    end

    subgraph "Feature Components"
        P[Customers.tsx] --> Q[Business Filters]
        Q --> R[Region Dropdown]
        Q --> S[Area Dropdown]
        Q --> T[Branch Dropdown]
        Q --> U[Sub Branch Dropdown]
        Q --> V[Outlet Dropdown]
        P --> W[Symptom Filter]
        P --> X[Search Input]
        P --> Y[Customer Table]
        Y --> Z[Pagination Controls]
    end

    subgraph "Shared Services"
        AA[API Service] --> BB[Axios Client]
        AA --> CC[Error Handling]
        DD[React Query] --> EE[Cache Management]
        DD --> FF[Data Fetching]
    end

    subgraph "External Integrations"
        GG[SSO] --> HH[OAuth2 Provider]
        II[Backend API] --> JJ[JWT Authentication]
        II --> KK[SSO Data Processor]
    end

    subgraph "UI Library"
        LL[Material-UI] --> MM[DataGrid]
        LL --> NN[Charts]
        LL --> OO[Form Controls]
        LL --> PP[User Profile Display]
        LL --> QQ[SSO Status Indicators]
    end

    A --> L
    A --> AA
    A --> DD
    E --> H
    H --> L
    P --> L
    P --> AA
    P --> DD
    L --> GG
    AA --> II
    B --> LL
    Y --> LL
    F --> LL

    style H fill:#e1f5fe
    style L fill:#fff3e0
    style GG fill:#ffebee
    style II fill:#f3e5f5
    style LL fill:#e8f5e8
```

## Frontend Architecture Summary

| Diagram | Purpose | Key Insights |
|---------|---------|--------------|
| 🖥️ **System Architecture (SSO Enhanced)** | Complete frontend structure with SSO | React components, SSO integration, state management, external services |
| 🔐 **SSO Authentication Flow** | OAuth2 + SSO process | SSO redirect, token exchange, user profile fetch, backend integration |
| 🎯 **Filter Cascade Logic** | Business filter workflow | One API call → Multiple frontend filters |
| 📄 **Pagination Flow** | Client-side pagination | Cache hit/miss logic, data slicing |
| 💾 **Caching Strategy** | Data caching layers | React Query → In-Memory → Browser storage |
| 🚨 **Error Handling** | Error management | Different error types → User feedback |
| ⚡ **Component Lifecycle** | React component flow | Mount → Load → Interact → Update → Re-render |
| 🧩 **Component Architecture (SSO Enhanced)** | Component relationships with SSO | Authentication → Page → Feature → Shared → UI → External services |

### 🎨 Frontend Diagram Features:

- **Sequence Diagrams**: SSO authentication and API flows with OAuth2
- **State Diagrams**: Component lifecycle and filter logic
- **Flowcharts**: Data processing and error handling
- **Graph Diagrams**: Component architecture with SSO integration
- **Custom Styling**: Color coding for different component types
- **SSO Integration**: External service connections and authentication flows

## Features

### Backend Features
- 🔍 Suspicious customer analysis from BigQuery
- 📊 Advanced analytics (symptoms, geographic, trends, risk assessment)
- 🔐 **ENHANCED**: SSO integration with OAuth2 support
- 🔐 **ENHANCED**: JWT tokens with SSO user profile data
- 🔐 **ENHANCED**: Dual authentication: Basic Auth + SSO data support
- 📈 Real-time data processing
- 🏗️ RESTful API with Pydantic validation
- 🧹 Clean codebase with removed unused endpoints
- 🏢 **NEW**: Business hierarchy filters (Region → Area → Branch → Sub Branch → Outlet)
- 🔍 **NEW**: Dynamic symptom filtering from BigQuery data
- 📄 **NEW**: Client-side pagination (up to 1000 records in memory)
- 👤 **NEW**: SSO user profile integration (NIK, jabatan, unit kerja, etc.)
- 🔐 **NEW**: Enhanced login endpoint with SSO data processing

### Frontend Features
- 📱 Responsive Material-UI design
- 📊 Interactive charts (Bar, Pie, Area, Line)
- 🗺️ Geographic analysis with filters
- 📈 Trend analysis with multiple time periods
- 🛡️ Risk assessment dashboard
- 🔗 Evidence graph visualization with React Flow
- 🔐 **ENHANCED**: SSO authentication with OAuth2 flow
- 🔐 **ENHANCED**: JWT token management with SSO user data
- 👤 **ENHANCED**: Real SSO user profile display (NIK, nama, email, jabatan)
- 🔒 **ENHANCED**: Environment variable-based credential management
- 🏢 **NEW**: Cascading business hierarchy filters
- 🔍 **NEW**: Dynamic symptom filters populated from BigQuery
- 📄 **NEW**: Enhanced pagination (15 items/page with direct page input)
- ⚡ **NEW**: Client-side data processing for better UX
- 🔐 **NEW**: Automatic SSO redirect without manual login forms
- 🌐 **NEW**: Cloud Run deployment with secure environment variables

## Deployment

### Prerequisites

1. **Google Cloud Project** with BigQuery access
2. **Service Account** with BigQuery permissions
3. **Artifact Registry** repository created
4. **Cloud Run** enabled

### Backend Deployment

```bash
# Navigate to backend directory
cd backend

# Submit Cloud Build
gcloud builds submit --config cloudbuild.yaml
```

**Backend Service Details:**
- **Service Name**: `be-new-fds`
- **URL**: `https://be-new-fds-7yfhrbby3q-et.a.run.app`
- **Region**: `asia-southeast2`
- **Memory**: `2Gi`
- **CPU**: `1`
- **Port**: `8000`

### Frontend Deployment

```bash
# Navigate to frontend directory
cd frontend

# Build with backend URL
docker build -t asia-southeast2-docker.pkg.dev/data-analytics/new-fds/fe-new-fds \
  --build-arg REACT_APP_API_URL=https://be-new-fds-7yfhrbby3q-et.a.run.app .

# Deploy to Cloud Run
gcloud run deploy fe-new-fds \
  --image asia-southeast2-docker.pkg.dev/data-analytics/new-fds/fe-new-fds \
  --platform managed \
  --region asia-southeast2 \
  --allow-unauthenticated \
  --memory 512Mi \
  --cpu 1 \
  --port 80
```

**Frontend Service Details:**
- **Service Name**: `fe-new-fds`
- **Region**: `asia-southeast2`
- **Memory**: `512Mi`
- **CPU**: `1`
- **Port**: `80`

### Environment Variables

**Backend Environment Variables:**
```bash
# Application Settings
DEBUG=false
HOST=0.0.0.0
PORT=8000

# Google Cloud Project IDs
CRM_PROJECT_ID=crm-production-335312
PROJECT_ID=data-analytics

# Service Account Paths
CRM_SA_PATH=/app/cred/crm.json
SA_PATH=/app/cred/bq_dev.json

# BigQuery Settings
PROJECT_ID=data-analytics
DATASET_ID=datamart_audit
TABLE_ID=dm_det_nasabah_suspicious
GOOGLE_APPLICATION_CREDENTIALS=/app/credentials/bq_dev.json

# Security
CORS_ORIGINS=*
SECRET_KEY=you-never-gues-hahahaha

# Redis Settings (optional - not required for Cloud Run)
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=
```

**Frontend Environment Variables:**
```bash
REACT_APP_API_URL=https://be-new-fds-[hash]-uc.a.run.app
```

### Manual Deployment (Alternative)

If you prefer manual deployment:

```bash
# Backend
cd backend
docker build -t gcr.io/YOUR-PROJECT/new-fds/be-new-fds .
docker push gcr.io/YOUR-PROJECT/new-fds/be-new-fds
gcloud run deploy be-new-fds --image gcr.io/YOUR-PROJECT/new-fds/be-new-fds --platform managed --region asia-southeast2

# Frontend
cd frontend
docker build -t gcr.io/YOUR-PROJECT/new-fds/fe-new-fds .
docker push gcr.io/YOUR-PROJECT/new-fds/fe-new-fds
gcloud run deploy fe-new-fds --image gcr.io/YOUR-PROJECT/new-fds/fe-new-fds --platform managed --region asia-southeast2
```

## Authentication Flow

### 🔐 SSO Authentication Implementation

The application has been updated to use **SSO (Single Sign-On)** authentication with automatic backend integration. Here's the complete authentication flow:

#### **🔄 SSO Authentication Process:**

1. **User Access Application** → `http://localhost:3000`
2. **Automatic SSO Redirect** → SSO login page
3. **SSO Authentication** → User enters credentials
4. **Authorization Code** → SSO returns authorization code
5. **Token Exchange** → Frontend gets access token from SSO
6. **User Profile Fetch** → Get user details from SSO `/oauth/check_token`
7. **Backend Authentication** → Auto-login with `data-user`/`1234567891`
8. **JWT Token Generation** → Backend returns JWT for API access
9. **Session Establishment** → User logged in with SSO profile data

#### **📋 Technical Implementation:**

##### **Frontend SSO Integration:**
- **SSO Service** (`ssoService.ts`): Handles OAuth2 flow and token exchange
- **Auth Context** (`AuthContext.tsx`): Manages authentication state
- **Login Component** (`Login.tsx`): Automatic SSO redirect
- **Environment Variables**: Secure credential management

##### **Backend SSO Support:**
- **Enhanced Login Endpoint**: Accepts SSO user data
- **Dynamic User Response**: Returns SSO profile information
- **JWT Token Generation**: Creates tokens with SSO user details

#### **🔧 SSO Configuration:**

**Required Environment Variables:**
```bash
# SSO Provider Configuration
REACT_APP_SSO_CLIENT_ID=your-sso-client-id
REACT_APP_SSO_CLIENT_SECRET=your-sso-client-secret
REACT_APP_SSO_API_URL=https://sso-support-sso-dev.apps.ocp-dev.co.id
REACT_APP_SSO_CREDENTIAL_URL=https://sso-support-sso-dev.apps.ocp-dev.co.id/oauth/check_token
REACT_APP_SSO_LOGOUT_URL=https://sso-support-sso-dev.apps.ocp-dev.co.id/logout

# Backend Authentication
REACT_APP_BACKEND_USERNAME=data-user
REACT_APP_BACKEND_PASSWORD=your-backend-password

# Optional
REACT_APP_SSO_REDIRECT_URL=http://localhost:3000
REACT_APP_API_URL=http://localhost:8000
```

#### **🔄 API Authentication Methods:**

| Endpoint | Authentication Method | Purpose |
|----------|----------------------|---------|
| `POST /auth/login` | Basic Auth + SSO Data | Initial login with SSO integration |
| All API endpoints | JWT Bearer Token | Protected resource access |
| `GET /auth/me` | JWT Bearer Token | Get current user information |

#### **👤 SSO User Data Integration:**

**Data Retrieved from SSO:**
- `user_name` → Used as NIK identifier
- `nama` → Full display name
- `nama_lengkap` → Complete name
- `email` → User email address
- `kode_jabatan` → Job position code
- `nama_jabatan` → Job position name
- `nama_unit_org` → Organization unit
- `nama_unit_kerja` → Work unit
- `nama_grade` → User grade
- `flag_status` → User status

**Backend Response with SSO Data:**
```json
{
  "success": true,
  "user": {
    "id": "6969",
    "username": "6969",
    "email": "ikhsanrobbani@gmail.co.id",
    "name": "ikhsanrobbani",
    "nik": "6969",
    "kode_jabatan": "STF",
    "nama_jabatan": "Staff",
    "nama_unit_org": "Departemen --",
    "nama_unit_kerja": "Divisi --",
    "nama_grade": "Grade 1",
    "flag_status": "1"
  },
  "token": "jwt_token_here",
  "token_type": "bearer"
}
```

#### **🛡️ Security Features:**

- **No Hardcoded Credentials** → All credentials via environment variables
- **Environment Variable Validation** → Application fails gracefully if variables missing
- **Secure Token Exchange** → OAuth2 Authorization Code flow
- **JWT Token Management** → Backend-generated tokens for API access
- **SSO Profile Integration** → Real user data from SSO
- **Automatic Logout** → SSO session termination

#### **🚀 Deployment Ready:**

**Cloud Build Configuration:**
```yaml
# Build substitutions for secure deployment
substitutions:
  _SSO_CLIENT_ID: 'your-production-sso-client-id'
  _SSO_CLIENT_SECRET: 'your-production-sso-client-secret'
  _BACKEND_PASSWORD: 'your-production-backend-password'
```

**Docker Build Arguments:**
```dockerfile
ARG REACT_APP_SSO_CLIENT_ID
ARG REACT_APP_SSO_CLIENT_SECRET
ARG REACT_APP_BACKEND_USERNAME
ARG REACT_APP_BACKEND_PASSWORD
```

### 🔑 Legacy Authentication (For Reference)

**Previous Basic Auth Flow:**
1. Manual username/password entry
2. Basic Auth to backend
3. JWT token generation
4. API access with JWT

**Current SSO Flow:**
1. Automatic SSO redirect
2. SSO authentication
3. Token exchange and user profile fetch
4. Automatic backend login
5. JWT token with SSO user data
6. API access with enhanced user context

### 🎯 Benefits of SSO Implementation

- **🔒 Enhanced Security** → No manual credential entry
- **👥 User Experience** → Single sign-on across systems
- **📊 Rich User Data** → Complete user profile from SSO
- **🔧 Easy Management** → Centralized user management via SSO
- **🚀 Scalability** → Supports multiple users and roles
- **🛡️ Compliance** → Enterprise-grade authentication

## SSO Configuration

The application supports Single Sign-On (SSO) authentication with SSO provider. To enable SSO functionality, create a `.env.local` file in the frontend root directory with the following environment variables:

#### Development Setup (.env.local):
   ```bash
# Create .env.local file in the frontend root directory
cp .env.local.example .env.local

# Then edit .env.local with your actual values:
REACT_APP_API_URL=http://localhost:8000
REACT_APP_SSO_CLIENT_ID=your-actual-sso-client-id
REACT_APP_SSO_CLIENT_SECRET=your-actual-sso-client-secret
REACT_APP_SSO_API_URL=https://sso-support-sso-dev.apps.ocp-dev.co.id
REACT_APP_SSO_CREDENTIAL_URL=https://sso-support-sso-dev.apps.ocp-dev.co.id/oauth/check_token
REACT_APP_SSO_LOGOUT_URL=https://sso-support-sso-dev.apps.ocp-dev.co.id/logout
REACT_APP_SSO_REDIRECT_URL=http://localhost:3000
REACT_APP_BACKEND_USERNAME=data-user
REACT_APP_BACKEND_PASSWORD=your-actual-backend-password
```

#### Production Setup (Cloud Build):
```yaml
# In cloudbuild.yaml substitutions section:
substitutions:
  _SSO_CLIENT_ID: 'your-production-sso-client-id'
  _SSO_CLIENT_SECRET: 'your-production-sso-client-secret'
  _BACKEND_PASSWORD: 'your-production-backend-password'
  # ... other variables
```

**Note**: All credentials are now configured via environment variables for security and deployment flexibility.

### Required Environment Variables

All the following environment variables **MUST** be set for the application to work:

#### Required Variables:
- `REACT_APP_SSO_CLIENT_ID` - SSO Client ID from SSO
- `REACT_APP_SSO_CLIENT_SECRET` - SSO Client Secret from SSO
- `REACT_APP_SSO_API_URL` - SSO API base URL
- `REACT_APP_SSO_CREDENTIAL_URL` - SSO check_token endpoint
- `REACT_APP_BACKEND_USERNAME` - Backend username for authentication
- `REACT_APP_BACKEND_PASSWORD` - Backend password for authentication

#### Optional Variables:
- `REACT_APP_SSO_REDIRECT_URL` - SSO redirect URI (defaults to current origin)
- `REACT_APP_SSO_LOGOUT_URL` - SSO logout URL
- `REACT_APP_API_URL` - Backend API URL (defaults to localhost:8000)

### Security Warning ⚠️

**Never commit actual credentials to version control.** Use:
- Environment variables in development (`.env.local`)
- Cloud Build substitutions in production
- Secret Manager for sensitive data in GCP

### Cloud Build Deployment

The `cloudbuild.yaml` file is configured with secure environment variable handling:

#### Build Substitutions:
```yaml
substitutions:
  _SSO_CLIENT_ID: 'your-actual-sso-client-id'
  _SSO_CLIENT_SECRET: 'your-actual-sso-client-secret'
  _SSO_API_URL: 'https://sso-support-sso-dev.apps.ocp-dev.co.id'
  _SSO_CREDENTIAL_URL: 'https://sso-support-sso-dev.apps.ocp-dev.co.id/oauth/check_token'
  _SSO_LOGOUT_URL: 'https://sso-support-sso-dev.apps.ocp-dev.co.id/logout'
  _BACKEND_USERNAME: 'data-user'
  _BACKEND_PASSWORD: 'your-actual-backend-password'
```

#### Deployment Command:
   ```bash
gcloud builds submit --config cloudbuild.yaml \
  --substitutions _SSO_CLIENT_ID="your-client-id",_SSO_CLIENT_SECRET="your-secret",...
```

#### Security Best Practices:
1. **Use Cloud Build substitutions** for sensitive data
2. **Store secrets in Secret Manager** for production
3. **Rotate credentials regularly**
4. **Use separate credentials** for different environments

### Authentication Method

The application uses **SSO-only authentication**:

1. **Automatic SSO Redirect** - Users are automatically redirected to SSO login page
2. **SSO Authentication** - Users authenticate with their credentials
3. **Backend Login** - System automatically uses fixed credentials (`data-user`/`1234567891`) to login to backend
4. **JWT Token** - Backend returns JWT token for subsequent API calls
5. **Session Management** - User session is established with SSO user profile data

### SSO Authentication Flow

1. **Automatic Redirect** - Application automatically redirects to SSO login page
2. **SSO Provider Authentication** - User authenticates with SSO
3. **Authorization Code Grant** - SSO provider redirects back with authorization code
4. **Token Exchange** - Frontend exchanges code for access token
5. **User Credentials** - Frontend fetches user details from SSO
6. **Backend Authentication** - System automatically uses fixed credentials (`data-user`/`1234567891`) for backend basic auth
7. **JWT Token Generation** - Backend validates credentials and returns JWT token
8. **Session Creation** - User data and JWT token are stored for session management

### SSO Features

- **SSO-Only Authentication** - Automatic redirect to SSO without manual login options
- **OAuth 2.0 Authorization Code Flow** - Secure token exchange
- **Fixed Backend Credentials** - Uses `data-user`/`1234567891` for backend authentication
- **User Profile Integration** - Access to user details (NIK, jabatan, nama lengkap, etc.)
- **JWT Token Management** - Backend JWT tokens for API authentication
- **Automatic Logout** - SSO logout capability
- **Seamless User Experience** - No manual credential entry required

## API Endpoints

### Authentication Endpoints
- `POST /api/customers/auth/login` - Login with Basic Auth, returns JWT token
- `GET /api/customers/auth/me` - Get current user info (JWT or Basic Auth)

### Core Endpoints
- `GET /` - Root endpoint
- `GET /health` - Health check
- `GET /api/customers/` - List suspicious customers with business filters (JWT required)
- `GET /api/customers/{cif}` - Customer details (JWT required)
- `GET /api/customers/{cif}/evidence/graph` - Evidence graph data (JWT required)
- `GET /api/customers/symptoms` - **NEW**: Get dynamic symptom list (JWT required)
- `GET /api/customers/business-filters` - **NEW**: Get business hierarchy data (JWT required)
- `GET /api/customers/statistics/overview` - Statistics overview (JWT required)

### Analytics Endpoints
- `GET /api/customers/analytics/symptom-distribution` - Symptom analysis (JWT required)
- `GET /api/customers/analytics/geographic-analysis` - Geographic analysis (JWT required)
- `GET /api/customers/analytics/trend-analysis` - Trend analysis (JWT required)
- `GET /api/customers/analytics/risk-assessment` - Risk assessment (JWT required)
- `GET /api/customers/analytics/distinct-counts` - Summary counts (JWT required)

## Development

### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

### Frontend Setup
```bash
cd frontend
npm install
npm start
```

## Configuration

### BigQuery Setup
1. Create a service account with BigQuery permissions
2. Download the JSON key file
3. Store it in `backend/app/cred/bq_dev.json`
4. Update the service account path in `backend/app/config.py`

### Environment Variables
Create `.env` file in backend root:

```bash
PROJECT_ID=your-project-id
DATASET_ID=your-dataset
TABLE_ID=your-table
GOOGLE_APPLICATION_CREDENTIALS=/app/credentials/bq_dev.json
CORS_ORIGINS=http://localhost:3000,https://your-domain.com
DEBUG=true
```

## Monitoring

### Health Checks
- Backend: `GET /health`
- Returns JSON with status and version

### Logs
```bash
# View Cloud Run logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=be-new-fds" --limit 50

gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=fe-new-fds" --limit 50
```

## Security

### 🔐 Enhanced Authentication Security (SSO Implementation)

- **OAuth2 Authorization Code Flow**: Secure token exchange with SSO
- **No Hardcoded Credentials**: All sensitive data via environment variables
- **Environment Variable Validation**: Application fails gracefully if required variables missing
- **JWT Token Security**: Bearer tokens with configurable expiration
- **SSO Profile Integration**: Real user data from enterprise SSO provider
- **Automatic Token Refresh**: Seamless session management
- **Secure Logout**: Proper SSO session termination

### 🛡️ Authentication Methods

| Method | Security Level | Use Case |
|--------|----------------|----------|
| **SSO Authentication** | 🔴 **Highest** | Production user access |
| **Basic Auth** | 🟡 **Medium** | Development/API testing |
| **JWT Bearer Tokens** | 🟢 **High** | All API communications |

### 🔒 Security Best Practices Implemented

- ✅ **Credential Rotation**: Environment variables support easy credential updates
- ✅ **No Source Code Secrets**: All credentials externalized
- ✅ **Secure Token Storage**: localStorage with automatic cleanup
- ✅ **Session Management**: Automatic logout on token expiration
- ✅ **Error Handling**: Secure error messages without credential leakage
- ✅ **HTTPS Enforcement**: SSL/TLS required for production
- ✅ **CORS Protection**: Configurable origins for frontend access
- ✅ **BigQuery Security**: Service account authentication with minimal permissions

### 🚨 Security Warnings

⚠️ **Never commit credentials to version control**
⚠️ **Use environment variables for all sensitive data**
⚠️ **Rotate credentials regularly**
⚠️ **Use separate credentials for different environments**
⚠️ **Enable HTTPS in production**
⚠️ **Monitor authentication logs for suspicious activity**

### 🏗️ Security Architecture (SSO Enhanced)

```mermaid
graph TD
    A[User Access] --> B[Environment Check]
    B --> C{Env Vars Valid?}
    C -->|No| D[Application Error]
    C -->|Yes| E[SSO Provider Redirect]
    E --> F[OAuth2 Authentication]
    F --> G[Authorization Code]
    G --> H[Token Exchange]
    H --> I[User Profile Fetch]
    I --> J[SSO Data Processing]
    J --> K[Backend Authentication]
    K --> L[JWT Token Generation]
    L --> M[Enhanced User Session]
    M --> N[API Access Granted]

    O[Environment Variables] --> P[Runtime Injection]
    P --> Q[Docker Build Args]
    Q --> R[Cloud Run Env Vars]
    R --> S[Secure Configuration]

    T[SSO Credentials] --> U[OAuth2 Client]
    U --> V[Token Validation]
    V --> W[User Profile]
    W --> X[Session Data]

    style A fill:#e8f5e8
    style E fill:#fff3e0
    style O fill:#ffebee
    style T fill:#f3e5f5
    style D fill:#ffebee
```

### 🔄 SSO Data Processing Flow

```mermaid
graph TD
    A[SSO Response] --> B{User Fields}
    B --> C[Extract user_name → NIK]
    B --> D[Extract nama → Display Name]
    B --> E[Extract email → User Email]
    B --> F[Extract kode_jabatan → Position]
    B --> G[Extract nama_unit_org → Department]

    C --> H[NIK Processing]
    D --> I[Name Processing]
    E --> J[Email Processing]
    F --> K[Position Processing]
    G --> L[Department Processing]

    H --> M[User Object Creation]
    I --> M
    J --> M
    K --> M
    L --> M

    M --> N[JWT Token with SSO Data]
    N --> O[Frontend User Display]
    N --> P[API Authentication]

    style A fill:#e8f5e8
    style M fill:#fff3e0
    style N fill:#ffebee
```

## Performance

### ⚡ Backend Performance
- ⚡ FastAPI with async support
- 📊 Efficient BigQuery queries with pagination
- 🔐 **ENHANCED**: Optimized SSO authentication processing
- 🗜️ Gzip compression enabled
- 📈 Cloud Run auto-scaling
- 🔄 Stateless architecture (no Redis dependency for Cloud Run)
- 🚀 **NEW**: SSO data caching for improved response times

### 🚀 Frontend Performance
- 🚀 React with code splitting and lazy loading
- 📱 **ENHANCED**: Optimized SSO redirect handling
- 🔄 **ENHANCED**: Improved authentication state management
- 💾 **ENHANCED**: Enhanced caching with SSO user data
- ⚡ **ENHANCED**: Client-side data processing for better UX
- 🌐 **NEW**: Environment variable pre-validation for faster startup
- 🔐 **NEW**: Secure credential loading without runtime delays

### 📊 SSO Performance Benefits
- ⚡ **Single Sign-On**: No repeated credential entry
- 🚀 **Automatic Redirects**: Seamless user experience
- 💾 **Profile Caching**: Reduced API calls for user data
- 🔄 **Token Management**: Efficient JWT token handling
- 🏗️ **Stateless Architecture**: Horizontal scaling support
- 📈 **Enterprise Scale**: Supports multiple concurrent SSO users

## Troubleshooting

### Common Issues

#### 🔍 Data & API Issues
1. **BigQuery Permission Denied**
   - Check service account permissions
   - Verify dataset and table access

2. **CORS Errors**
   - Update CORS_ORIGINS in environment variables
   - Check nginx proxy configuration

3. **API Connection Issues**
   - Update frontend nginx.conf with correct backend URL
   - Verify Cloud Run service URLs

#### 🔐 SSO Authentication Issues
4. **SSO Redirect Loop**
   - Check REACT_APP_SSO_REDIRECT_URL matches Cloud Run URL
   - Verify environment variables are set correctly
   - Clear browser cache and cookies

5. **Environment Variables Missing**
   - Run: `console.log(process.env)` in browser console
   - Check Cloud Build substitutions are applied
   - Verify .env.local file exists (development)

6. **SSO Provider Errors**
   - Check REACT_APP_SSO_CLIENT_ID and SECRET are valid
   - Verify SSO API URLs are accessible
   - Check browser network tab for failed requests

7. **Build Failures**
   - Verify Dockerfile syntax and ARG declarations
   - Check Cloud Build YAML substitutions
   - Ensure all required environment variables are defined

8. **Token Exchange Failures**
   - Check SSO provider is responding
   - Verify OAuth2 flow is working
   - Check browser developer tools for network errors

### Debug Commands

#### 🔍 General Debugging
```bash
# Test backend locally
curl http://localhost:8000/health

# Test API endpoints
curl "http://localhost:8000/api/customers/?page=1&page_size=10"

# View Cloud Run logs
gcloud run services logs read be-new-fds --region asia-southeast2
gcloud run services logs read fe-new-fds --region asia-southeast2
```

#### 🔐 SSO Debugging
```bash
# Check environment variables in browser console
console.log(process.env.REACT_APP_SSO_CLIENT_ID)
console.log(process.env.REACT_APP_SSO_REDIRECT_URL)

# Test SSO token endpoint manually
curl -X POST "https://sso-support-sso-dev.apps.ocp-dev.co.id/oauth/check_token" \
  -H "Authorization: Basic <base64-encoded-client-id:secret>" \
  -d "token=<access-token>"

# Check Cloud Build substitutions
gcloud builds list --filter="status=SUCCESS" --limit=5

# View build logs
gcloud builds log read <build-id>

# Check Cloud Run environment variables
gcloud run services describe fe-new-fds --region asia-southeast2 --format="export"
```

#### 🌐 Network Debugging
```bash
# Test SSO connectivity
curl -I "https://sso-support-sso-dev.apps.ocp-dev.co.id/oauth/authorize"

# Check CORS headers
curl -H "Origin: http://localhost:3000" \
  -H "Access-Control-Request-Method: GET" \
  -X OPTIONS "https://be-new-fds-[hash].run.app/api/customers/"

# Test JWT token validity
curl -H "Authorization: Bearer <your-jwt-token>" \
  "http://localhost:8000/api/customers/auth/me"
```

## Documentation

### API Documentation
- **API Contracts**: Complete API specification in `API_CONTRACTS.md`
- **Backend README**: Detailed backend setup and API docs in `backend/README.md`
- **Frontend README**: Frontend setup and architecture in `frontend/README.md`

### Interactive API Docs
Once the backend is running, visit:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **OpenAPI Schema**: `http://localhost:8000/openapi.json`

## Recent Changes

### Version 1.2.0 (Latest Updates) - SSO Authentication Implementation
- ✅ **NEW**: Complete SSO integration with OAuth2 Authorization Code flow
- ✅ **NEW**: Automatic SSO redirect without manual login forms
- ✅ **NEW**: SSO user profile data integration (NIK, nama, jabatan, unit kerja, etc.)
- ✅ **NEW**: Environment variable-based credential management for security
- ✅ **NEW**: Enhanced backend login endpoint with SSO data support
- ✅ **NEW**: Cloud Build configuration with secure substitutions
- ✅ **IMPROVED**: User interface displays real SSO user information
- ✅ **IMPROVED**: JWT token generation includes SSO user profile data
- ✅ **ENHANCED**: Security with no hardcoded credentials in source code
- ✅ **UPDATED**: Comprehensive documentation for SSO authentication flow

### Version 1.1.0 (Previous Updates)
- ✅ **NEW**: Business hierarchy filters (Region → Area → Branch → Sub Branch → Outlet)
- ✅ **NEW**: Dynamic symptom filtering from BigQuery data
- ✅ **NEW**: Client-side pagination (15 items/page with direct page input)
- ✅ **NEW**: Enhanced API endpoints (`/symptoms`, `/business-filters`)
- ✅ **IMPROVED**: Frontend UX with cascading filters and in-memory data processing
- ✅ **FIXED**: TypeScript compilation errors and type safety
- ✅ **UPDATED**: Documentation with current deployment URLs and configurations

### Version 1.0.0
- ✅ **Removed unused endpoints**: Cleaned up `/test-simple`, `/test-minimal`, `/working`, `/test-raw`
- ✅ **Implemented secure two-phase authentication**: Basic Auth → JWT Token → JWT for API access
- ✅ **Enhanced security**: Password hashing, JWT tokens, proper auth flow
- ✅ **Updated frontend**: JWT token management and automatic auth headers
- ✅ **Comprehensive documentation**: API contracts, detailed READMEs for both services

### 🔄 Authentication Evolution

**Version 1.0.0**: Basic Auth → JWT Token
**Version 1.1.0**: Enhanced filtering and pagination
**Version 1.2.0**: SSO Integration → Rich user profiles → Enterprise authentication

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with proper testing
4. Update documentation for API changes
5. Submit a pull request

