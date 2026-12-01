// Delivery pipeline (Guide 8.2). A stage never reports success for something that did not run.
// Start Jenkins with scripts/jenkins_up.sh.
pipeline {
  agent any
  options { timestamps(); disableConcurrentBuilds(); timeout(time: 300, unit: 'MINUTES') }  // above the evaluation Job's own 4 hours
  triggers {
    pollSCM('H/2 * * * *')   // webhooks cannot reach a laptop
    cron('35 16 * * *')      // DEMONSTRATION BRANCH ONLY (P08.02): the nightly timer, set to fire today; dev keeps H 2
  }
  parameters {
    booleanParam(name: 'FAIL_SMOKE', defaultValue: false,
                 description: 'Deliberately fail the smoke test after deployment, to show the rollback.')
  }
  environment {
    NAMESPACE = 'idea-validator'
    // The local registry started by jenkins_up.sh. For ghcr.io, set REGISTRY and add the 'registry' credential.
    REGISTRY  = "${env.REGISTRY_OVERRIDE ?: 'localhost:5001'}"
  }
  stages {
    stage('Checkout') {
      steps {
        checkout scm
        script { env.TAG = env.GIT_COMMIT.take(7) }
      }
    }
    stage('Prerequisites') {
      steps {
        script {
          env.DEPLOYABLE = sh(returnStatus: true, script: './scripts/ci/deployable.sh') == 0 ? 'true' : 'false'
          if (env.DEPLOYABLE != 'true') {
            currentBuild.result = 'NOT_BUILT'
            echo 'No module images exist yet: delivery stages are unavailable. Nothing is built or deployed.'
          }
        }
      }
    }
    stage('Build') {
      when { environment name: 'DEPLOYABLE', value: 'true' }
      steps { sh './scripts/ci/build_images.sh "$REGISTRY" "$TAG"' }
    }
    stage('Push') {
      when { environment name: 'DEPLOYABLE', value: 'true' }
      steps {
        script {
          if (env.REGISTRY.startsWith('ghcr.io/')) {
            withCredentials([usernamePassword(credentialsId: 'registry', usernameVariable: 'REG_USER', passwordVariable: 'REG_TOKEN')]) {
              sh 'echo "$REG_TOKEN" | docker login ghcr.io -u "$REG_USER" --password-stdin'
              sh './scripts/ci/push_images.sh "$REGISTRY" "$TAG"'
            }
          } else {
            sh './scripts/ci/push_images.sh "$REGISTRY" "$TAG"'
          }
        }
      }
    }
    stage('Deploy') {
      when { environment name: 'DEPLOYABLE', value: 'true' }
      steps {
        withCredentials([file(credentialsId: 'kubeconfig-test', variable: 'KUBECONFIG')]) {
          script { env.DEPLOY_STARTED = 'true' }
          sh './scripts/ci/deploy.sh "$REGISTRY" "$TAG" "$NAMESPACE"'
        }
      }
    }
    stage('Smoke test') {
      when { environment name: 'DEPLOYABLE', value: 'true' }
      steps {
        withCredentials([file(credentialsId: 'kubeconfig-test', variable: 'KUBECONFIG')]) {
          // the cluster is named like the namespace; a deliberate failure expects a text the app never sends
          sh '''if [ "$FAIL_SMOKE" = true ]; then export SMOKE_EXPECT="deliberate failure"; fi
                ./scripts/smoke_test.sh "$NAMESPACE"'''
        }
      }
    }
    stage('Nightly evaluation') {
      when {
        allOf { triggeredBy 'TimerTrigger'; environment name: 'DEPLOYABLE', value: 'true' }
      }
      steps {
        withCredentials([file(credentialsId: 'kubeconfig-test', variable: 'KUBECONFIG')]) {
          // the Job exits 1 on a failed check or a result below the baseline, which fails this build
          sh '''set -eu
                kubectl -n "$NAMESPACE" create configmap eval-labels --from-file=labels.jsonl=eval/verdict/labels.jsonl \
                  --dry-run=client -o yaml | kubectl apply -f -
                job="evaluation-$BUILD_NUMBER"
                kubectl -n "$NAMESPACE" create job "$job" --from=cronjob/evaluation
                done_types='{.status.conditions[?(@.status=="True")].type}'
                until state=$(kubectl -n "$NAMESPACE" get job "$job" -o jsonpath="$done_types") &&
                      echo "$state" | grep -Eq 'Complete|Failed'; do sleep 20; done
                kubectl -n "$NAMESPACE" logs "job/$job" --tail=-1
                echo "$state" | grep -q Complete'''
        }
      }
    }
  }
  post {
    failure {
      script {
        if (env.DEPLOY_STARTED == 'true') {
          // failed during deployment, smoke test or evaluation: block promotion and undo this run's changes
          withCredentials([file(credentialsId: 'kubeconfig-test', variable: 'KUBECONFIG')]) {
            sh './scripts/ci/rollback.sh "$NAMESPACE"'
          }
          echo 'Checks failed after deployment started; changes of this run were rolled back. Nothing promoted.'
        } else {
          echo 'Pipeline failed before deployment; nothing was deployed.'
        }
      }
    }
  }
}
