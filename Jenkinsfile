pipeline {
    agent any

    options {
        // Dos builds a la vez chocarían en el puerto publicado (API_PORT) y en el proyecto de Compose
        disableConcurrentBuilds()
        timeout(time: 15, unit: 'MINUTES')
        timestamps()
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }

    // Disparo automático con cada push a GitHub:
    // Poll SCM, Jenkins revisa el repositorio cada 2 minutos (funciona en local)
    triggers {
        pollSCM('H/2 * * * *')
    }

    environment {
        COMPOSE_PROJECT_NAME = 'notas-ci'
        API_PORT             = '5100'
        POSTGRES_DB          = 'notes_db'

        // Las dos imágenes (notas-api y notas-db) se etiquetan con el número de build de Jenkins
        IMAGE_TAG            = "${BUILD_NUMBER}"

        // Credencial guardada en Jenkins (id: postgres-credentials).
        // Jenkins crea POSTGRES_CREDS_USR y POSTGRES_CREDS_PSW; ci.sh las lee desde el shell,
        // sin interpolación de Groovy, para no exponer el secreto.
        POSTGRES_CREDS       = credentials('postgres-credentials')
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh 'git log -1 --oneline'
            }
        }

        stage('Build') {
            steps {
                // Construye notas-api (app/Dockerfile) y notas-db (db/Dockerfile) con la etiqueta IMAGE_TAG
                sh 'sh ci.sh build'
            }
        }

        stage('Test') {
            steps {
                // Levanta los contenedores y ejecuta tests/smoke_test.py dentro de api
                sh 'sh ci.sh test'
            }
        }
    }

    post {
        success {
            echo "Pipeline correcto: imágenes notas-api:${IMAGE_TAG} y notas-db:${IMAGE_TAG} construidas y API <-> base de datos funcionando."
        }
        failure {
            echo 'El pipeline falló. Logs de los contenedores:'
            sh 'sh ci.sh logs'
        }
        cleanup {
            // Se ejecuta siempre y al final (después de mostrar los logs)
            sh 'sh ci.sh clean'
            cleanWs()
        }
    }
}
