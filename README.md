# FINEX Loan Application — development starter
Custom Frappe v16 app. Not tested on a running Frappe instance. Do not use real customer data until reviewed and tested.

## Install
Upload the contents of this folder to a GitHub repository named finex_loan_application. From your bench:

```sh
bench --site nexus.finex backup --with-files
bench get-app --branch main finex_loan_application https://github.com/AlexBultron/Finex-InitialLoanApplication.git
bench --site nexus.finex install-app finex_loan_application
bench --site nexus.finex migrate
bench build --app finex_loan_application
bench --site nexus.finex clear-cache
```
Restart your bench processes. Configure HTTPS and the site host_name before generating links.

## Setup
Keep standard ERPNext status options intact. This app uses finex_stage instead. Disable conflicting earlier Client Scripts. Existing qualification_status must contain In Process (otherwise adapt workflow.py). Create FINEX Reviewer role and configure Lead permission level 1 for authorized staff only using Role Permission Manager; give reviewers appropriate level 0 access as well. Restrict Lead and File access by assignment and test with non-admin accounts. No Guest Lead permissions should be granted.

Move a test Lead to Collect Requirements, save, copy link, submit dummy documents, review, then qualify. Opportunity creation requires normal Opportunity permissions and a company. Operational reports are optional. One file per requirement; combine six months of statements into one PDF. Government checks are manual links, not API integrations. Link uses a random token instead of client name. Seven-day single-use links; to reissue a pending link move back to Contacted and then Collect Requirements. No automated email, resubmission, or Lending conversion included. The form is a six-step responsive wizard with drag-and-drop uploads and review before submission.

## Production blockers
Add a company privacy notice and consent audit, malware scanning/quarantine, upload and request rate limits, HTTPS, secure backups, token redaction from proxy logs, and retention policy. Test guest CSRF behavior, private attachment authorization, concurrent submissions, permission-level enforcement and all hooks on your installed Frappe version. Review privileged submission endpoint and audit controls before release. Do not expose bench start publicly. No live integration testing was performed.

## Renamed app
This package replaces the app identity finex_crm with finex_loan_application. Install on a site where the old app is not installed; existing installations require a planned migration, not a second installation.

## v0.1.2 verification panel
Back up the site, merge this source into your repository, run bench migrate, bench build --app finex_loan_application, clear site and website caches, and restart. The setup hook installs the panel and status options. Reviewers must have the existing FINEX Reviewer or System Manager role and field write permission. Save the Lead after changing statuses. Test with dummy documents before production. Existing customizations outside this archive must be merged manually.
