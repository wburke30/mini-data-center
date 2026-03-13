# Node Agent API Specification

Supervisor communicates with nodes through the node agent.

Supported actions:

deploy_site
remove_site
create_database
backup_site
restore_site
issue_ssl
renew_ssl
report_health
report_metrics

Responses must include success status and error information.