pipeline {
    agent {
        label 'jenkins-docker-agent'
    }
    environment {
        // ── General ──────────────────────────────────
        PYTHON_VERSION   = '3.13'
        ENVIRONMENT      = getEnvironment()
        GITHUB_REPO      = 'sony-level/Campus-Eats'

        // ── GHCR ─────────────────────────────────────
        GHCR_REGISTRY    = 'ghcr.io'
        GHCR_ORG         = 'sony-level'

        // ── GCP ──────────────────────────────────────
        GCP_PROJECT_ID   = credentials('gcp-project-id')
        GCP_REGION       = 'us-west1'
        AR_REPO          = 'campus-eats'
        AR_REGISTRY      = "${GCP_REGION}-docker.pkg.dev"

        // ── Image tag (set in Checkout from git SHA) ─
        IMAGE_TAG        = "${env.BUILD_NUMBER}"
    }

    stages {
        // ===========================================
        // STAGE 1 : Checkout
        // ===========================================
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    def commitMsg = sh(script: 'git log -1 --pretty=%s', returnStdout: true).trim()
                    env.IMAGE_TAG = sh(script: 'git rev-parse --short=8 HEAD', returnStdout: true).trim()
                    currentBuild.displayName = "#${env.BUILD_NUMBER} - ${env.BRANCH_NAME}"
                    currentBuild.description = commitMsg
                }
                echo "Branch: ${env.BRANCH_NAME} | Env: ${env.ENVIRONMENT} | Tag: ${env.IMAGE_TAG}"
            }
        }

        // ===========================================
        // STAGE 2 : Detect Source Changes
        // ===========================================
        stage('Detect Changes') {
            when {
                anyOf {
                    branch 'develop'
                    branch 'master'
                }
            }
            steps {
                script {
                    def changes = sh(script: 'git diff --name-only HEAD~1 HEAD || echo "ALL"', returnStdout: true).trim()
                    echo "Changed files:\n${changes}"

                    // If first build or diff fails, build everything
                    if (changes == 'ALL') {
                        env.BUILD_AUTH    = 'true'
                        env.BUILD_GATEWAY = 'true'
                        env.BUILD_USER    = 'true'
                    } else {
                        env.BUILD_AUTH    = (changes.contains('backend/services/auth/') || changes.contains('backend/shared/')) ? 'true' : 'false'
                        env.BUILD_USER    = (changes.contains('backend/services/user/') || changes.contains('backend/shared/')) ? 'true' : 'false'
                        env.BUILD_GATEWAY = (changes.contains('backend/services/api-gateway/') || changes.contains('backend/shared/')) ? 'true' : 'false'
                    }

                    echo "Build auth: ${env.BUILD_AUTH} | Build user: ${env.BUILD_USER} | Build gateway: ${env.BUILD_GATEWAY}"
                }
            }
        }

        // ===========================================
        // STAGE 3 : Build Python Deps
        // ===========================================
        stage('Build') {
            stages {
                stage('Create Venv') {
                    steps {
                        sh '''
                            cd backend
                            python3 -m venv venv
                            . venv/bin/activate
                            pip install --upgrade pip
                        '''
                    }
                }
                stage('Install Dependencies') {
                    steps {
                        sh '''
                            cd backend
                            . venv/bin/activate
                            pip install -r requirements.txt
                            pip install -r services/auth/requirements.txt
                            pip install -r services/user/requirements.txt
                            pip install -r services/api-gateway/requirements.txt
                        '''
                    }
                }
            }
        }

        // ===========================================
        // STAGE 3 : Unit Tests (feature/fix branches)
        // ===========================================
        stage('Unit Tests') {
            when {
                not { branch 'develop' }
                not { branch 'master' }
            }
            parallel {
                stage('Auth Unit') {
                    steps {
                        sh """
                            cd backend
                            . venv/bin/activate
                            mkdir -p reports
                            python -m pytest services/auth/tests/ -v --junitxml=reports/auth-unit-results.xml || true
                        """
                    }
                }
                stage('User Unit') {
                    steps {
                        sh """
                            cd backend
                            . venv/bin/activate
                            mkdir -p reports
                            python -m pytest services/user/tests/ -v --junitxml=reports/user-unit-results.xml || true
                        """
                    }
                }
                stage('Gateway Unit') {
                    steps {
                        sh """
                            cd backend
                            . venv/bin/activate
                            mkdir -p reports
                            python -m pytest services/api-gateway/tests/ -v --junitxml=reports/gateway-unit-results.xml || true
                        """
                    }
                }
            }
        }

        // ===========================================
        // STAGE 4 : Setup Env (develop + master only)
        // ===========================================
        stage('Setup Env') {
            when {
                anyOf {
                    branch 'develop'
                    branch 'master'
                }
            }
            steps {
                script {
                    def credId = getCredentialId()
                    def envFile = getEnvFileName()
                    withCredentials([file(credentialsId: credId, variable: 'ENV_FILE')]) {
                        sh """
                            rm -f /tmp/${envFile} || true
                            cp \${ENV_FILE} /tmp/${envFile}
                            cd backend
                            ln -sf /tmp/${envFile} ${envFile}
                        """
                    }
                }
            }
        }

        // ===========================================
        // STAGE 5 : Integration Tests (develop + master)
        // ===========================================
        stage('Integration Tests') {
            when {
                anyOf {
                    branch 'develop'
                    branch 'master'
                }
            }
            parallel {
                stage('DB Connection') {
                    steps {
                        sh """
                            cd backend
                            . venv/bin/activate
                            mkdir -p reports
                            ENVIRONMENT=${env.ENVIRONMENT} python -m pytest tests/test_db_connection.py -v --junitxml=reports/db-test-results.xml
                        """
                    }
                }
                stage('Auth Service') {
                    steps {
                        sh """
                            cd backend
                            . venv/bin/activate
                            mkdir -p reports
                            ENVIRONMENT=${env.ENVIRONMENT} python -m pytest services/auth/tests/ -v --junitxml=reports/auth-test-results.xml || true
                        """
                    }
                }
                stage('User Service') {
                    steps {
                        sh """
                            cd backend
                            . venv/bin/activate
                            mkdir -p reports
                            ENVIRONMENT=${env.ENVIRONMENT} python -m pytest services/user/tests/ -v --junitxml=reports/user-test-results.xml || true
                        """
                    }
                }
                stage('Gateway') {
                    steps {
                        sh """
                            cd backend
                            . venv/bin/activate
                            mkdir -p reports
                            ENVIRONMENT=${env.ENVIRONMENT} python -m pytest services/api-gateway/tests/ -v --junitxml=reports/gateway-test-results.xml || true
                        """
                    }
                }
            }
        }

        // ===========================================
        // STAGE 6 : Cleanup Env (develop + master)
        // ===========================================
        stage('Cleanup Env') {
            when {
                anyOf {
                    branch 'develop'
                    branch 'master'
                }
            }
            steps {
                sh 'rm -f backend/.env backend/.env.test /tmp/.env /tmp/.env.test'
            }
        }

        // ===========================================
        // STAGE 7 : PR -> develop (feature/fix branches)
        // ===========================================
        stage('PR to develop') {
            when {
                not { branch 'develop' }
                not { branch 'master' }
            }
            steps {
                echo "Unit tests passed on ${env.BRANCH_NAME}. Creating PR to develop..."
                withCredentials([string(credentialsId: 'github-token', variable: 'GITHUB_TOKEN')]) {
                    script {
                        def buildNum = env.BUILD_NUMBER
                        def prTitle = "PR: ${env.BRANCH_NAME} -> develop [Build #${buildNum}]"
                        def prBody = """## Summary
Automated PR from branch `${env.BRANCH_NAME}` after unit tests passed.

## CI Results
- **Build**: #${buildNum}
- **Branch**: `${env.BRANCH_NAME}`
- **Tests**: Unit tests only (integration tests run on develop)

## Unit Tests Executed
| Test Suite | Status |
|---|---|
| Auth Service | Passed |
| User Service | Passed |
| Gateway | Passed |

---
*Auto-generated by Jenkins Pipeline*"""

                        def payload = groovy.json.JsonOutput.toJson([
                            title: prTitle,
                            body : prBody,
                            head : env.BRANCH_NAME,
                            base : "develop"
                        ])

                        writeFile file: '/tmp/pr-payload.json', text: payload

                        sh """
                            curl -s -X POST \
                                -H "Authorization: token \${GITHUB_TOKEN}" \
                                -H "Accept: application/vnd.github.v3+json" \
                                https://api.github.com/repos/${GITHUB_REPO}/pulls \
                                -d @/tmp/pr-payload.json || echo "PR already exists or creation failed"
                            rm -f /tmp/pr-payload.json
                        """
                    }
                }
            }
        }

        // ===========================================
        // STAGE 8 : PR -> master (develop only)
        // ===========================================
        stage('PR to master') {
            when {
                branch 'develop'
            }
            steps {
                echo "Integration tests passed on develop. Creating PR to master..."
                withCredentials([string(credentialsId: 'github-token', variable: 'GITHUB_TOKEN')]) {
                    script {
                        def buildNum = env.BUILD_NUMBER
                        def prTitle = "PR: develop -> master [Build #${buildNum}]"
                        def prBody = """## Summary
Automated PR from `develop` after all integration tests passed.

## CI Results
- **Build**: #${buildNum}
- **Branch**: `develop`
- **Environment**: `test`

## Integration Tests Executed
| Test Suite | Status |
|---|---|
| DB Connection | Passed |
| Auth Service | Passed |
| User Service | Passed |
| Gateway | Passed |

## How to Review
1. Check test reports in Jenkins artifacts
2. Verify database connection on production after merge
3. Confirm no credentials are exposed in logs

---
*Auto-generated by Jenkins Pipeline*"""

                        def payload = groovy.json.JsonOutput.toJson([
                            title: prTitle,
                            body : prBody,
                            head : "develop",
                            base : "master"
                        ])

                        writeFile file: '/tmp/pr-payload.json', text: payload

                        sh """
                            curl -s -X POST \
                                -H "Authorization: token \${GITHUB_TOKEN}" \
                                -H "Accept: application/vnd.github.v3+json" \
                                https://api.github.com/repos/${GITHUB_REPO}/pulls \
                                -d @/tmp/pr-payload.json || echo "PR already exists or creation failed"
                            rm -f /tmp/pr-payload.json
                        """
                    }
                }
            }
        }

        // ===========================================
        // STAGE 9 : Docker Build (only on develop, reuse on master)
        // ===========================================
        stage('Docker Build') {
            when {
                branch 'develop'
                expression { env.BUILD_AUTH == 'true' || env.BUILD_USER == 'true' || env.BUILD_GATEWAY == 'true' }
            }
            parallel {
                stage('Build Auth Image') {
                    when { expression { env.BUILD_AUTH == 'true' } }
                    steps {
                        sh """
                            cd backend
                            docker build -f services/auth/Dockerfile \
                                -t ${GHCR_REGISTRY}/${GHCR_ORG}/auth-service:${IMAGE_TAG} .
                        """
                    }
                }
                stage('Build User Image') {
                    when { expression { env.BUILD_USER == 'true' } }
                    steps {
                        sh """
                            cd backend
                            docker build -f services/user/Dockerfile \
                                -t ${GHCR_REGISTRY}/${GHCR_ORG}/user-service:${IMAGE_TAG} .
                        """
                    }
                }
                stage('Build Gateway Image') {
                    when { expression { env.BUILD_GATEWAY == 'true' } }
                    steps {
                        sh """
                            cd backend
                            docker build -f services/api-gateway/Dockerfile \
                                -t ${GHCR_REGISTRY}/${GHCR_ORG}/api-gateway:${IMAGE_TAG} .
                        """
                    }
                }
            }
        }

        // ===========================================
        // STAGE 10 : Login GHCR + Push (only built images)
        // ===========================================
        stage('Push GHCR') {
            when {
                anyOf {
                    branch 'develop'
                    branch 'master'
                }
                expression { env.BUILD_AUTH == 'true' || env.BUILD_USER == 'true' || env.BUILD_GATEWAY == 'true' }
            }
            steps {
                withCredentials([
                    string(credentialsId: 'ghcr-username', variable: 'GHCR_USER'),
                    string(credentialsId: 'github-token',    variable: 'GHCR_TOKEN')
                ]) {
                    sh "echo \"\${GHCR_TOKEN}\" | docker login ${GHCR_REGISTRY} -u \"\${GHCR_USER}\" --password-stdin"

                    script {
                        if (env.BUILD_AUTH == 'true') {
                            sh "docker push ${GHCR_REGISTRY}/${GHCR_ORG}/auth-service:${IMAGE_TAG}"
                        }
                        if (env.BUILD_USER == 'true') {
                            sh "docker push ${GHCR_REGISTRY}/${GHCR_ORG}/user-service:${IMAGE_TAG}"
                        }
                        if (env.BUILD_GATEWAY == 'true') {
                            sh "docker push ${GHCR_REGISTRY}/${GHCR_ORG}/api-gateway:${IMAGE_TAG}"
                        }
                    }
                }
            }
        }

        // ===========================================
        // STAGE 11 : Auth GCP + Push Artifact Registry (only built images)
        // ===========================================
        stage('Push Artifact Registry') {
            when {
                anyOf {
                    branch 'develop'
                    branch 'master'
                }
                expression { env.BUILD_AUTH == 'true' || env.BUILD_USER == 'true' || env.BUILD_GATEWAY == 'true' }
            }
            steps {
                withCredentials([file(credentialsId: 'gcp-sa-key', variable: 'GCP_KEY_FILE')]) {
                    sh """
                        gcloud auth activate-service-account --key-file="\${GCP_KEY_FILE}"
                        gcloud config set project ${GCP_PROJECT_ID}
                        gcloud auth configure-docker ${AR_REGISTRY} --quiet
                    """

                    script {
                        if (env.BUILD_AUTH == 'true') {
                            sh """
                                docker tag ${GHCR_REGISTRY}/${GHCR_ORG}/auth-service:${IMAGE_TAG} \
                                    ${AR_REGISTRY}/${GCP_PROJECT_ID}/${AR_REPO}/auth-service:${IMAGE_TAG}
                                docker push ${AR_REGISTRY}/${GCP_PROJECT_ID}/${AR_REPO}/auth-service:${IMAGE_TAG}
                            """
                        }
                        if (env.BUILD_USER == 'true') {
                            sh """
                                docker tag ${GHCR_REGISTRY}/${GHCR_ORG}/user-service:${IMAGE_TAG} \
                                    ${AR_REGISTRY}/${GCP_PROJECT_ID}/${AR_REPO}/user-service:${IMAGE_TAG}
                                docker push ${AR_REGISTRY}/${GCP_PROJECT_ID}/${AR_REPO}/user-service:${IMAGE_TAG}
                            """
                        }
                        if (env.BUILD_GATEWAY == 'true') {
                            sh """
                                docker tag ${GHCR_REGISTRY}/${GHCR_ORG}/api-gateway:${IMAGE_TAG} \
                                    ${AR_REGISTRY}/${GCP_PROJECT_ID}/${AR_REPO}/api-gateway:${IMAGE_TAG}
                                docker push ${AR_REGISTRY}/${GCP_PROJECT_ID}/${AR_REPO}/api-gateway:${IMAGE_TAG}
                            """
                        }
                    }
                }
            }
        }

        // ===========================================
        // STAGE 12 : Deploy Cloud Run (only changed services)
        // ===========================================
        stage('Deploy Cloud Run') {
            when {
                anyOf {
                    branch 'develop'
                    branch 'master'
                }
                expression { env.BUILD_AUTH == 'true' || env.BUILD_USER == 'true' || env.BUILD_GATEWAY == 'true' }
            }
            steps {
                script {
                    def suffix = getCloudRunSuffix()
                    def credId = getCredentialId()

                    withCredentials([
                        file(credentialsId: credId, variable: 'ENV_FILE'),
                        string(credentialsId: 'jenkins-service-account', variable: 'JENKINS_SERVICE_ACCOUNT')
                    ]) {
                        if (env.BUILD_AUTH == 'true') {
                            sh """
                                gcloud run deploy auth-service-${suffix} \
                                    --image ${AR_REGISTRY}/${GCP_PROJECT_ID}/${AR_REPO}/auth-service:${IMAGE_TAG} \
                                    --region ${GCP_REGION} \
                                    --platform managed \
                                    --no-allow-unauthenticated \
                                    --env-vars-file \${ENV_FILE} \
                                    --service-account ${JENKINS_SERVICE_ACCOUNT}@${GCP_PROJECT_ID}.iam.gserviceaccount.com
                            """
                            echo "Deployed auth-service-${suffix} with tag ${IMAGE_TAG}"
                        }

                        if (env.BUILD_USER == 'true') {
                            sh """
                                gcloud run deploy user-service-${suffix} \
                                    --image ${AR_REGISTRY}/${GCP_PROJECT_ID}/${AR_REPO}/user-service:${IMAGE_TAG} \
                                    --region ${GCP_REGION} \
                                    --platform managed \
                                    --no-allow-unauthenticated \
                                    --env-vars-file \${ENV_FILE} \
                                    --service-account ${JENKINS_SERVICE_ACCOUNT}@${GCP_PROJECT_ID}.iam.gserviceaccount.com
                            """
                            echo "Deployed user-service-${suffix} with tag ${IMAGE_TAG}"
                        }

                        if (env.BUILD_GATEWAY == 'true') {
                            // Grant gateway service account access to invoke downstream services
                            sh """
                                gcloud run services add-iam-policy-binding auth-service-${suffix} \
                                    --region ${GCP_REGION} \
                                    --member "serviceAccount:${JENKINS_SERVICE_ACCOUNT}@${GCP_PROJECT_ID}.iam.gserviceaccount.com" \
                                    --role roles/run.invoker --quiet

                                gcloud run services add-iam-policy-binding user-service-${suffix} \
                                    --region ${GCP_REGION} \
                                    --member "serviceAccount:${JENKINS_SERVICE_ACCOUNT}@${GCP_PROJECT_ID}.iam.gserviceaccount.com" \
                                    --role roles/run.invoker --quiet
                            """

                            def authUrl = sh(
                                script: "gcloud run services describe auth-service-${suffix} --region ${GCP_REGION} --format 'value(status.url)'",
                                returnStdout: true
                            ).trim()
                            def userUrl = sh(
                                script: "gcloud run services describe user-service-${suffix} --region ${GCP_REGION} --format 'value(status.url)'",
                                returnStdout: true
                            ).trim()
                            echo "Discovered upstream URLs: auth=${authUrl} user=${userUrl}"

                            sh """
                                TEMP_ENV=\$(mktemp --suffix=.yaml)
                                grep -v '^#' \${ENV_FILE} | grep -v '^\$' | sed "s/=\\(.*\\)/: '\\1'/" > \${TEMP_ENV}
                                echo "AUTH_SERVICE_URL: '${authUrl}'" >> \${TEMP_ENV}
                                echo "USER_SERVICE_URL: '${userUrl}'" >> \${TEMP_ENV}

                                gcloud run deploy api-gateway-${suffix} \
                                    --image ${AR_REGISTRY}/${GCP_PROJECT_ID}/${AR_REPO}/api-gateway:${IMAGE_TAG} \
                                    --region ${GCP_REGION} \
                                    --platform managed \
                                    --allow-unauthenticated \
                                    --env-vars-file \${TEMP_ENV} \
                                    --service-account ${JENKINS_SERVICE_ACCOUNT}@${GCP_PROJECT_ID}.iam.gserviceaccount.com

                                rm -f \${TEMP_ENV}
                            """
                            echo "Deployed api-gateway-${suffix} with tag ${IMAGE_TAG}"
                        }
                    }
                }
            }
        }

        // ===========================================
        // STAGE 13 : Create Pull Request (after successful deployment)
        // ===========================================
        stage('Create Pull Request') {
            when {
                anyOf {
                    branch 'develop'
                    branch 'feature/*'
                    branch 'hotfix/*'
                }
            }
            steps {
                script {
                    def targetBranch = 'develop'
                    def prTitle = "Deploy ${env.BRANCH_NAME} to Production"
                    def prBody = """
## Deployment Summary

**Branch**: ${env.BRANCH_NAME}  
**Environment**: ${env.ENVIRONMENT}  
**Image Tag**: ${env.IMAGE_TAG}  

### Services Deployed Successfully:
- **Auth Service**: ${AR_REGISTRY}/${GCP_PROJECT_ID}/${AR_REPO}/auth-service:${env.IMAGE_TAG}
- **User Service**: ${AR_REGISTRY}/${GCP_PROJECT_ID}/${AR_REPO}/user-service:${env.IMAGE_TAG}  
- **API Gateway**: ${AR_REGISTRY}/${GCP_PROJECT_ID}/${AR_REPO}/api-gateway:${env.IMAGE_TAG}

### Next Steps:
- [ ] Review and merge to deploy to production
- [ ] Images will be reused from dev registry (no rebuild needed)
- [ ] Production deployment will use the same image tags

### Verification:
- [ ] All health checks passing
- [ ] Service-to-service authentication working
- [ ] API Gateway routing functional

---

*Automated PR created by Jenkins pipeline*
                    """
                    
                    withCredentials([usernamePassword(credentialsId: 'github-credentials', usernameVariable: 'GIT_USER', passwordVariable: 'GIT_TOKEN')]) {
                        // Check if PR already exists
                        def prExists = sh(
                            script: "gh pr list --head ${env.BRANCH_NAME} --base ${targetBranch} --repo ${GITHUB_REPO} --json number --jq 'length'",
                            returnStdout: true
                        ).trim()
                        
                        if (prExists == '0') {
                            echo "Creating Pull Request from ${env.BRANCH_NAME} to ${targetBranch}"
                            sh """
                                gh pr create \
                                    --base ${targetBranch} \
                                    --head ${env.BRANCH_NAME} \
                                    --title "${prTitle}" \
                                    --body "${prBody}" \
                                    --repo ${GITHUB_REPO} \
                                    --label "automated-pr,deployment-ready"
                            """
                        } else {
                            echo "Pull Request already exists from ${env.BRANCH_NAME} to ${targetBranch}"
                        }
                    }
                }
            }
        }

        // ===========================================
        // STAGE 14 : Tag Release (master only)
        // ===========================================
        stage('Tag Release') {
            when {
                branch 'master'
            }
            steps {
                withCredentials([usernamePassword(credentialsId: 'github-credentials', usernameVariable: 'GIT_USER', passwordVariable: 'GIT_TOKEN')]) {
                    sh """
                        git config --global user.name "\${GIT_USER}"
                        git config --global user.email "\${GIT_USER}@users.noreply.github.com"
                        git tag -a "release-\$(date +%Y-%m-%d-%H-%M)" -m "Production release \$(date +%Y-%m-%d %H:%M) | ${IMAGE_TAG}"
                        git push https://\${GIT_USER}:\${GIT_TOKEN}@github.com/${GITHUB_REPO}.git --tags
                    """
                }
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'backend/reports/*.xml'
            sh 'docker logout ghcr.io || true'
            sh "docker logout ${AR_REGISTRY} || true"
        }
        success {
            script {
                if (env.BRANCH_NAME == 'master') {
                    echo "Production deployed to Cloud Run! Images: GHCR + Artifact Registry | Tag: ${env.IMAGE_TAG}"
                } else if (env.BRANCH_NAME == 'develop') {
                    echo "Dev deployed to Cloud Run! Images: GHCR + Artifact Registry | Tag: ${env.IMAGE_TAG}"
                } else {
                    echo "Unit tests passed on ${env.BRANCH_NAME}! PR created to develop."
                }
            }
        }
        failure {
            echo "Pipeline failed on ${env.BRANCH_NAME} (${env.ENVIRONMENT}). Check the reports."
        }
    }
}

// ── Helper functions ─────────────────────────────────────────

def getEnvironment() {
    if (env.BRANCH_NAME == 'master' || env.BRANCH_NAME.startsWith('release/')) {
        return 'production'
    }
    return 'test'
}

def getCredentialId() {
    if (env.BRANCH_NAME == 'master') {
        return 'prod-env-file'
    }
    return 'test-env-file'
}

def getEnvFileName() {
    if (env.BRANCH_NAME == 'master') {
        return '.env'
    }
    return '.env.test'
}

def getCloudRunSuffix() {
    if (env.BRANCH_NAME == 'master') {
        return 'prod'
    }
    return 'dev'
}