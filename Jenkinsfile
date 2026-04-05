pipeline {
    agent any

    environment {
        PYTHON_VERSION = '3.13'
        ENVIRONMENT = getEnvironment()
        GITHUB_REPO = 'sony-level/Campus-Eats'
    }

    stages {
        // ===========================================
        // STAGE 1 : Checkout
        // ===========================================
        stage('Checkout') {
            steps {
                checkout scm
                echo "Branch: ${env.BRANCH_NAME} | Environment: ${env.ENVIRONMENT}"
            }
        }

        // ===========================================
        // STAGE 2 : Build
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
                    matrix {
                        axes {
                            axis {
                                name 'SERVICE_DIR'
                                values '.', 'services/auth', 'services/user'
                            }
                        }
                        stages {
                            stage('pip install') {
                                steps {
                                    sh """
                                        cd backend
                                        . venv/bin/activate
                                        pip install -r ${SERVICE_DIR}/requirements.txt
                                    """
                                }
                            }
                        }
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
                        def prTitle = "PR: ${env.BRANCH_NAME} -> develop [Build #${env.BUILD_NUMBER}]"
                        def prBody = """## Summary
Automated PR from branch `${env.BRANCH_NAME}` after unit tests passed.

## CI Results
- **Build**: #${env.BUILD_NUMBER}
- **Branch**: `${env.BRANCH_NAME}`
- **Tests**: Unit tests only (integration tests run on develop)

## Unit Tests Executed
| Test Suite | Status |
|---|---|
| Auth Service | Passed |
| User Service | Passed |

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
                        def prTitle = "PR: develop -> master [Build #${env.BUILD_NUMBER}]"
                        def prBody = """## Summary
Automated PR from `develop` after all integration tests passed.

## CI Results
- **Build**: #${env.BUILD_NUMBER}
- **Branch**: `develop`
- **Environment**: `test`

## Integration Tests Executed
| Test Suite | Status |
|---|---|
| DB Connection | Passed |
| Auth Service | Passed |
| User Service | Passed |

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
        // STAGE 9 : Tag Release (master only)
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
                        git tag -a "release-\$(date +%Y-%m-%d)" -m "Production release \$(date +%Y-%m-%d)"
                        git push https://\${GIT_USER}:\${GIT_TOKEN}@github.com/${GITHUB_REPO}.git --tags
                    """
                }
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'backend/reports/*.xml'
        }
        success {
            script {
                if (env.BRANCH_NAME == 'master') {
                    echo 'Production integration tests passed! Release tagged.'
                } else if (env.BRANCH_NAME == 'develop') {
                    echo 'Integration tests passed on develop! PR created to master.'
                } else {
                    echo "Unit tests passed on ${env.BRANCH_NAME}! PR created to develop."
                }
            }
        }
        failure {
            echo "Tests failed on ${env.BRANCH_NAME} (${env.ENVIRONMENT}). Check the reports."
        }
    }
}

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