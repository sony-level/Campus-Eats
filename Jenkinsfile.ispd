pipeline {
    agent any
    
    environment {
        PYTHON_VERSION = '3.13'
        ENVIRONMENT = 'test'
    }
    
    stages {
        stage('Checkout') {
            steps {
                checkout scm
                echo "Branch: ${env.BRANCH_NAME} | Environment: ${env.ENVIRONMENT}"
            }
        }
        
        stage('Simple Test') {
            steps {
                echo 'Running simple test without credentials...'
                sh '''
                    cd backend
                    python3 --version
                    ls -la
                '''
            }
        }
    }
    
    post {
        always {
            echo 'Pipeline completed'
        }
    }
}
