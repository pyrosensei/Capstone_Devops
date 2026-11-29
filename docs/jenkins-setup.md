# Jenkins

Build the local controller image with `docker build -f jenkins/Dockerfile -t modelwatch-jenkins:local .`. Use a fresh authenticated controller on loopback and a Linux Docker-capable agent. A mounted Docker socket gives the agent control of that Docker host and is for the local lab only.

Create a Pipeline-from-SCM job for this repository and the SignalTrace branch. A first build registers the Jenkinsfile’s SCM polling trigger. To prove automatic execution, push a distinct commit to the monitored branch and verify that a new build reports an SCM-triggered cause, checks out that SHA, and succeeds. Polling can combine closely spaced pushes.

Set up the SonarQube server connection and scanner for the analysis stage. Use Jenkins username/password credential `modelwatch-registry` for registry authentication and set the registry image parameter. Set the deploy parameter only against the isolated lab context with a matching published image. The job archives JUnit and coverage. Scanner or deployment evidence requires their actual stages to execute.
