pipeline {
  agent any
  triggers { pollSCM('* * * * *') }
  options { skipDefaultCheckout(); timestamps(); disableConcurrentBuilds() }
  parameters {
    string(name: 'REGISTRY_IMAGE', defaultValue: '', description: 'Optional qualified image name')
    string(name: 'REGISTRY_URL', defaultValue: 'https://ghcr.io', description: 'Registry login URL')
    booleanParam(name: 'DEPLOY', defaultValue: false, description: 'Deploy the published tag to the ModelWatch namespace')
    booleanParam(name: 'SCAN_IMAGE', defaultValue: true, description: 'Run Trivy on the image')
  }
  stages {
    stage('Checkout') { steps { checkout scm } }
    stage('Install') {
      steps {
        sh '''python3 -m venv .venv
          .venv/bin/pip install -r requirements.lock -r requirements-dev.txt
        '''
      }
    }
    stage('Quality and coverage') {
      steps {
        sh '''.venv/bin/ruff check modelwatch tests scripts/smoke.py scripts/browser_demo.py
          .venv/bin/python -m pytest --cov=modelwatch --cov-report=xml --junitxml=junit.xml
        '''
      }
      post { always { junit allowEmptyResults: true, testResults: 'junit.xml' } }
    }
    stage('SonarQube') {
      when { expression { env.SONAR_HOST_URL?.trim() } }
      steps {
        withSonarQubeEnv('SonarQube') {
          sh 'sonar-scanner'
        }
      }
    }
    stage('Build and smoke') {
      steps {
        sh '''set -eu
          docker build --build-arg APP_REVISION="$(git rev-parse HEAD)" -t "modelwatch:jenkins-$BUILD_NUMBER" .
          name="modelwatch-jenkins-$BUILD_NUMBER"
          docker run -d --name "$name" "modelwatch:jenkins-$BUILD_NUMBER"
          smoke_deps=$(mktemp -d)
          trap 'docker rm -f "$name" >/dev/null; rm -rf "$smoke_deps"' EXIT
          docker cp scripts/smoke.py "$name:/tmp/smoke.py"
          for i in $(seq 1 30); do
            if docker exec "$name" python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready')"; then break; fi
            sleep 2
          done
          .venv/bin/pip install --quiet --target "$smoke_deps" httpx
          chmod 755 "$smoke_deps"
          docker cp "$smoke_deps" "$name:/tmp/smoke-deps"
          docker exec -e PYTHONPATH=/tmp/smoke-deps "$name" python /tmp/smoke.py --base-url http://127.0.0.1:8000
        '''
      }
    }
    stage('Image scan') {
      when { expression { params.SCAN_IMAGE != false } }
      steps {
        sh '''docker image save "modelwatch:jenkins-$BUILD_NUMBER" -o /tmp/"modelwatch-$BUILD_NUMBER.tar"
          trap 'rm -f /tmp/"modelwatch-$BUILD_NUMBER.tar"' EXIT
          docker run --rm -i -v modelwatch-trivy-cache:/root/.cache/trivy --entrypoint /bin/sh aquasec/trivy:0.69.3 -c 'cat > /tmp/image.tar; trivy image --input /tmp/image.tar --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1' < /tmp/"modelwatch-$BUILD_NUMBER.tar"
        '''
      }
    }
    stage('Publish image') {
      when { expression { params.REGISTRY_IMAGE?.trim() } }
      steps {
        withCredentials([usernamePassword(credentialsId: 'modelwatch-registry', usernameVariable: 'REG_USER', passwordVariable: 'REG_PASS')]) {
          sh '''set +x
            cfg=$(mktemp -d)
            export DOCKER_CONFIG="$cfg"
            trap 'rm -rf "$cfg"' EXIT
            printf '%s' "$REG_PASS" | docker login "$REGISTRY_URL" -u "$REG_USER" --password-stdin
            tag=$(git rev-parse HEAD)
            docker tag "modelwatch:jenkins-$BUILD_NUMBER" "$REGISTRY_IMAGE:$tag"
            docker push "$REGISTRY_IMAGE:$tag"
          '''
        }
      }
    }
    stage('Deploy to Kubernetes') {
      when { expression { params.DEPLOY } }
      steps {
        sh '''set -eu
          test -n "${REGISTRY_IMAGE:-}"
          tag=$(git rev-parse HEAD)
          kubectl -n modelwatch set image deploy/modelwatch api="$REGISTRY_IMAGE:$tag"
          kubectl -n modelwatch rollout status deploy/modelwatch --timeout=120s
        '''
      }
    }
  }
  post { always { archiveArtifacts artifacts: 'coverage.xml,junit.xml', allowEmptyArchive: true } }
}
