# Campus-Eats

A microservice-based food ordering platform for campus environments.

## Architecture

![Architecture Diagram](docs/archi.png)


## Quick Start

### 1. Initialize Project Structure

```bash
# Run from the project root directory
./scripts/init-backend.sh
```

This creates the complete backend structure with:

- FastAPI services (auth, user, api-gateway)
- Shared database layer
- Configuration files
- Git repository

### 2. Setup Virtual Environments

```bash
# Setup all environments at once
./scripts/setup_env.sh
```

Or setup individual services:

```bash
# Auth service
cd backend/services/auth
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# User service
cd backend/services/user
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# API Gateway
cd backend/api-gateway
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Run Services

```bash
# Auth service (port 8001)
cd backend/services/auth
source venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8001

# User service (port 8002)
cd backend/services/user
source venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8002

# API Gateway (port 8000)
cd backend/api-gateway
source venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
