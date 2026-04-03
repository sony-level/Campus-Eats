#!/bin/bash
set -e

# -----------------------------------------------------------------------------
# Campus-Eats Environment Setup Script
# Sets up virtual environments for all backend services
#
# Usage: ./scripts/setup_env.sh
# -----------------------------------------------------------------------------

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
BACKEND_DIR="${PROJECT_ROOT}/backend"

log() {
  printf '\n[INFO] %s\n' "$1"
}

setup_service_env() {
  local service_dir="$1"
  local service_name="$2"
  
  if [[ -d "$service_dir" ]]; then
    log "Setting up environment for $service_name service..."
    cd "$service_dir"
    
    # Create virtual environment if it doesn't exist
    if [[ ! -d "venv" ]]; then
      log "Creating virtual environment for $service_name..."
      python3 -m venv venv
    fi
    
    # Activate virtual environment and install requirements
    log "Installing requirements for $service_name..."
    source venv/bin/activate
    pip install -r requirements.txt
    
    log "$service_name service setup complete!"
    cd "$PROJECT_ROOT"
  else
    log "Warning: $service_dir does not exist"
  fi
}

setup_backend_env() {
  if [[ -d "$BACKEND_DIR" ]]; then
    log "Setting up shared backend environment..."
    cd "$BACKEND_DIR"
    
    # Create virtual environment if it doesn't exist
    if [[ ! -d "venv" ]]; then
      log "Creating shared backend virtual environment..."
      python3 -m venv venv
    fi
    
    # Activate virtual environment and install requirements
    log "Installing shared backend requirements..."
    source venv/bin/activate
    pip install -r requirements.txt
    
    log "Shared backend environment setup complete!"
    cd "$PROJECT_ROOT"
  else
    log "Warning: $BACKEND_DIR does not exist"
  fi
}

main() {
  log "Setting up environments for Campus-Eats backend services..."
  
  # Setup shared backend environment
  setup_backend_env
  
  # Setup individual service environments
  setup_service_env "${BACKEND_DIR}/api-gateway" "API Gateway"
  setup_service_env "${BACKEND_DIR}/services/auth" "Auth"
  setup_service_env "${BACKEND_DIR}/services/user" "User"
  
  log "All environments setup complete!"
  printf '\nTo activate environments:\n'
  printf '  Shared backend: cd backend && source venv/bin/activate\n'
  printf '  Auth service: cd backend/services/auth && source venv/bin/activate\n'
  printf '  User service: cd backend/services/user && source venv/bin/activate\n'
  printf '  API Gateway: cd backend/api-gateway && source venv/bin/activate\n'
  printf '\nTo run services:\n'
  printf '  Auth service: cd backend/services/auth && source venv/bin/activate && uvicorn app.main:app --reload --host 0.0.0.0 --port 8001\n'
  printf '  User service: cd backend/services/user && source venv/bin/activate && uvicorn app.main:app --reload --host 0.0.0.0 --port 8002\n'
  printf '  API Gateway: cd backend/api-gateway && source venv/bin/activate && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000\n'
}

main "$@"
