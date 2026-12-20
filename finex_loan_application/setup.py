import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

FILES = {'birth_certificate':'Birth Certificate','valid_id_1':'Valid ID 1','valid_id_2':'Valid ID 2','bank_statements':'Bank Statements','itr':'ITR','ar_report':'Accounts Receivable Report','stock_report':'Stock Report'}
DATA = {'first_name':'First Name','middle_name':'Middle Name','last_name':'Last Name','suffix':'Suffix','gender':'Gender','date_of_birth':'Date of Birth','business_name':'Registered Business Name','taxpayer_type':'Taxpayer Type','sec_number':'SEC Number','dti_bnn':'DTI BNN','cda_number':'CDA Number','bir_tin':'BIR TIN'}
from finex_loan_application.requirements import GROUPS, CLIENT_FILES, CI_FILES
FILES.update(CLIENT_FILES)
DATA["industry_group"]="Industry Group"
REVIEWS = list(FILES) + ['sec_number','dti_bnn','cda_number','bir_tin']
STAGES = ['New Lead','Contacted','Collect Requirements','Qualified','Converted / Won','Closed / Loss']

def install():
    fields=[]
    def add(name,label,kind='Data',**kw):
        fields.append(dict(fieldname='finex_'+name,label=label,fieldtype=kind,insert_after=fields[-1]['fieldname'] if fields else 'status',**kw))
    add('stage','FINEX Lead Status','Select',options='\n'.join(STAGES),default=STAGES[0],in_list_view=1)
    add('initial_tab','Initial Documents','Tab Break')
    add('link','Initial Document Link',read_only=1,permlevel=1)
    add('token_hash','Token Hash',hidden=1,read_only=1,permlevel=1)
    add('expires','Link Expiration','Datetime',read_only=1,permlevel=1)
    add('submission','Document Submission Status','Select',options='Not Requested\nPending\nIn Progress\nUnder Review',default='Not Requested',read_only=1)
    add('draft_step','Saved Step','Int',read_only=1)
    add('last_saved','Last Saved','Datetime',read_only=1)
    add('review_tab','Documents Review','Tab Break')
    add('redesign_data','Digital Application Data','Long Text',read_only=1,permlevel=1)
    for key,label in DATA.items():
        add(key,label,'Date' if key=='date_of_birth' else 'Data',read_only=1,permlevel=1)
    for key,label in FILES.items():
        add(key,label,'Attach',read_only=1,permlevel=1)
    for key in REVIEWS:
        add(key+'_review',(FILES.get(key) or DATA[key])+' Verification','Select',options='Not Verified\nIn Progress\nVerified\nRejected\nNot Applicable',default='Not Verified',permlevel=1)
    for key,label in CI_FILES.items():
        add(key,label,'Attach',read_only=1,permlevel=1)
    add('ci_location','CI Map Coordinates',read_only=1,permlevel=1)
    add('ci_status','CI Compliance Status','Select',options='In Progress\nSuccess\nDenied',default='In Progress',read_only=1,permlevel=1)
    add('ci_log','CI Audit','Long Text',read_only=1,permlevel=1)
    add('review_log','Verification Audit','Long Text',read_only=1,permlevel=1)
    add('opportunity','FINEX Opportunity','Link',options='Opportunity',read_only=1)
    existing = frappe.db.exists('Custom Field', {'dt':'Lead','fieldname':'finex_stage'})
    if existing:
        fields = [f for f in fields if not frappe.db.exists('Custom Field', {'dt':'Lead','fieldname':f['fieldname']}) or f['fieldname'] in ('finex_submission','finex_draft_step','finex_last_saved')]
    create_custom_fields({'Lead':fields},update=True)
    from finex_loan_application.verification import install as install_panel
    install_panel()
