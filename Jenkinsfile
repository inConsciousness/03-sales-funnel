pipeline {
    agent any
    
    environment {
        AWS_REGION = 'us-east-1'
        LAMBDA_FUNCTION_NAME = 'sales-funnel-api'
        S3_BUCKET = "${S3_BUCKET}"
        DOCKER_IMAGE = 'sales-funnel-api'
    }
    
    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }
        
        stage('Install Dependencies') {
            steps {
                sh 'pip install -r requirements.txt'
                sh 'pip install pytest pytest-cov'
            }
        }
        
        stage('Run Tests') {
            steps {
                sh 'pytest tests/ -v --cov=src --cov-report=html --cov-report=term'
            }
            post {
                always {
                    publishHTML([
                        allowMissing: false,
                        alwaysLinkToLastBuild: true,
                        keepAll: true,
                        reportDir: 'htmlcov',
                        reportFiles: 'index.html',
                        reportName: 'Coverage Report'
                    ])
                }
            }
        }
        
        stage('Code Quality') {
            steps {
                sh 'pip install flake8 black'
                sh 'flake8 src/ --max-line-length=100 --exclude=__pycache__'
                sh 'black --check src/'
            }
        }
        
        stage('Security Scan') {
            steps {
                sh 'pip install bandit'
                sh 'bandit -r src/ -f json -o bandit-report.json || true'
            }
            post {
                always {
                    publishJSON([
                        file: 'bandit-report.json',
                        reportName: 'Security Scan Report'
                    ])
                }
            }
        }
        
        stage('Build Docker Image') {
            steps {
                script {
                    docker.build("${DOCKER_IMAGE}:${BUILD_NUMBER}")
                    docker.build("${DOCKER_IMAGE}:latest")
                }
            }
        }
        
        stage('Run ETL Pipeline') {
            steps {
                sh 'python etl/pipeline.py'
            }
        }
        
        stage('Train Model') {
            steps {
                sh 'python training/train_xgb.py --data s3://${S3_BUCKET}/data/training/ --max_depth 6 --n_estimators 400'
            }
        }
        
        stage('Package Lambda') {
            steps {
                sh 'bash deploy/package_lambda.sh'
            }
        }
        
        stage('Deploy to Staging') {
            when {
                branch 'develop'
            }
            steps {
                script {
                    // Deploy to staging environment
                    sh '''
                        aws lambda update-function-code \
                            --function-name ${LAMBDA_FUNCTION_NAME}-staging \
                            --zip-file fileb://build/lambda.zip
                        
                        aws lambda update-function-configuration \
                            --function-name ${LAMBDA_FUNCTION_NAME}-staging \
                            --environment Variables="{S3_BUCKET=${S3_BUCKET},ENVIRONMENT=staging}"
                    '''
                }
            }
        }
        
        stage('Integration Tests') {
            when {
                branch 'develop'
            }
            steps {
                sh 'python tests/test_integration.py'
            }
        }
        
        stage('Deploy to Production') {
            when {
                branch 'main'
            }
            steps {
                script {
                    // Deploy to production environment
                    sh '''
                        aws lambda update-function-code \
                            --function-name ${LAMBDA_FUNCTION_NAME} \
                            --zip-file fileb://build/lambda.zip
                        
                        aws lambda update-function-configuration \
                            --function-name ${LAMBDA_FUNCTION_NAME} \
                            --environment Variables="{S3_BUCKET=${S3_BUCKET},ENVIRONMENT=production}"
                    '''
                }
            }
        }
        
        stage('Health Check') {
            when {
                branch 'main'
            }
            steps {
                script {
                    // Wait for deployment to complete
                    sleep 30
                    
                    // Run health checks
                    sh '''
                        curl -f https://api.example.com/health || exit 1
                        curl -f https://api.example.com/metrics || exit 1
                    '''
                }
            }
        }
    }
    
    post {
        always {
            // Cleanup
            sh 'rm -rf build/'
            sh 'docker system prune -f'
        }
        
        success {
            script {
                if (env.BRANCH_NAME == 'main') {
                    // Send success notification
                    emailext (
                        subject: "Sales Funnel API Deployment Successful - Build ${BUILD_NUMBER}",
                        body: "Deployment completed successfully for build ${BUILD_NUMBER}",
                        to: "${env.NOTIFICATION_EMAIL}"
                    )
                }
            }
        }
        
        failure {
            script {
                // Send failure notification
                emailext (
                    subject: "Sales Funnel API Deployment Failed - Build ${BUILD_NUMBER}",
                    body: "Deployment failed for build ${BUILD_NUMBER}. Check Jenkins logs for details.",
                    to: "${env.NOTIFICATION_EMAIL}"
                )
            }
        }
    }
}
