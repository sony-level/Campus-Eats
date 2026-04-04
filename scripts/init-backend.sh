#!/usr/bin/env bash
set -Eeuo pipefail

# -----------------------------------------------------------------------------
# Campus-Eats initializer
# Creates a minimal monorepo structure with:
# - mobile-app/
# - backend/
#   - api-gateway/
#   - services/auth/
#   - services/user/
#   - shared/db/
#   - db/auth/
#   - db/user/
#   - requirements.txt
# - Jenkinsfile at root
# - .gitignore only if missing
#
# Notes:
# - Uses `uv init --bare` for minimal Python project initialization
# - Creates only useful folders and placeholder files
# - Does not generate application code
#
# Author: level sony
# -----------------------------------------------------------------------------

PROJECT_NAME="Campus-Eats"
ROOT_DIR="${PWD}"
BACKEND_DIR="${ROOT_DIR}/backend"
SERVICES_DIR="${BACKEND_DIR}/services"
SHARED_DIR="${BACKEND_DIR}/shared"
DB_DIR="${BACKEND_DIR}/db"

log() {
  printf '\n[INFO] %s\n' "$1"
}

require_command() {
  local cmd="$1"
  if ! command -v "$cmd" >/dev/null 2>&1; then
    printf '[ERROR] Missing required command: %s\n' "$cmd" >&2
    exit 1
  fi
}

create_dir() {
  local dir_path="$1"
  mkdir -p "$dir_path"
}

create_file_if_missing() {
  local file_path="$1"
  if [[ ! -f "$file_path" ]]; then
    touch "$file_path"
  fi
}

init_uv_project_bare() {
  local dir_path="$1"

  # Initialize a minimal uv project only if pyproject.toml does not exist
  if [[ ! -f "${dir_path}/pyproject.toml" ]]; then
    uv init --bare "$dir_path" >/dev/null
  fi
}

append_workspace_members() {
  local backend_pyproject="$1"

  # Add a uv workspace section only if it does not already exist
  if ! grep -q '\[tool\.uv\.workspace\]' "$backend_pyproject" 2>/dev/null; then
    cat >> "$backend_pyproject" <<'EOF'

[tool.uv.workspace]
members = [
  "api-gateway",
  "services/auth",
  "services/user",
]
EOF
  fi
}

write_common_requirements() {
  local requirements_file="$1"

  # Create shared requirements only if the file does not exist
  if [[ ! -f "$requirements_file" ]]; then
    cat > "$requirements_file" <<'EOF'
fastapi
uvicorn[standard]
sqlalchemy
pydantic-settings
asyncpg
alembic
httpx
python-dotenv
EOF
  fi
}

write_gitignore_if_missing() {
  local gitignore_file="$1"

  if [[ ! -f "$gitignore_file" ]]; then
    cat > "$gitignore_file" <<'EOF'
# Python
__pycache__/
*.py[cod]
*.pyo
*.pyd
.venv/
.env
.env.*
.pytest_cache/
.mypy_cache/
.ruff_cache/

# Node
node_modules/

# OS / Editor
.DS_Store
.vscode/
.idea/

# Build artifacts
dist/
build/
EOF
  fi
}

create_shared_db_structure() {
  local shared_db_dir="$1"

  # Shared DB connection layer
  create_dir "$shared_db_dir"
  create_file_if_missing "${shared_db_dir}/__init__.py"
  create_file_if_missing "${shared_db_dir}/config.py"
  create_file_if_missing "${shared_db_dir}/engine.py"
  create_file_if_missing "${shared_db_dir}/session.py"
  create_file_if_missing "${shared_db_dir}/base.py"
}

create_service_min_structure() {
  local service_dir="$1"

  # Minimal service structure without application code
  create_dir "${service_dir}/app"
  create_file_if_missing "${service_dir}/app/__init__.py"
  create_file_if_missing "${service_dir}/app/main.py"
  create_file_if_missing "${service_dir}/requirements.txt"
  create_file_if_missing "${service_dir}/README.md"
  
  # Add basic FastAPI requirements for pip
  cat > "${service_dir}/requirements.txt" <<'EOF'
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
python-multipart==0.0.6
httpx==0.25.2
EOF
}

main() {
  require_command git
  # require_command uv # Commented out - uv not installed

  log "Creating project root (current directory)"
  # create_dir "$ROOT_DIR" # Already in the project directory

  log "Initializing Git repository"
  if [[ ! -d "${ROOT_DIR}/.git" ]]; then
    git -C "$ROOT_DIR" init >/dev/null
  fi

  log "Creating root directories"
  create_dir "${ROOT_DIR}/mobile-app"
  create_dir "${ROOT_DIR}/ci-cd"
  create_dir "${BACKEND_DIR}"

  log "Creating backend directories"
  create_dir "${BACKEND_DIR}/api-gateway"
  create_dir "${SERVICES_DIR}/auth"
  create_dir "${SERVICES_DIR}/user"
  create_dir "${SHARED_DIR}"
  create_dir "${DB_DIR}/auth"
  create_dir "${DB_DIR}/user"

  log "Creating shared DB layer"
  create_shared_db_structure "${SHARED_DIR}/db"

  log "Initializing projects"
  # init_uv_project_bare "${BACKEND_DIR}" # Commented out - uv not installed
  # init_uv_project_bare "${BACKEND_DIR}/api-gateway"
  # init_uv_project_bare "${SERVICES_DIR}/auth"
  # init_uv_project_bare "${SERVICES_DIR}/user"

  # log "Adding workspace members to backend/pyproject.toml"
  # append_workspace_members "${BACKEND_DIR}/pyproject.toml" # Commented out - uv not installed

  log "Creating minimal service structures"
  create_service_min_structure "${BACKEND_DIR}/api-gateway"
  create_service_min_structure "${SERVICES_DIR}/auth"
  create_service_min_structure "${SERVICES_DIR}/user"

  log "Creating DB placeholder files"
  create_file_if_missing "${DB_DIR}/auth/.gitkeep"
  create_file_if_missing "${DB_DIR}/user/.gitkeep"

  log "Creating shared backend files"
  create_file_if_missing "${BACKEND_DIR}/requirements.txt"
  write_common_requirements "${BACKEND_DIR}/requirements.txt"
  create_file_if_missing "${BACKEND_DIR}/README.md"

  log "Creating root files"
  create_file_if_missing "${ROOT_DIR}/Jenkinsfile"
  create_file_if_missing "${ROOT_DIR}/README.md"

  log "Creating .gitignore if missing"
  write_gitignore_if_missing "${ROOT_DIR}/.gitignore"

  log "Initialization completed successfully"
  printf '\nProject created at: %s\n' "${ROOT_DIR}"
}

main "$@"