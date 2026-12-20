import json,re
from frappe.utils import now_datetime
import frappe
from frappe.utils.file_manager import save_file
from .requirements import GROUPS,CLIENT_IDS,ITEMS
CODES=dict(zip(GROUPS,'TL TD RE FB HPF MI CR ICT MEM TTH PSE MES FS AGR NPO'.split()))
def state(doc):
    return json.loads(doc.get('finex_redesign_data') or '{}')
def loan_complete(values):
    from decimal import Decimal, InvalidOperation
    import base64
    keys = ('first_name','last_name','gender','date_of_birth','industry_group','business_name','loan_amount','loan_purpose','business_type','bir_tin','office_address','primary','aml')
    if not all(isinstance(values.get(k), str) and values[k].strip() for k in keys): return False
    try:
        amount = Decimal(values['loan_amount'])
        if not amount.is_finite() or amount <= 0: return False
        from frappe.utils import getdate
        if getdate(values['date_of_birth']) >= getdate(): return False
        sig = values.get('loan_signature','')
        if not sig.startswith('data:image/png;base64,'): return False
        if not base64.b64decode(sig.split(',',1)[1],validate=True).startswith(b'\x89PNG\r\n\x1a\n'): return False
    except (ValueError, TypeError, InvalidOperation, AttributeError): return False
    return values['industry_group'] in GROUPS

def ci_ready(doc):
    from .verification import evidence
    return doc.get('finex_submission') in ('In Progress','Under Review') and evidence(doc,'E01')[1]

def filename(doc,label,ext):
    clean=lambda x: re.sub(r'[^\w]','',str(x or ''),flags=re.UNICODE)[:60] or 'Unknown'
    name=' '.join(doc.get('finex_'+k) or '' for k in ('first_name','middle_name','last_name','suffix'))
    return '-'.join([CODES.get(doc.finex_industry_group,'NA'),clean(name),clean(doc.finex_business_name),clean(label),now_datetime().strftime('%m%d%Y')+'FLSCas',frappe.generate_hash(length=8)])+'.'+ext

def store(doc,label,data,ext,field=None):
    return save_file(filename(doc,label,ext),data,'Lead',doc.name,is_private=1,df=field).file_url

def required(item,values):
    level=item['level'].lower()
    if level=='required': return True
    if 'sec-registered' in level: return values.get('registration_type')=='SEC'
    if 'audited fs' in level: return values.get('audited')=='Yes'
    return False

@frappe.whitelist(allow_guest=True,methods=['POST'])
def save(token,final=0,submit_loan=0,submit_item=None):
    from .api import request_lead
    doc=request_lead(token,True)
    final=str(final)=='1'
    incoming=json.loads(frappe.form_dict.get('values') or '{}')
    if not isinstance(incoming,dict) or len(json.dumps(incoming))>500000: frappe.throw('Invalid form')
    s=state(doc)
    # Upgrade a previously confirmed submission before merging unrelated draft edits.
    from .verification import fingerprint, raw_evidence
    previous=s.get('submitted',{}).get('E01')
    _, old_digital=raw_evidence(doc,'E01')
    if old_digital and previous==fingerprint(doc,'E01',[],True,legacy=True):
        s['submitted']['E01']=fingerprint(doc,'E01',[],True)
    values=s.setdefault('values',{}); values.update(incoming)
    if values.get('draft_consent')!='yes': frappe.throw('Consent to store application required')
    for k in ('first_name','middle_name','last_name','suffix','gender','date_of_birth','business_name','industry_group','bir_tin'):
        if k in values: doc.set('finex_'+k,values[k] or None)
    group=doc.finex_industry_group
    if group and group not in GROUPS: frappe.throw('Invalid industry')
    if values.get('registration_type') in ('SEC','DTI'):
        doc.set('finex_'+('sec_number' if values['registration_type']=='SEC' else 'dti_bnn'),values.get('registration_number'))
    files=s.setdefault('files',{})
    items=[i for i in GROUPS.get(group,{}).get('requirements',[]) if i['id'] in CLIENT_IDS]
    for item in items:
        k=item['id']; field='finex_req_'+k.lower()
        for upload in frappe.request.files.getlist(k):
            if not upload.filename: continue
            data=upload.stream.read(10485761)
            ext='pdf' if data.startswith(b'%PDF-') else 'png' if data.startswith(b'\x89PNG\r\n\x1a\n') else 'jpg' if data.startswith(b'\xff\xd8\xff') else None
            if not ext or len(data)>10485760: frappe.throw('Invalid file or exceeds 10 MB')
            url=store(doc,item['name'],data,ext,field); files.setdefault(k,[]).append(url); doc.set(field,url)
    if str(submit_loan)=='1': submit_item='E01'
    if submit_item:
        if submit_item not in {i['id'] for i in items}: frappe.throw('Invalid requirement')
        k=submit_item
        ok=bool(files.get(k) or doc.get('finex_req_'+k.lower()))
        if k=='E01': ok=loan_complete(values)
        if k=='E02': ok=values.get('privacy_agree')=='yes' and bool(values.get('privacy_signature'))
        if k=='E06': ok=bool(values.get('insurance_number'))
        if k=='E08': ok=values.get('articles_agree')=='yes' and bool(values.get('articles_signature'))
        if k in ('E04','E05','E07','E09'): ok=ok and bool(values.get({'E04':'business_address','E05':'borrower_address','E07':'registration_number','E09':'gis_number'}[k]))
        if not ok: frappe.throw('Complete the requirement before submitting')
        from .verification import fingerprint
        doc.finex_redesign_data=json.dumps(s,ensure_ascii=False)
        from .verification import raw_evidence
        s.setdefault('submitted',{})[k]=fingerprint(doc,k,[],True) if k=='E01' else fingerprint(doc,k,*raw_evidence(doc,k))
    if final:
        for k in ('first_name','last_name','gender','date_of_birth','industry_group','business_name','registration_type','registration_number','audited','loan_amount','loan_purpose','bir_tin'):
            if not values.get(k): frappe.throw('Required: '+k)
        from frappe.utils import getdate
        if getdate(values['date_of_birth'])>=getdate(): frappe.throw('Invalid birth date')
        for item in items:
            k=item['id']; ok=bool(files.get(k) or doc.get('finex_req_'+k.lower()))
            if k=='E01': ok=loan_complete(values)
            if k=='E02': ok=values.get('privacy_agree')=='yes' and bool(values.get('privacy_signature'))
            if k=='E06': ok=bool(values.get('insurance_number'))
            if k=='E08': ok=values.get('articles_agree')=='yes' and bool(values.get('articles_signature'))
            if k in ('E04','E05','E07','E09'): ok=ok and bool(values.get({'E04':'business_address','E05':'borrower_address','E07':'registration_number','E09':'gis_number'}[k]))
            if required(item,values) and not ok: frappe.throw('Required: '+item['name'])
        doc.finex_submission='Under Review'; doc.finex_token_hash=None; doc.finex_link=None
    else: doc.finex_submission='In Progress'
    doc.finex_redesign_data=json.dumps(s,ensure_ascii=False); doc.finex_last_saved=now_datetime(); doc.flags.finex_client_submission=True; doc.save(ignore_permissions=True)
    return {'saved':True,'submitted':final,'ci_url':('/app/lead/'+doc.name) if ci_ready(doc) else None,'loan_submitted':ci_ready(doc),'counts':{k:len(v) for k,v in files.items()}}
