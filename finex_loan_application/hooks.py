app_name = 'finex_loan_application'
app_title = 'FINEX Loan Application'
app_publisher = 'FINEX'
app_description = 'Lead document collection'
app_email = 'admin@example.invalid'
app_license = 'MIT'
required_apps = ['erpnext']
after_install = 'finex_loan_application.setup.install'
after_migrate = 'finex_loan_application.setup.install'
doc_events = {'Lead': {'validate': 'finex_loan_application.workflow.validate', 'on_update': 'finex_loan_application.workflow.opportunity'}}
doctype_js = {'Lead': 'public/js/lead.js'}
doctype_list_js = {'Lead': 'public/js/lead_list.js'}

app_include_css = ['/assets/finex_loan_application/css/verification.css']
