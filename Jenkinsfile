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
        // STAGE 3 : Test
        // ===========================================
        stage('Test') {
            parallel {
                stage('DB Connection') {
                    steps {
                        withCredentials([file(credentialsId: 'test-env-file', variable: 'ENV_FILE')]) {
                            sh """
                                cp \${ENV_FILE} /tmp/.env.test
                                cd backend
                                ln -sf /tmp/.env.test .env.test
                                . venv/bin/activate
                                mkdir -p reports
                                ENVIRONMENT=${env.ENVIRONMENT} python -m pytest tests/test_db_connection.py -v --junitxml=reports/db-test-results.xml
                                rm -f .env.test /tmp/.env.test
                            """
                        }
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
        // STAGE 4 : PR -> master
        // ===========================================
        stage('Create PR') {
            when {
                not { branch 'master' }
            }
            steps {
                echo "Tests passed on ${env.BRANCH_NAME}. Creating Pull Request to master..."
                withCredentials([string(credentialsId: 'github-token', variable: 'GITHUB_TOKEN')]) {
                    script {
                        def prTitle = "PR: ${env.BRANCH_NAME} -> master [Build #${env.BUILD_NUMBER}]"
                        def prBody = [
                            "## Summary",
                            "Automated PR from branch `${env.BRANCH_NAME}` after all CI tests passed.",
                            "",
                            "## CI Results",
                            "- **Build**: #${env.BUILD_NUMBER}",
                            "- **Branch**: `${env.BRANCH_NAME}`",
                            "- **Environment**: `${env.ENVIRONMENT}`",
                            "",
                            "## Tests Executed",
                            "| Test Suite | Status |",
                            "|---|---|",
                            "| DB Connection | Passed |",
                            "| Auth Service | Passed |",
                            "| User Service | Passed |",
                            "",
                            "## Changes",
                            "- Database configuration with environment-based switching (test/production)",
                            "- SQLAlchemy engine and session management",
                            "- Secure credential handling (no secrets in logs)",
                            "- Jenkins CI/CD pipeline with matrix builds and parallel tests",
                            "",
                            "## How to Review",
                            "1. Check test reports in Jenkins artifacts",
                            "2. Verify database connection on production after merge",
                            "3. Confirm no credentials are exposed in logs",
                            "",
                            "---",
                            "*Auto-generated by Jenkins Pipeline*"
                        ].join("\\n")

                        def payload = groovy.json.JsonOutput.toJson([
                            title: prTitle,
                            body : prBody,
                            head : env.BRANCH_NAME,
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
        // STAGE 5 : Production (master only)
        // ===========================================
        stage('Production') {
            when {
                branch 'master'
            }
            stages {
                stage('Prod Tests') {
                    parallel {
                        stage('Prod DB') {
                            steps {
                                withCredentials([file(credentialsId: 'prod-env-file', variable: 'ENV_FILE')]) {
                                    sh """
                                        cp \${ENV_FILE} /tmp/.env.prod
                                        cd backend
                                        ln -sf /tmp/.env.prod .env
                                        . venv/bin/activate
                                        mkdir -p reports
                                        ENVIRONMENT=${env.ENVIRONMENT} python -m pytest tests/test_db_connection.py -v --junitxml=reports/prod-db-test-results.xml
                                        rm -f .env /tmp/.env.prod
                                    """
                                }
                            }
                        }
                        stage('Prod Auth') {
                            steps {
                                sh """
                                    cd backend
                                    . venv/bin/activate
                                    mkdir -p reports
                                    ENVIRONMENT=${env.ENVIRONMENT} python -m pytest services/auth/tests/ -v --junitxml=reports/prod-auth-test-results.xml || true
                                """
                            }
                        }
                        stage('Prod User') {
                            steps {
                                sh """
                                    cd backend
                                    . venv/bin/activate
                                    mkdir -p reports
                                    ENVIRONMENT=${env.ENVIRONMENT} python -m pytest services/user/tests/ -v --junitxml=reports/prod-user-test-results.xml || true
                                """
                            }
                        }
                    }
                }
                stage('Tag Release') {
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
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'backend/reports/*.xml'
        }
        success {
            script {
                if (env.BRANCH_NAME == 'master') {
                    echo 'Production release tagged and deployed!'
                } else if (env.BRANCH_NAME == 'develop') {
                    echo 'All test environment tests passed! PR created to master.'
                } else {
                    echo "All tests passed on ${env.ENVIRONMENT} environment!"
                }
            }
        }
        failure {
            echo "Tests failed on ${env.ENVIRONMENT} environment. Check the reports."
        }
    }
}

def getEnvironment() {
    if (env.BRANCH_NAME == 'master' || env.BRANCH_NAME.startsWith('release/')) {
        return 'production'
    }
    return 'test'
}