import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from .requirements import ITEMS, CLIENT_IDS, CI_FILES

ORDER = [f'E{i:02}' for i in range(1,27)] + [f'C{i:02}' for i in range(1,15)] + [f'V{i:02}' for i in range(1,9)]
KEYS = {i: ('ci_'+i.lower() if 'ci_'+i.lower() in CI_FILES else 'req_'+i.lower()) for i in ORDER}
STATES = ('Not Submitted','Submitted','Verified')
LEGACY = {'E03':['valid_id_1','valid_id_2'],'E15':['itr'],'E18':['bank_statements'],'C03':['ar_report']}

def install():
    fields=[dict(fieldname='finex_verification_panel',label='Document Verification',fieldtype='HTML',insert_after='finex_review_tab')]
    for i,k in KEYS.items():
        for suffix,kind in [('', 'Attach'),('_review','Select')]:
            name='finex_'+k+suffix
            if not frappe.db.exists('Custom Field',{'dt':'Lead','fieldname':name}):
                field=dict(fieldname=name,label=ITEMS[i]+(' Verification' if suffix else ''),fieldtype=kind,insert_after='finex_verification_panel',permlevel=1,hidden=1,read_only=1)
                if suffix: field.update(options='\n'.join(STATES),default=STATES[0])
                fields.append(field)
    create_custom_fields({'Lead':fields},update=True)
    from .setup import FILES, DATA, REVIEWS
    names=['finex_redesign_data']+['finex_'+k for k in set(FILES)|set(DATA)|set(KEYS.values())]+['finex_'+k+'_review' for k in set(REVIEWS)|set(KEYS.values())]
    for name in names:
        cf=frappe.db.exists('Custom Field',{'dt':'Lead','fieldname':name})
        if cf: frappe.db.set_value('Custom Field',cf,'hidden',1)
    for k in KEYS.values():
        name='finex_'+k+'_review'
        cf=frappe.db.exists('Custom Field',{'dt':'Lead','fieldname':name})
        frappe.db.set_value('Custom Field',cf,{'options':'\n'.join(STATES),'default':STATES[0]})
    frappe.clear_cache(doctype='Lead')
    # Normalize existing records without inventing submission timestamps.
    for name in frappe.get_all('Lead',pluck='name'):
        doc=frappe.get_doc('Lead',name)
        updates={}
        for i,k in KEYS.items():
            field='finex_'+k+'_review'
            status=effective_status(doc,i)
            if doc.get(field)!=status: updates[field]=status
        if updates: frappe.db.set_value('Lead',name,updates,update_modified=False)

def raw_evidence(doc,i):
    from .redesign import state, loan_complete
    s=state(doc); v=s.get('values',{}); k=KEYS[i]
    files=list(s.get('files',{}).get(i,[]) or [])
    files += [doc.get('finex_'+x) for x in [k]+LEGACY.get(i,[]) if doc.get('finex_'+x)]
    digital={'E01':loan_complete(v),'E02':v.get('privacy_agree')=='yes' and bool(v.get('privacy_signature')),'E06':bool(v.get('insurance_number')),'E08':v.get('articles_agree')=='yes' and bool(v.get('articles_signature')),'V07':bool(doc.get('finex_ci_location')),'V08':doc.get('finex_ci_status') in ('Success','Denied')}.get(i,False)
    return list(dict.fromkeys(files)),digital

def evidence(doc,i):
    from .redesign import state
    files,digital=raw_evidence(doc,i)
    if i=='E01': files=[]  # Only a validated digital form qualifies.
    if i in CLIENT_IDS and doc.get('finex_submission')!='Under Review':
        submitted=state(doc).get('submitted',{})
        if submitted.get(i) not in (fingerprint(doc,i,files,digital),fingerprint(doc,i,files,digital,legacy=True)): return [],False
    return files,digital

def fingerprint(doc,i,files,digital,legacy=False):
    import hashlib,json
    from .redesign import state
    v=state(doc).get('values',{})
    keys={'E02':['privacy_agree','privacy_signature'],'E06':['insurance_number'],'E08':['articles_agree','articles_signature'],'E04':['business_address'],'E05':['borrower_address'],'E07':['registration_number'],'E09':['gis_number']}
    payload={k:v.get(k) for k in keys.get(i,[])}
    if i=='E01':
        if legacy: payload={k:v[k] for k in v if k not in {'privacy_agree','privacy_signature','articles_agree','articles_signature','insurance_number','business_address','borrower_address','gis_number','draft_consent'}}
        else: payload={k:v.get(k) or '' for k in ('first_name','middle_name','last_name','suffix','gender','date_of_birth','industry_group','business_name','loan_amount','loan_purpose','business_type','trade_name','nature','years','employees','bir_tin','office_address','business_email','business_phone','revenue','expenses','owners','accounts','loans','primary','secondary','aml','surety','loan_signature')}
    if i=='V07': payload=doc.get('finex_ci_location')
    if i=='V08': payload=doc.get('finex_ci_status')
    return hashlib.sha256(json.dumps([sorted(set(files)),bool(digital),payload],sort_keys=True,default=str).encode()).hexdigest()

def effective_status(doc,i):
    files,digital=evidence(doc,i)
    if not (files or digital): return STATES[0]
    return 'Verified' if doc.get('finex_'+KEYS[i]+'_review')=='Verified' else 'Submitted'

def synchronize(doc,old):
    from frappe.utils import now_datetime
    for i,k in KEYS.items():
        field='finex_'+k+'_review'
        files,digital=evidence(doc,i)
        before=effective_status(old,i) if old else STATES[0]
        changed=not old or fingerprint(doc,i,files,digital)!=fingerprint(old,i,*evidence(old,i))
        requested=doc.get(field)
        if not (files or digital): status=STATES[0]
        elif changed: status='Submitted'
        elif requested=='Verified' and (before=='Verified' or doc.flags.finex_review_action): status='Verified'
        else: status='Submitted'
        doc.set(field,status)
        if status!=before or (changed and status=='Submitted'):
            doc.finex_review_log=(doc.finex_review_log or '')+'\n'+str(now_datetime())+' '+frappe.session.user+' '+i+': '+status

def reviewer(doc):
    doc.check_permission('write')
    if not set(frappe.get_roles()) & {'System Manager','FINEX Reviewer'}: frappe.throw('Reviewer role required',frappe.PermissionError)

@frappe.whitelist(methods=['POST'])
def review_data(lead):
    doc=frappe.get_doc('Lead',lead); doc.check_permission('read')
    if not set(frappe.get_roles()) & {'System Manager','FINEX Reviewer'}: frappe.throw('Reviewer role required',frappe.PermissionError)
    from .redesign import state
    v=state(doc).get('values',{})
    rows=[]
    for i,k in KEYS.items():
        files,digital=evidence(doc,i)
        rows.append(dict(id=i,label=ITEMS[i],files=files,digital=digital,status=effective_status(doc,i)))
    return dict(rows=rows,values=v,loan_draft=bool(v) and not rows[0]['digital'],loan_complete=__import__('finex_loan_application.redesign',fromlist=['loan_complete']).loan_complete(v),writable=bool(frappe.has_permission('Lead','write',doc=doc)),location=doc.get('finex_ci_location'),compliance=doc.get('finex_ci_status'))

@frappe.whitelist(methods=['POST'])
def set_status(lead,key,status):
    doc=frappe.get_doc('Lead',lead); reviewer(doc)
    i=next((i for i,k in KEYS.items() if k==key or i==key),None)
    if not i or status not in ('Submitted','Verified'): frappe.throw('Invalid status')
    files,digital=evidence(doc,i)
    if not (files or digital): frappe.throw('Document missing')
    doc.set('finex_'+KEYS[i]+'_review',status)
    doc.flags.finex_review_action=True
    doc.save(ignore_permissions=True)
    return doc.get('finex_'+KEYS[i]+'_review')
