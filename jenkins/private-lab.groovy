// First startup of a dedicated lab controller. Existing jobs and users are preserved.
import hudson.plugins.git.BranchSpec
import hudson.plugins.git.GitSCM
import hudson.plugins.git.UserRemoteConfig
import hudson.security.FullControlOnceLoggedInAuthorizationStrategy
import hudson.security.HudsonPrivateSecurityRealm
import jenkins.model.Jenkins
import org.jenkinsci.plugins.workflow.cps.CpsScmFlowDefinition
import org.jenkinsci.plugins.workflow.job.WorkflowJob

def controller = Jenkins.get()
def passwordFile = new File('/run/secrets/signaltrace-jenkins-password')
if (!controller.isUseSecurity()) {
    if (!passwordFile.isFile() || passwordFile.text.trim().size() < 24) {
        throw new IllegalStateException('A lab password file of at least 24 characters is required')
    }
    def users = new HudsonPrivateSecurityRealm(false)
    users.createAccount('lab-operator', passwordFile.text.trim())
    controller.setSecurityRealm(users)
    def access = new FullControlOnceLoggedInAuthorizationStrategy()
    access.setAllowAnonymousRead(false)
    controller.setAuthorizationStrategy(access)
    controller.save()
}
if (!controller.getItem('signaltrace-ci')) {
    def source = System.getenv('SIGNALTRACE_JENKINS_REPO') ?: 'https://github.com/pyrosensei/Capstone_Devops.git'
    def repo = new UserRemoteConfig(source, null, null, null)
    def scm = new GitSCM([repo], [new BranchSpec('*/feat/modelwatch')], false, [], null, null, [])
    def job = controller.createProject(WorkflowJob, 'signaltrace-ci')
    job.setDefinition(new CpsScmFlowDefinition(scm, 'Jenkinsfile'))
    job.save()
}
