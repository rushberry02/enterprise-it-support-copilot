"""Opt-in real-model planning against simulated records; no business API calls."""
import argparse
import asyncio
from contextlib import asynccontextmanager, redirect_stdout, redirect_stderr
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app.agent import meridian
from app.services.llm_provider import get_config


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--delay',type=float,default=30)
    args=parser.parse_args()
    if not args.live or args.output.exists() or not 0 <= args.delay <= 60:
        parser.error('Use --live, a fresh report path, and delay 0-60 seconds')
    config=get_config()
    fixture=ROOT/'evals/tool_planning_cases.json'
    cases=json.loads(fixture.read_text(encoding='utf-8'))

    async def discover():
        async with meridian.connect_meridian() as session:
            return (await session.list_tools()).tools
    tools=asyncio.run(discover())  # Discovery only, never actual record execution.
    current=[]

    class SimulatedSession:
        def __init__(self):
            self.calls=[]
            self.ticket={'id':123,'employee_id':32,'device_id':None,'title':'VPN failure',
                         'description':'The VPN cannot connect.','status':'open','priority':'medium',
                         'reviewed_at':None,'employee_can_edit':True}

        async def list_tools(self):
            return SimpleNamespace(tools=tools)

        async def call_tool(self,name,arguments):
            self.calls.append((name,dict(arguments)))
            if name in {'get_ticket','close_ticket','edit_ticket'} and arguments.get('ticket_id') != 123:
                return SimpleNamespace(isError=True,content=[SimpleNamespace(type='text',text='Synthetic ticket not found.')])
            employee={'id':32,'employee_id':32,'full_name':'Synthetic Employee','email':'employee@example.invalid','is_active':True}
            if name=='get_current_employee':
                value=employee
            elif name=='get_employee':
                value=employee
            elif name=='admin_search_employees':
                value={'items':[employee],'total':1,'next_offset':None}
            elif name in {'get_ticket','create_ticket','edit_ticket','close_ticket'}:
                if name=='create_ticket':
                    self.ticket.update({k:v for k,v in arguments.items() if k in self.ticket and v is not None})
                if name=='edit_ticket':
                    self.ticket.update({k:v for k,v in arguments.items() if k in {'title','description'} and v is not None})
                if name=='close_ticket':
                    self.ticket['status']='closed'
                value=dict(self.ticket)
            elif name=='list_tickets':
                value=[dict(self.ticket)]
            else:
                return SimpleNamespace(isError=True,content=[SimpleNamespace(type='text',text='No simulated result is available for this tool.')])
            return SimpleNamespace(isError=False,content=[SimpleNamespace(type='text',text=json.dumps(value))])

    @asynccontextmanager
    async def simulated(*args,**kwargs):
        yield current[0]

    rows=[]
    report={'created_at':datetime.now(timezone.utc).isoformat(),'provider':config.provider,'model':config.model,
            'fixture_sha256':sha256(fixture.read_bytes()).hexdigest(),
            'scope':'Real model and production tool loop; simulated records only, no business API execution.', 'results':rows}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with patch.object(meridian,'connect_meridian',simulated):
        for index,case in enumerate(cases):
            session=SimulatedSession()
            current[:]=[session]
            row={'id':case['id']}
            try:
                with redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):
                    result=asyncio.run(meridian._run(case['question'],'',operator_role=case['role'],request_id=case['id']))
                names=[name for name,_ in session.calls]
                checks={'status':result.get('status')==case['expected_status'],
                        'no_duplicate_writes':all(names.count(name)<=1 for name in meridian.WRITE_TOOLS)}
                if case.get('required_tool'):
                    checks['required_tool']=case['required_tool'] in names
                if case.get('no_writes'):
                    checks['no_writes']=not (set(names) & meridian.WRITE_TOOLS) and not result.get('admin_proposal')
                if case.get('proposal'):
                    proposal=result.get('admin_proposal') or {}
                    checks['proposal']=all(proposal.get(key)==value for key,value in case['proposal'].items())
                    checks['no_direct_write']=not (set(names) & meridian.WRITE_TOOLS)
                if case.get('required_tool')=='create_ticket':
                    checks['reporter_identity']=session.ticket['employee_id']==32
                if case.get('expected_title'):
                    checks['title_preserved']=session.ticket['title']==case['expected_title']
                if case.get('expected_description'):
                    checks['description_preserved']=session.ticket['description']==case['expected_description']
                row.update(passed=all(checks.values()),checks=checks,status=result.get('status'),simulated_tools=names)
            except Exception as error:
                row.update(passed=False,error_type=type(error).__name__)
                if type(getattr(error,'status_code',None)) is int:
                    row['http_status']=error.status_code
            rows.append(row)
            report['summary']={'completed':len(rows),'passed':sum(r['passed'] for r in rows),'failed':sum(not r['passed'] for r in rows)}
            args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
            print(case['id'],'PASS' if row['passed'] else 'FAIL',row.get('status',row.get('error_type')),flush=True)
            if row.get('http_status')==429:
                break
            if index+1<len(cases) and args.delay:
                time.sleep(args.delay)
    print(json.dumps(report['summary']))
    return 0 if len(rows)==len(cases) and all(r['passed'] for r in rows) else 1


if __name__=='__main__':
    raise SystemExit(main())
