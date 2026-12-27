"""Bridge between the v2 register and the bilingual light novel catalog."""
from copy import deepcopy
from pathlib import Path
import runpy


# Each list follows the letter order in the public catalog. An empty entry has
# no exact legacy equivalent. The numbered choice remains authoritative.
LINKS = {
    '1.1': ('style','faithful natural literary -'),
    '1.2': ('register','source formal informal neutral'),
    '2.1': ('honorifics','preserve adapt contextual'),
    '2.3': ('names','established transliterate - -'),
    '2.4': ('titles','adapt preserve established -'),
    '2.5': ('cultural','preserve contextual adapt'),
    '2.6': ('notes','source - - none'),
    '3.1': ('dialogue','dash quotes source script -'),
    '3.2': ('thoughts','source italics quotes -'),
    '4.1': ('paragraphs','source reflow -'),
    '4.4': ('naming','numbered title - custom'),
    '5.1': ('illustrations','source - - separate'),
    '7.1': ('agents','single assisted parallel -'),
    '7.2': ('approval','unit volume milestones final'),
    '7.3': ('reports','none brief detailed -'),
    '7.4': ('questions','ask milestones -'),
    '8.1': ('glossary','maintain propose existing'),
    '8.3': ('versioning','numbered dated -'),
}
# 6.2 selects terminology sources, whereas 8.1 manages new entries.



def check(cond, msg):
    if not cond:
        raise ValueError(msg)


def split(mapping):
    check(isinstance(mapping, dict), 'setup object')
    return {k[3:]:mapping.pop(k) for k in list(mapping) if k.startswith('ln:')}


def separate(values):
    choices = {k:v for k,v in values.items() if not k.startswith('detail:')}
    details = {k[7:]:v for k,v in values.items() if k.startswith('detail:')}
    return choices, details


def resolve_novel(resolve_base, request, project, lang):
    check(isinstance(request,dict) and isinstance(project,dict),'setup')
    req = deepcopy(request)
    legacy = project.get('convencoes',{}).get('configuracao',{})
    saved = legacy.get('settings',{})
    incoming = req.get('answers',{})
    check(isinstance(incoming,dict),'answers')
    # Existing generic projects stay untouched until users opt into the new catalog.
    if (saved and not any(k.startswith('ln:') for k in saved)
            and not any(k.startswith('ln:') for k in incoming)
            and not {'novel','details'} & req.keys() and req.get('mode')!='advanced'):
        return resolve_base(request,project,lang)
    check(isinstance(req.get('facts',{}),dict),'facts')
    if not ('novel' in req or 'details' in req or any(k.startswith('ln:') for k in (*saved,*incoming))
            or 'light_novel' in (req.get('profile'),req.get('kind'),incoming.get('kind'),
                saved.get('kind'),(req.get('facts') or {}).get('kind'))):
        return resolve_base(request,project,lang)
    catalog = runpy.run_path(str(Path(__file__).with_name('novel_catalog.py')))
    questions, custom = catalog['CATALOG'],catalog['DETAILS']
    language = int(lang=='en')
    clean = dict(project)
    clean['convencoes'] = dict(project.get('convencoes',{}))
    old = {k:deepcopy(v) for k,v in legacy.items() if k in ('settings','origins','profile')}
    snapshot = split(old.get('settings',{}))
    split(old.get('origins',{}))
    clean['convencoes']['configuracao'] = old
    previous, data = separate(snapshot)
    provided, templates = separate(split(incoming))
    chosen = req.pop('novel',{})
    details = req.pop('details',{})
    check(isinstance(chosen,dict) and isinstance(details,dict),'novel/details')
    check(not (provided.keys() & chosen.keys()),'duplicate novel answer')
    provided.update(chosen)
    templates.update(details)
    check(templates.keys() <= custom.keys(),'unexpected template')
    imported = {}
    if 'import' in req:
        item = req['import']
        check(isinstance(item,dict) and set(item)=={'keys','settings'} and isinstance(item['keys'],list)
              and item['keys'] and len(set(item['keys']))==len(item['keys']), 'import')
        for k in list(item['keys']):
            if k.startswith('ln:'):
                imported[k[3:]]=item['settings'][k]
                item['keys'].remove(k)
        if not item['keys']:
            req.pop('import')
    reusable, extras = separate(imported)
    # A selective import must not silently supersede a confirmed local rule.
    check(extras.keys()<=custom.keys(), 'invalid imported template')
    overrides = {k:v for k,v in reusable.items() if k not in previous}
    data.update({k:v for k,v in extras.items() if k in overrides})
    data.update(templates)
    check((provided.keys() | previous.keys() | reusable.keys()) <= questions.keys(),'unknown novel option')
    choices, why = {}, {}
    for key,(_,_,default,options) in questions.items():
        value = previous.get(key,overrides.get(key,default))
        origin = 'saved' if key in previous else 'imported' if key in overrides else 'default'
        if key in LINKS:
            field, words = LINKS[key]
            codes = words.split()
            if field in incoming or (key not in previous and field in saved):
                term = incoming.get(field,saved.get(field))
                if term in codes and term != '-':
                    other = chr(65+codes.index(term))
                    if field in incoming and key in provided:
                        check(other==provided[key], 'conflict '+field+' / '+key)
                    value, origin = other, 'explicit' if field in incoming else 'saved'
            if key=='4.4' and value=='D' and not data.get(key):
                data[key]=incoming.get('naming_pattern') or saved.get('naming_pattern')
        if key in provided:
            value, origin = provided[key], 'explicit'
        check(isinstance(value,str) and len(value)==1 and 'A'<=value<chr(65+len(options)), key)
        choices[key],why[key] = value,origin
    for key in templates:
        check(choices[key] in custom[key], 'unused detail '+key)
    # Each numbered item stays authoritative over its general alias.
    if any(v in provided for v in ('4.3','4.4')):
        for bag in ('settings','origins'):
            if '4.3' in provided:
                old.get(bag,{}).pop('headers',None)
    # Explicit changes replace equivalent general fields. Old records are not
    # migrated merely by opening them.
    for key,(field,words) in LINKS.items():
        term=words.split()[ord(choices[key])-65]
        if key in provided or key in overrides:
            if field in incoming:
                check(incoming[field]==term,'conflict '+field+' / '+key)
            incoming.pop(field,None)
            for bag in ('settings','origins'):
                old.get(bag,{}).pop(field,None)
                if field=='naming':
                    old.get(bag,{}).pop('naming_pattern',None)
    if 'headers' in incoming and '4.3' not in provided:
        data['4.3']=incoming['headers']
        choices['4.3'],why['4.3']='D','explicit'
    elif 'headers' in saved and '4.3' not in previous and '4.3' not in provided:
        data['4.3']=saved['headers']
        choices['4.3'],why['4.3']='D','saved'
    # A custom filename is validated as a relative basename by the renderer.
    if choices['4.4']=='D':
        incoming.pop('naming',None)
        incoming.pop('naming_pattern',None)
        for bag in ('settings','origins'):
            old.get(bag,{}).pop('naming',None)
            old.get(bag,{}).pop('naming_pattern',None)
    if why['7.1'] in ('explicit', 'imported'):
        req.setdefault('review_profile', 'custom')
    elif req.get('review_profile') in ('balanced', 'implicit'):
        choices['7.1'], why['7.1'] = 'C', 'explicit'
    result=resolve_base(req,clean,lang)
    if result['settings'].get('review')=='hybrid':
        if why['7.1']=='default':
            choices['7.1']='C'
        elif choices['7.1']!='C':
            check(False,'hybrid requires 7.1 C (parallel)')
    check(result['kind'] in ('light_novel','web_novel','novel'),'novel profile required')
    selected = {}
    fields = {field for field,_ in LINKS.values()} | {'naming_pattern','headers'}
    result['questions']=[q for q in result['questions'] if q['key'] not in fields]
    extra = []
    def assign(k,v,origin):
        result['settings'][k]=v
        result['origins'][k]='confirmed' if req.get('confirm') is True or origin in ('explicit','saved') else (
            'inferred' if origin=='imported' else 'default')
        result['provenance'][k]=origin
    def drop(k):
        for bag in ('settings','origins','provenance'):
            result[bag].pop(k,None)
    for key,(pt,en,default,options) in questions.items():
        code, origin = choices[key], why[key]
        labels = {chr(i+65):v[language] for i,v in enumerate(options)}
        if key in LINKS:
            field, words = LINKS[key]
            term = words.split()[ord(code)-65]
            if term!='-':
                assign(field,term,origin)
            else:
                drop(field)
        assign('ln:'+key,code,origin)
        if result['mode']=='advanced' and req.get('confirm') is not True and key not in provided and key not in previous:
            extra.append(dict(key='ln:'+key,prompt=(pt,en)[language],options=list(labels),labels=labels,
                              required=False,multiple=False,suggestion=code))
        if code in custom.get(key,()):
            item = data.get(key)
            if item is None or item=='':
                name='ln:detail:'+key
                result['pending'].append(name)
                result['questions'].append(dict(key=name,prompt=(pt,en)[language]+' — '+('modelo ou regra' if not language else 'template or rule'),options=[],required=True))
            else:
                check(isinstance(item,str) and item.isprintable() and item.strip() and len(item)<=500, 'detail '+key)
                if key in ('3.1','3.2'):
                    check(item.count('{text}')==1,'{text} required')
                if key=='4.4':
                    check(item.lower().endswith('.md') and not any(x in item for x in ('/','\\',':','..')), 'filename')
                    assign('naming_pattern',item,origin)
                selected[key]=item
                assign('ln:detail:'+key,item,'explicit' if key in templates else origin)
    if '4.3' in selected:
        assign('headers',selected['4.3'],why['4.3'])
    if choices['5.2']=='B' and choices['5.3']=='D':
        result['warnings'].append(('Sem intervenção, forneça arte já localizada ou resolva a pendência antes da entrega.',
                                   'Without intervention supply localized artwork or resolve before delivery.')[language])
    result['questions'].extend(extra)
    result.update(novel=choices,details=selected)
    if result['mode']=='advanced':
        result['menu']=catalog['menu'](choices,lang)
    # Rebuild the visible summary from the exact same choices as the renderer.
    titles=runpy.run_path(str(Path(__file__).with_name('setup_catalog.py')))['TITLES']
    omit=tuple('- '+titles[k][language]+' — ' for k in fields)
    lines=[line for line in result['summary'].splitlines() if not line.startswith(omit)]
    for k,code in choices.items():
        row=questions[k]
        lines.append(f"- {k} {row[language]} — {code}) {row[3][ord(code)-65][language]}"+
                     (' · '+selected[k] if k in selected else ''))
    result['summary']='\n'.join(lines)
    return result


if __name__=='__main__':
    import argparse
    argparse.ArgumentParser(description=__doc__).parse_args()
