# Runbook: Disk Usage Warning

## Problem
The demo logs folder has exceeded its configured storage threshold.

## Possible Causes
- Too many demo log files have been created.
- Old demo logs have not been reviewed.
- Log generation is producing more data than expected.

## Investigation Steps
1. Check the size of the demo logs folder.
2. Identify which files are contributing to its size.
3. Compare the folder size against the configured threshold.
4. Review whether the files are required for testing.

## Suggested Resolution
Review the demo log files and identify files that can safely be removed.
Only remove approved demo files after human review.

## Safety
Never delete files automatically.
Never modify system logs.
Require human approval before executing remediation.
