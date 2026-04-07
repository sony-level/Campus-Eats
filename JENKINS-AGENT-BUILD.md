# Jenkins Agent Build Guide

## Overview

This guide covers building and deploying the hardened Jenkins SSH agent with comprehensive development tools and security measures.

## Features

- **SSH Key Authentication**: Secure key-based auth (no passwords)
- **Development Tools**: Docker CLI, Podman, AWS CLI, Google Cloud SDK, Rust, Go, Java 21, Maven, Git, Python 3.13
- **Security Hardening**: System updates, file cleanup, SSH hardening, minimal attack surface
- **Maintainer**: Sony Level

## Build Options

### Option 1: Quick Build

```bash
docker build -f Dockerfile.agent -t jenkins-agent:latest .
```

### Option 2: Build with Progress Output

```bash
docker build --no-cache --progress=plain -f Dockerfile.agent -t jenkins-agent:latest .
```

### Option 3: Multi-arch Build (if needed)

```bash
docker buildx build -f Dockerfile.agent -t jenkins-agent:latest --platform linux/amd64,linux/arm64 .
```

## Deployment Options

### Option A: Manual Container (for testing)

```bash
# Start the container
docker run -d --name jenkins-ssh-agent \
  -p 2222:22 \
  --restart unless-stopped \
  jenkins-agent:latest

# Extract SSH key
docker cp jenkins-ssh-agent:/home/jenkins/.ssh/id_rsa ./jenkins-agent-key
chmod 600 ./jenkins-agent-key

# Test SSH connection
ssh -i ./jenkins-agent-key -p 2222 jenkins@localhost
```

### Option B: Jenkins Docker Cloud (recommended)

```bash
# Push to registry first
docker tag jenkins-agent:latest ghcr.io/your-username/jenkins-agent:latest
docker push ghcr.io/your-username/jenkins-agent:latest
```

## Jenkins Configuration

### Method 1: Docker Cloud (Automatic)

1. **Manage Jenkins** > **Manage Nodes and Clouds** > **Configure Clouds** > **Docker**
2. **Docker Host URI**: `tcp://your-docker-host:port` (or your Docker daemon)
3. **Docker Agent Template**:
   - **Labels**: `jenkins-agent-docker`
   - **Docker Image**: `ghcr.io/your-username/jenkins-agent:latest`
   - **Connect method**: `Connect with SSH`
   - **User**: `jenkins`
   - **Port**: `2222`
   - **Connection Timeout**: `60`
   - **Maximum Number of Retries**: `5`
   - **Seconds To Wait Between Retries**: `10`

### Method 2: Manual Node (Static)

1. **Manage Jenkins** > **Manage Nodes and Clouds** > **New Node**
2. **Node name**: `jenkins-ssh-agent`
3. **Remote root directory**: `/home/jenkins/agent`
4. **Labels**: `jenkins-agent-docker`
5. **Launch method**: `Launch agents via SSH`
6. **Host**: `your-server-ip` or `localhost`
7. **Port**: `2222`
8. **Credentials**: Add SSH Username with private key

## SSH Key Setup

### Extract Key from Container

```bash
# Copy private key
docker cp jenkins-ssh-agent:/home/jenkins/.ssh/id_rsa ./jenkins-agent-key

# Set proper permissions
chmod 600 ./jenkins-agent-key

# View key (for Jenkins credentials)
cat ./jenkins-agent-key
```

### Add to Jenkins Credentials

1. **Manage Jenkins** > **Manage Credentials**
2. **Global credentials** > **Add Credentials**
3. **Kind**: `SSH Username with private key`
4. **Username**: `jenkins`
5. **Private Key**: **Enter directly** > paste key content
6. **No passphrase** (key was generated without passphrase)

## Jenkinsfile Usage

```groovy
pipeline {
    agent {
        label 'jenkins-agent-docker'
    }

    stages {
        stage('Build') {
            steps {
                sh 'echo "Using hardened Jenkins agent"'
                sh 'docker --version'
                sh 'python3 --version'
                sh 'java -version'
                sh 'mvn --version'
                sh 'aws --version'
                sh 'gcloud version'
                sh 'git --version'
            }
        }
    }
}
```

## Security Features

### System Hardening

- Ubuntu security updates applied
- Unnecessary packages and files removed
- Temporary files cleaned up
- Documentation and man pages removed
- Package caches cleared

### SSH Hardening

- Root login disabled
- Password authentication disabled
- Protocol 2 only
- X11 forwarding disabled
- TCP forwarding disabled
- Max auth tries: 3
- Max sessions: 2
- Connection timeouts configured

### Container Security

- Non-root user (jenkins)
- SSH key authentication only
- Minimal attack surface
- Secure file permissions

## Available Tools

### Development Languages

- **Python 3.13** + FastAPI, pytest, SQLAlchemy
- **Java 21** + Maven 3.9.9
- **Rust** (via rustup)
- **Go** (system package)

### Cloud & Container Tools

- **Docker CLI** (latest)
- **Podman** (container management)
- **AWS CLI** v2
- **Google Cloud SDK** (latest)

### Build Tools

- **Git** (version control)
- **Maven** (Java builds)
- **Cargo** (Rust builds)
- **Pip** (Python packages)

## Troubleshooting

### Build Issues

```bash
# Clean build
docker builder prune -f
docker build --no-cache -f Dockerfile.agent -t jenkins-agent:latest .

# Check build logs
docker build --progress=plain -f Dockerfile.agent -t jenkins-agent:latest .
```

### SSH Connection Issues

```bash
# Check SSH service
docker exec jenkins-ssh-agent service ssh status

# Check SSH config
docker exec jenkins-ssh-agent cat /etc/ssh/sshd_config

# Test SSH manually
ssh -i ./jenkins-agent-key -v -p 2222 jenkins@localhost
```

### Permission Issues

```bash
# Fix key permissions
chmod 600 ./jenkins-agent-key

# Check container user
docker exec jenkins-ssh-agent whoami
```

## Environment Variables

The agent supports these environment variables:

- `BACKEND_DIR`: Working directory (default: `/app`)
- `JAVA_HOME`: Java installation path
- `PATH`: Includes all tool binaries

## Maintenance

### Update Agent

```bash
# Rebuild with latest changes
docker build -f Dockerfile.agent -t jenkins-agent:latest .

# Update running container
docker stop jenkins-ssh-agent
docker rm jenkins-ssh-agent
# Restart with new image
```

### Security Updates

```bash
# Periodically rebuild to get latest security patches
docker build --no-cache -f Dockerfile.agent -t jenkins-agent:latest .
```

## Production Deployment

### Registry Push

```bash
# Tag for production
docker tag jenkins-agent:latest ghcr.io/your-username/jenkins-agent:v1.0.0

# Push to registry
docker push ghcr.io/your-username/jenkins-agent:v1.0.0
```

### VPS Deployment

```bash
# On VPS with Docker daemon
docker run -d --name jenkins-ssh-agent \
  -p 2222:22 \
  --restart unless-stopped \
  ghcr.io/your-username/jenkins-agent:v1.0.0

# Configure Jenkins to connect to VPS IP:2222
```

## Monitoring

### Container Health

```bash
# Check container status
docker ps | grep jenkins-ssh-agent

# Check logs
docker logs jenkins-ssh-agent

# Check resource usage
docker stats jenkins-ssh-agent
```

### Jenkins Agent Status

- Check Jenkins node status
- Monitor build execution
- Review agent logs in Jenkins UI

This hardened Jenkins agent provides a secure, feature-rich environment for CI/CD pipelines with comprehensive development tooling.
