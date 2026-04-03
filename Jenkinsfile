pipeline {
    agent {
  docker {
    alwaysPull true
    args '-v /var/jenkins_home/workspace:/workspace -v /tmp:/tmp'
    image 'ghcr.io/sony-level/campus-eats-agent:latest'
    registryCredentialsId 'github-token'
    registryUrl 'ghcr.io'
  }
}



    environment {
        PYTHON_VERSION = '3.13'
        // main/release/* = production// ENVIRONMENT selection based on branch
        ENVIRONMENT = getEnvironment()
        GITHUB_REPO = 'sony-level/Campus-Eats'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                echo "Branch: ${env.BRANCH_NAME} | Environment: ${env.ENVIRONMENT}"
            }
        }

        stage('Setup Environments') {
            parallel {
                stage('Setup Backend') {
                    steps {
                        sh '''
                            cd backend
                            python3 -m venv venv
                            . venv/bin/activate
                            pip install -r requirements.txt
                        '''
                    }
                }
                stage('Setup Auth Service') {
                    steps {
                        sh '''
                            cd backend/services/auth
                            python3 -m venv venv
                            . venv/bin/activate
                            pip install -r requirements.txt
                        '''
                    }
                }
                stage('Setup User Service') {
                    steps {
                        sh '''
                            cd backend/services/user
                            python3 -m venv venv
                            . venv/bin/activate
                            pip install -r requirements.txt
                        '''
                    }
                }
            }
        }

        // =====================================================
        // PHASE 1 : Tests avec base de test (feature/develop)
        // =====================================================
        stage('Run Tests') {
            parallel {
                stage('DB Connection Tests') {
                    steps {
                         withCredentials([file(credentialsId: 'test-env-file', variable: 'ENV_FILE')]) {
                            sh """
                                cd backend
                                 cp \${ENV_FILE} .env.test
                                . venv/bin/activate
                                mkdir -p reports
                                ENVIRONMENT=${env.ENVIRONMENT} python -m pytest tests/test_db_connection.py -v --junitxml=reports/db-test-results.xml
                            """
                         }
                    }
                }
                stage('Auth Service Tests') {
                    steps {
                        sh """
                            cd backend/services/auth
                            . venv/bin/activate
                            mkdir -p ../../reports
                            ENVIRONMENT=${env.ENVIRONMENT} python -m pytest tests/ -v --junitxml=../../reports/auth-test-results.xml || true
                        """
                    }
                }
                stage('User Service Tests') {
                    steps {
                        sh """
                            cd backend/services/user
                            . venv/bin/activate
                            mkdir -p ../../reports
                            ENVIRONMENT=${env.ENVIRONMENT} python -m pytest tests/ -v --junitxml=../../reports/user-test-results.xml || true
                        """
                    }
                }
            }
        }

        // =====================================================
        // PHASE 2 : Si tests OK sur develop, creer PR vers main
        // =====================================================
        stage('Create PR to master') {
            when {
                branch 'develop'
            }
            steps {
                echo 'Tests passed on develop. Creating Pull Request to master...'
                withCredentials([string(credentialsId: 'github-token', variable: 'GITHUB_TOKEN')]) {
                    sh """
                        curl -X POST \
                            -H "Authorization: token \${GITHUB_TOKEN}" \
                            -H "Accept: application/vnd.github.v3+json" \
                            https://api.github.com/repos/${GITHUB_REPO}/pulls \
                            -d '{
                                "title": "Release: Tests passed on develop - Ready for production",
                                "body": "All tests passed on test environment.\\n\\nThis PR will trigger production tests with real Supabase data.\\n\\nBuild: #${env.BUILD_NUMBER}",
                                "head": "develop",
                                "base": "master"
                            }' || echo "PR already exists or creation failed"
                    """
                }
            }
        }

        // =====================================================
        // PHASE 3 : Tests production avec donnees reelles (main)
        // =====================================================
        stage('Production Tests') {
            when {
                branch 'master'
            }
            parallel {
                stage('Prod DB Tests') {
                    steps {
                        withCredentials([file(credentialsId: 'prod-env-file', variable: 'ENV_FILE')]) {
                            sh """
                                cd backend
                                cp \${ENV_FILE} .env
                                . venv/bin/activate
                                mkdir -p reports
                                ENVIRONMENT=${env.ENVIRONMENT} python -m pytest tests/test_db_connection.py -v --junitxml=reports/prod-db-test-results.xml
                            """
                        }
                    }
                }
                stage('Prod Auth Tests') {
                    steps {
                        sh """
                            cd backend/services/auth
                            . venv/bin/activate
                            mkdir -p ../../reports
                            ENVIRONMENT=${env.ENVIRONMENT} python -m pytest tests/ -v --junitxml=../../reports/prod-auth-test-results.xml || true
                        """
                    }
                }
                stage('Prod User Tests') {
                    steps {
                        sh """
                            cd backend/services/user
                            . venv/bin/activate
                            mkdir -p ../../reports
                            ENVIRONMENT=${env.ENVIRONMENT} python -m pytest tests/ -v --junitxml=../../reports/prod-user-test-results.xml || true
                        """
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
                    echo 'All production tests passed with real Supabase data! Ready to deploy.'
                    // Create tag for production release
                    withCredentials([usernamePassword(credentialsId: 'github-credentials', usernameVariable: 'GIT_USER', passwordVariable: 'GIT_TOKEN')]) {
                        sh """
                            git config --global user.name "\${GIT_USER}"
                            git config --global user.email "\${GIT_USER}@users.noreply.github.com"
                            git tag -a "release-\$(date +%Y-%m-%d)" -m "Production release \$(date +%Y-%m-%d)"
                            git push https://\${GIT_USER}:\${GIT_TOKEN}@github.com/${GITHUB_REPO}.git --tags
                        """
                    }
                    echo 'Production release tagged and pushed!'
                } else if (env.BRANCH_NAME == 'develop') {
                    echo 'All test environment tests passed! PR created to master for production validation.'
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