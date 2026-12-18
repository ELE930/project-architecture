"""Portable project-level role map generator. Python 3.11+. Local files only."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import sys
import tomllib
import unicodedata

def need(ok, message):
    if not ok:
        raise ValueError(message)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def check_path(root, name):
    parts = name.split('/')
    need(parts and all(p and p not in ('.', '..') and not re.search(r'[<>:"\\|?*\x00-\x1f]', p)
                       and p == p.rstrip('. ') and not re.fullmatch(r'(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?', p)
                       for p in parts), '项目相对路径不合法')
    p = root
    for i, part in enumerate(parts):
        p = p / part
        if os.path.lexists(p):
            need(not p.is_symlink() and not getattr(p.lstat(),'st_file_attributes',0) & 1024,
                 '不沿链接写入或取证')
            if i < len(parts)-1:
                need(p.is_dir(),'上级路径不是目录')
    need(p.resolve().is_relative_to(root), '路径超出项目')
    return p

def text(value):
    need(isinstance(value,str) and value.strip() and len(value)<900 and not re.search(r'[\x00-\x1f|<>]',value),
         '元数据应为简短的单行文字')
    return value.strip()

def clean(s):
    return unicodedata.normalize('NFKC',s).casefold().strip()

def unique_fields(pairs):
    out={}
    for key,value in pairs:
        need(key not in out,'JSON 字段重复 '+key)
        out[key]=value
    return out

def load_json(raw):
    return json.loads(raw.decode('utf-8-sig'),object_pairs_hook=unique_fields)

def parent(x):
    if x=='00':return None
    return x.rsplit('.',1)[0] if '.' in x else '00'

def read_map(p):
    need(p.parent.name=='项目架构' and p.name=='team.json','请使用目标项目的 项目架构/team.json')
    root=p.parent.parent.resolve(strict=True)
    need(root!=Path(root.anchor),'项目根目录不能是盘根')
    src=check_path(root,'项目架构/team.json')
    raw=src.read_bytes()
    c=load_json(raw)
    proj,db=validate(c)
    return root,proj,c,db,sha(raw)

def validate(c):
    need(isinstance(c,dict),'配置必须为 JSON 对象')
    proj=text(c['project'])
    need(re.fullmatch(r'\d+\.\d+\.\d+',c['version']),'需要三段版本号')
    rows=c['nodes']
    need(isinstance(rows,list) and rows,'缺少分工')
    db={}; keys=set(); ids=set()
    for x in rows:
        i=x['index'];kind=x['kind']
        need(re.fullmatch(r'[0-9]{2}(?:\.(?!00)[0-9]{2})*',i) and i not in db,'编号不合法或重复')
        need((i=='00' and kind=='tower') or (i!='00' and '.' not in i and kind=='expert')
             or ('.' in i and kind in ('assistant','task')), '层级与职责类型不符')
        for f in ('name','decision','deliver'):text(x[f])
        for f in ('challenge','original'):
            if f in x:text(x[f])
        for f in ('terms','refs'):
            need(isinstance(x.get(f,[]),list),'关键词和资料必须为列表')
            for s in x.get(f,[]):text(s)
        if kind in ('expert','assistant'):
            k=x['key']
            need(re.fullmatch(r'[a-z][a-z0-9_]{1,47}',k) and k not in keys and k not in {'default','explorer','worker'},
                 '角色键重复或不安全')
            keys.add(k)
        if 'thread' in x:
            t=x['thread']
            need(re.fullmatch(r'[a-zA-Z0-9_-]{8,120}',t) and t not in ids, '会话 ID 无效或重复')
            ids.add(t)
            text(x['original'])
        db[i]=x
    need('00' in db, '缺主控塔')
    for i,x in db.items():
        if parent(i) is None:continue
        need(parent(i) in db,'上级未登记 '+i)
        owner=db[parent(i)]
        need(owner['kind']!='task','任务不可承担岗位')
        if x['kind']=='assistant':
            need(owner['kind']=='expert','助手必须归属一个专业')
    if ids or 'inventory' in c:
        text(c['project_id'])
        need(isinstance(c['inventory'],list) and set(c['inventory'])==ids and len(c['inventory'])==len(ids),
             '已核项目会话和组织目录不一致')
    return proj,dict(sorted(db.items()))

def evidence(root,x):
    return [{'ref':r,'exists':check_path(root,r).exists()} for r in x.get('refs',[])]

def role_bytes(db,i,project):
    x=db[i];owner=db[parent(i)]
    assertion='该助手向所属专业回证。' if x['kind']=='assistant' else '向主控塔回传本专业判断。'
    refs='、'.join(x.get('refs',[])) or '按当前任务核对有效来源'
    body=(f"你是{project}的{x['name']}，归属{owner['name']}。{x['decision']}。交付{x['deliver']}。"
          +assertion+f"\n按需回查项目内的 {refs}。"
          +('\n优先排查'+x['challenge']+'。' if x.get('challenge') else '')
          +"\n简单事实直接回答。跨专业判断保留任务号、对象版本、条件、证据位置、反例和复核方法。区分推断、仿真、台架和现场结果。"
           "资料改变后复查受影响项。不代签，不由角色身份推定设备操作、联网或对外发送权限。")
    fields={'name':x['key'],'description':f"{project}的{x['name']}。{x['decision']}",'developer_instructions':body}
    data=''.join(k+' = '+json.dumps(v,ensure_ascii=False)+'\n' for k,v in fields.items())
    need(tomllib.loads(data)==fields,'角色配置不可解析')
    return data.encode('utf8')

def generate(proj,c,db):
    out={}
    lines=['# '+proj+'组织与对话','',f"版本 {c['version']}。按交付责任查找。点击已关联的入口接续原对话。未绑定的专业由主控按角色卡处理。",
           '','| 编号 | 上级 | 岗位或专项 | 判断与交付 | 原始对话入口 |',
           '| --- | --- | --- | --- | --- |']
    for i,x in db.items():
        boss=db[parent(i)]['name'] if i!='00' else '项目'
        link=f"[{x['original']}](codex://threads/{x['thread']})" if 'thread' in x else '未单开'
        lines.append(f"| {i} | {boss} | {x['name']} | {x['decision']}。交付{x['deliver']}。 | {link} |")
        if x['kind'] in ('expert','assistant'):
            out['.codex/agents/'+x['key']+'.toml']=role_bytes(db,i,proj)
    lines+=['','## 协作与纠偏','',
            '主控塔锁定对象、版本和验收条件。专业结论附证据位置、适用范围、反例和下一项验证。多项引用来自同一记录时只计一份。改版后保留原结论与修正原因。',
            '','助手由父专业对外回证。工作台的分工不替代真实授权。工程放行、操作设备、发送消息与正式发布分别核对权限。','']
    out['项目架构/组织与对话.md']='\n'.join(lines).encode('utf-8')
    return out

def suggest(db,q,named):
    q=clean(q)
    need(q or named, '缺少任务')
    if named:need(named in db,'未登记的编号')
    hits=[]
    for i,x in db.items():
        matched=sorted({v for v in [x['name']]+x.get('terms',[]) if clean(v) in q},key=lambda s:(-len(s),s))
        score=(i==named,clean(x['name']) in q,len(matched),sum(map(len,matched)))
        if i==named or matched:hits.append((score,i,matched))
    hits.sort(key=lambda p:p[0],reverse=True)
    if not hits:hits=[((False,False,0,0),'00',[])]
    ambiguous=len(hits)>1 and (hits[0][0]==hits[1][0] or
        (not named and hits[0][0][1] and hits[1][0][1]))
    top='00' if ambiguous else hits[0][1]
    def expert(i):
        while db[i]['kind'] in ('assistant','task'):i=parent(i)
        return i
    return {'entry':top,'owner':expert(top),'name':db[top]['name'],'needs_review':ambiguous or top=='00' or len({expert(i) for _,i,_ in hits})>1,
            'routes':[{'index':i,'name':db[i]['name'],'owner':expert(i),'matched':reason} for _,i,reason in hits],
            'deliver':db[top]['deliver'],'sent':False,'device_action':False}

def layout(c,db,live):
    """Return proposed actions only. Never touch the sidebar or send messages."""
    need(live is not None,'需要目标项目实际会话清单 --live')
    rows=load_json(live.read_bytes())
    project=text(c['project_id'])
    need(rows['project_id']==project,'来自其他项目的清单')
    found={}
    for r in rows['threads']:
        t=r['id']
        need(r['projectId']==project and t not in found,'会话项目不符或重复')
        need(isinstance(t,str) and re.fullmatch('[a-zA-Z0-9_-]{8,120}',t),'会话标识不合法')
        need(isinstance(r['title'],str) and r['title'].strip(),'会话标题缺失')
        found[t]=r
    bound={x['thread'] for x in db.values() if x.get('thread')}
    need(bound<=found.keys(),'目标项目不存在清单所引用的会话，请重新定位')
    unassigned=sorted(found.keys()-bound)
    plan=[];sequence=[]
    for i,x in db.items():
        up=parent(i)
        boss=('主控塔' if up=='00' else db[up]['name']) if up else ''
        title=i+' '+(boss+' › ' if boss else '')+x['name']
        ident=x.get('thread')
        r=found.get(ident,{})
        action='unbound'
        if ident:
            sequence.append(ident)
            action='keep' if r['title']==title else ('preserve' if r.get('protected') else 'propose')
        plan.append({'index':i,'parent':up,'thread':ident,'current':r.get('title'),'title':title,'action':action})
    moves=[] if unassigned else [{'threadId':a,'beforeThreadId':b} for a,b in reversed(list(zip(sequence,sequence[1:])))]
    return {'project_id':project,'plan':plan,'unassigned':unassigned,
            'adjacent_moves':moves,'manual_sort_required':bool(moves),'executed':False}

def compare(config,db,oldfile):
    need(oldfile is not None,'需要旧版本 --baseline')
    previous=load_json(oldfile.read_bytes())
    _,prev=validate(previous)
    need(text(previous['project_id'])==text(config['project_id']),'禁止跨项目续用岗位或会话')
    def identities(nodes):
        def identity(i):
            x=nodes[i]
            if x['kind']=='tower':return 'tower'
            if x['kind'] in ('expert','assistant'):return 'role:'+x['key']
            return 'thread:'+x['thread'] if x.get('thread') else 'task:'+i
        return {identity(i): dict(x, parent_id=identity(parent(i)) if parent(i) else None)
                for i,x in nodes.items()}
    before,after=map(identities,(prev,db))
    edits=[];affected=set()
    for k in sorted(set(before)|set(after)):
        a,b=before.get(k,{}),after.get(k,{})
        if a==b:continue
        fields=sorted(f for f in set(a)|set(b) if a.get(f)!=b.get(f))
        edits.append(dict(identity=k,action='add' if not a else 'remove' if not b else 'review',
                          old=a.get('index'),new=b.get('index'),prior_owner=a.get('parent_id'),
                          new_owner=b.get('parent_id'),changed_fields=fields))
        affected.add(k)
    for source in (before,after):
        for k,node in source.items():
            if node['parent_id'] in affected:affected.add(k)
    old_bindings={x['thread']:k for k,x in before.items() if 'thread' in x}
    transfers=[k for k,x in after.items() if x.get('thread') in old_bindings and old_bindings[x['thread']]!=k]
    def describe(source,key):
        x=source.get(key)
        if x is None:return None
        lead=source.get(x['parent_id'])
        return {'index':x['index'],'name':x['name'],'parent':x['parent_id'],
                'parent_index':lead['index'] if lead else None,'parent_name':lead['name'] if lead else None,
                'refs':x.get('refs',[])}
    paths=[dict(identity=k,old=describe(before,k),new=describe(after,k)) for k in sorted(affected)]
    return dict(project_id=config['project_id'],versions=[previous['version'],config['version']],
                edits=edits,review=sorted(affected),review_paths=paths,reassigned=transfers,
                version_advanced=tuple(map(int,config['version'].split('.')))>tuple(map(int,previous['version'].split('.'))),
                executed=False)

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('command',choices=['plan','apply','verify','route','layout','compare'])
    cli.add_argument('team',type=Path)
    cli.add_argument('task',nargs='?',default='')
    cli.add_argument('--index')
    cli.add_argument('--live',type=Path,help='从桌面项目清单独立提取的会话元数据')
    cli.add_argument('--baseline',type=Path,help='同项目的旧版 team.json')
    a=cli.parse_args()
    root,proj,c,db,hash0=read_map(a.team.absolute())
    refs={i:evidence(root,x) for i,x in db.items()}
    if a.command=='compare':return compare(c,db,a.baseline)
    view=layout(c,db,a.live) if a.live or a.command=='layout' else None
    if a.command=='layout':return view
    if a.command=='route':
        decision=suggest(db,a.task,a.index)
        decision['refs']=refs[decision['entry']]
        if any(not r['exists'] for r in decision['refs']):
            decision['needs_review']=True
        if a.baseline:
            diff=compare(c,db,a.baseline)
            involved={item['index'] for item in decision['routes']}
            decision['review_paths']=[x for x in diff['review_paths'] if x['new'] and x['new']['index'] in involved]
            if decision['review_paths']:
                decision['needs_review']=True
        return decision
    data=generate(proj,c,db)
    states={};paths={}
    for name,b in data.items():
        p=check_path(root,name);paths[name]=p
        states[name]='missing' if not p.exists() else 'ok' if p.is_file() and p.read_bytes()==b else 'conflict'
    if a.command=='apply':
        need('conflict' not in states.values(),'现有文件与生成结果不同，未写入。先看 plan 的冲突清单。')
        if c.get('inventory') and 'missing' in states.values():
            need(view is not None,'首次绑定会话前须用 --live 校验项目和会话 ID')
            need(not view['unassigned'],'实际项目有未分配对话，请先核对')
            need(all(not x['thread'] or x['current']==db[x['index']]['original'] for x in view['plan']),
                 '会话标题已有变化，请保留实际名称后重新生成')
        need(sha(a.team.read_bytes())==hash0,'配置已改变')
        for file,b in data.items():
            if states[file]=='ok':continue
            path=paths[file];path.parent.mkdir(parents=True,exist_ok=True)
            check_path(root,file)
            with path.open('xb') as f:f.write(b)
            need(path.read_bytes()==b,'写入校验失败')
            states[file]='created'
    missing=[r['ref'] for a1 in refs.values() for r in a1 if not r['exists']]
    ok=all(s in ('ok','created') for s in states.values())
    mismatches=[x['index'] for x in view['plan'] if x['thread'] and x['current']!=db[x['index']]['original']] if view else []
    if view and (view['unassigned'] or mismatches):ok=False
    return {'project':proj,'version':c['version'],'config_sha256':hash0,
            'experts':sum(x['kind']=='expert' for x in db.values()),
            'assistants':sum(x['kind']=='assistant' for x in db.values()),
            'bound_threads':sum('thread'in x for x in db.values()),
            'files':states,'unavailable_refs':missing,'verified':ok and not missing,
            'inventory_checked':view is not None,'sidebar_observed':False,'new_threads':view['unassigned'] if view else [],
            'title_drift':mismatches,'output_sha256':{key:sha(buf) for key,buf in data.items()},
            'automatic_dispatch':False}

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        ans=main();print(json.dumps(ans,ensure_ascii=False,indent=2))
        if sys.argv[1]=='verify' and not ans['verified']:sys.exit(1)
    except (OSError,ValueError,KeyError,TypeError,IndexError) as exc:
        print(json.dumps({'error':str(exc)},ensure_ascii=False));sys.exit(2)
