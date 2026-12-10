pipeline {
    agent any

    parameters {
        choice(name: 'MODE', choices: ['ok', 'no_reply'], description: 'Firmware response mode')
    }

    options {
        skipDefaultCheckout(true)
        timeout(time: 15, unit: 'MINUTES')
    }

    stages {
        stage('Checkout') {
            steps {
                deleteDir()
                checkout scm
            }
        }

        stage('Build ELF') {
            steps {
                sh 'make build MODE="$MODE"'
            }
        }

        stage('UART Test') {
            steps {
                sh 'make test MODE="$MODE"'
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: 'build/**/*.elf,build/**/*.map,build/**/*.log,build/**/junit.xml', allowEmptyArchive: true
            junit testResults: 'build/**/junit.xml', allowEmptyResults: true
        }
    }
}
