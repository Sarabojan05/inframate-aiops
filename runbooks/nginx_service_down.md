# Runbook: Nginx Service Down

## Problem
The Nginx web service is unavailable.

## Possible Causes
- Nginx service is stopped.
- Nginx configuration contains an error.
- The application port is unavailable.

## Investigation Steps
1. Check whether the Nginx service is running.
2. Validate the Nginx configuration.
3. Check whether the application port is available.
4. Review relevant service logs.

## Suggested Resolution
If Nginx is stopped and the configuration is valid,
a restart may resolve the issue.

## Safety
Never restart services automatically.
Require human approval before executing remediation.
