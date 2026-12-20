import hashlib, re
import frappe
from frappe.utils import now_datetime, get_datetime
from frappe.utils.file_manager import save_file
from finex_loan_application.setup import DATA, FILES
from finex_loan_application.requirements import GROUPS, CLIENT_IDS

def request_lead(token, lock=False):
    if not isinstance(token,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',token): frappe.throw('Invalid or expired link')
    digest=hashlib.sha256(token.encode()).hexdigest()
    rows=frappe.db.sql('select name from `tabLead` where finex_token_hash=%s'+(' for update' if lock else ''),digest)
    if len(rows)!=1: frappe.throw('Invalid or expired link')
    doc=frappe.get_doc('Lead',rows[0][0])
    if doc.finex_submission not in ('Pending','In Progress') or doc.finex_stage!='Collect Requirements' or not doc.finex_expires or get_datetime(doc.finex_expires)<now_datetime(): frappe.throw('Invalid or expired link')
    return doc

@frappe.whitelist(allow_guest=True,methods=['POST'])
def submit(token):
    return persist(token, True)

@frappe.whitelist(allow_guest=True,methods=['POST'])
def save_draft(token):
    return persist(token, False)

def persist(token, final):
    doc=request_lead(token,True)
    form=frappe.form_dict
    if form.get('consent')!='yes': frappe.throw('Consent required')
    for k in DATA:
        if k not in form: continue
        value=str(form.get(k) or '').strip()
        if len(value)>140: frappe.throw('Input too long')
        if k in ('sec_number','dti_bnn','cda_number','bir_tin') and doc.get('finex_'+k) != (value or None):
            doc.set('finex_'+k+'_review', 'Not Verified')
        doc.set('finex_'+k,value or None)
    if doc.finex_taxpayer_type and doc.finex_taxpayer_type not in ['Individual','Non-Individual']: frappe.throw('Invalid taxpayer type')
    if doc.finex_date_of_birth and get_datetime(doc.finex_date_of_birth)>now_datetime(): frappe.throw('Invalid birth date')
    if final:
        for k in ['first_name','last_name','gender','date_of_birth','business_name','taxpayer_type','bir_tin']:
            if not doc.get('finex_'+k): frappe.throw('Required: '+DATA[k])
        if doc.finex_taxpayer_type not in ['Individual','Non-Individual']: frappe.throw('Invalid taxpayer type')
        if get_datetime(doc.finex_date_of_birth)>now_datetime(): frappe.throw('Invalid birth date')
        if not any(doc.get('finex_'+k) for k in ['sec_number','dti_bnn','cda_number']): frappe.throw('Business registration required')
    group=doc.get("finex_industry_group")
    if group and group not in GROUPS: frappe.throw("Invalid industry")
    if final and not group: frappe.throw("Select industry")
    uploads=frappe.request.files
    for k in FILES:
        if k not in uploads or not uploads[k].filename: continue
        data=uploads[k].stream.read(10*1024*1024+1)
        ext= 'pdf' if data.startswith(b'%PDF-') else 'png' if data.startswith(b'\x89PNG\r\n\x1a\n') else 'jpg' if data.startswith(b'\xff\xd8\xff') else None
        if not ext or len(data)>10*1024*1024: frappe.throw('Invalid file or exceeds 10 MB')
        f=save_file(k+'.'+ext,data,'Lead',doc.name,is_private=1,df='finex_'+k)
        doc.set('finex_'+k,f.file_url)
        doc.set('finex_'+k+'_review', 'Not Verified')
    if final:
        for k in ['birth_certificate','valid_id_1','valid_id_2']:
            if not doc.get('finex_'+k): frappe.throw('Required: '+FILES[k])
        if not any(doc.get('finex_'+k) for k in ['bank_statements','itr']): frappe.throw('Provide bank statements or ITR')
        for item in GROUPS[group]['requirements']:
            if item['id'] in CLIENT_IDS and item['level'].strip().lower()=='required' and not doc.get('finex_req_'+item['id'].lower()):
                frappe.throw('Required: '+item['name'])
        doc.finex_submission='Under Review' 
        doc.finex_token_hash=None
        doc.finex_link=None
    else:
        doc.finex_submission='In Progress'
        doc.finex_draft_step=max(0,min(5,frappe.utils.cint(form.get('draft_step'))))
    doc.finex_last_saved=now_datetime()
    doc.flags.finex_client_submission = True
    doc.save(ignore_permissions=True)
    return {'submitted':final,'saved':True,'files':[k for k in FILES if doc.get('finex_'+k)]}
