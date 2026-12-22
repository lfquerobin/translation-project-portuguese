"""Aplique as opções 5.1–8.4 a uma unidade. Produz uma prévia, sem gravar a obra."""
import argparse
from copy import deepcopy
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote


# Apenas imagens em parágrafo próprio. Não mexa em exemplos de código.
IMAGE = re.compile(r'^( {0,3}!\[(?:\\.|[^\]\\])*\]\()(<[^>\n]+>|(?:[^()\s]|\([^()\n]*\))+)([ \t]*(?:"[^"\n]*")?\)[ \t]*)$')
OPTIONS = {'5.1':'ABCD','5.2':'ABCD','5.3':'ABCD','6.1':'ABC','6.2':'ABCD',
           '6.3':'ABC','7.1':'ABCD','7.2':'ABCD','7.3':'ABCD','7.4':'ABC',
           '8.1':'ABC','8.2':'ABC','8.3':'ABC','8.4':'ABC'}


def positive(v):
    return int(v) if re.fullmatch('[0-9]{1,9}', str(v)) and int(v) else None


def prior(c):
    """Apenas registros anteriores, com ordem verificável na mesma escala."""
    def earlier(row):
        if c.get('unit') and c['unit'] == row.get('unit'):
            return False
        old, now = [tuple(positive(d.get(k)) for k in ('volume','number')) for d in (row,c)]
        ordered = 'order' in c or 'order' in row
        if ordered:
            before, current = positive(row.get('order')), positive(c.get('order'))
            if not before or not current or before >= current:
                return False
        if 'volume' in row or 'number' in row:
            return all(old + now) and old < now
        return ordered
    return [row for row in c.get('memory', [])
            if isinstance(row, dict) and earlier(row)]


def valid_path(value):
    if not isinstance(value, str) or not value.strip():
        return False
    decoded = unquote(value).strip()
    return bool(decoded and not decoded.startswith('/') and
                not set(decoded.split('/')) & {'..', '.'} and
                not re.search(r'[<>:\\\x00-\x1f]', decoded))


def illustrations(c, md, pick, check, code):
    placement, mode, restore = pick('5.1'), pick('5.2'), pick('5.3')
    rows = c.get('illustrations') or [b for b in c.get('blocks', []) if b.get('kind') == 'image']
    modes = {'original':'A', 'localized':'B', 'caption':'C'}
    errors = {k:[] for k in ('5.1','5.2','5.3')}
    entries, gathered, assets, operations, lines = {}, [], [], [], []
    for row in rows:
        src = row.get('source')
        if not src and isinstance(row.get('text'), str):
            m = IMAGE.fullmatch(row['text'])
            src = m[2].strip('<>') if m else None
        if not valid_path(src) or src in entries:
            errors['5.1'].append('Fonte ausente ou duplicada.')
        else:
            entries[src] = row

    def render(src, row, left, right):
        if not valid_path(src):
            errors['5.1'].append('Caminho de imagem inválido.')
            return ''
        selected = row.get('mode') if mode == 'D' else mode
        op = modes.get(selected, selected) if row.get('has_text') is not False else 'A'
        path, caption, action = src, '', 'none'
        if op == 'B':
            path = row.get('localized')
            complex_edit = row.get('complex') or row.get('restoration') in ('structural','complex')
            ready = row.get('prelocalized') is True and row.get('approved') is True
            if not ready and (restore == 'D' or (restore == 'A' and complex_edit)):
                errors['5.3'].append('Intervenção incompatível em ' + src)
            if restore == 'C' and complex_edit and row.get('approved') is not True:
                errors['5.3'].append('Aprovar a intervenção em ' + src)
            if not ready:
                action = 'structural' if restore == 'B' or complex_edit else 'conservative'
            if not valid_path(path) or unquote(path).strip() == unquote(src).strip():
                errors['5.2'].append('Falta a cópia localizada de ' + src)
                path = src
        elif op == 'C':
            caption = (row.get('caption') or '').strip()
            if not caption:
                errors['5.2'].append('Falta a tradução abaixo de ' + src)
        elif op != 'A':
            errors['5.2'].append('Escolher o tratamento de ' + src)
        operations.append(dict(source=src, image=path, mode=op, restoration=action, caption=caption))
        url = '<' + path + '>' if re.search(r'[ ()]',path) else path
        block = left + url + right + ('\n\n' + caption if caption else '')
        if placement == 'A':
            return block
        if placement == 'D':
            name = re.sub(r'[^\w. -]', '_', Path(path).name)
            dst = f'illustrations/{code}-{len(assets)+1:03d}-{name}'
            assets.append(dict(source=path, destination=dst, caption=caption))
        else:
            gathered.append(block)
        return ''

    fence = None
    seen = set()
    for raw in md.splitlines(keepends=True):
        line = raw.rstrip('\r\n')
        mark = re.match(r'^ {0,3}(`{3,}|~{3,})', line)
        if mark:
            if fence is None:
                fence = mark[1]
            elif mark[1].startswith(fence) and not line[mark.end():].strip():
                fence = None
        m = None if fence else IMAGE.fullmatch(line)
        if m:
            src = m[2].strip('<>')
            seen.add(src)
            block = render(src, entries.get(src, {}), m[1], m[3])
            if block:
                if operations[-1]['image'] == src and not operations[-1]['caption']:
                    block = line
                lines.append(block + raw[len(line):])
        else:
            lines.append(raw)
    for src, row in entries.items():
        if src not in seen:
            errors['5.1'].append('Indicar a posição de ' + src)
    def emit(key, **data):
        check(key, '; '.join(errors[key]), **data)
    group = '\n\n'.join(gathered)
    emit('5.1', placement={'A':'original','B':'volume_start','C':'volume_end','D':'folder'}[placement],
         volume_start=group if placement=='B' else '', volume_end=group if placement=='C' else '',
         assets=assets)
    emit('5.2', images=operations)
    emit('5.3', policy={'A':'conservative','B':'structural','C':'approval','D':'none'}[restore],
         interventions=[i for i in operations if i['restoration']!='none'])
    return md if any(errors.values()) else ''.join(lines)


def flow(choices, details, chapter):
    """Gere Markdown e planos de trabalho. Só a confirmação externa libera uma gravação."""
    if not all(isinstance(v, dict) for v in (choices, details, chapter)):
        raise ValueError('choices, details e chapter devem ser objetos')
    c = deepcopy({k:v for k,v in chapter.items() if k != 'memory'})
    md = c.get('markdown','')
    for key in ('illustrations','divergences','ambiguities','decisions','terms','questions'):
        rows = c.get(key, [])
        if not isinstance(rows,list) or not all(isinstance(v,dict) for v in rows):
            raise ValueError(key + ' deve ser uma lista de objetos')
    if not isinstance(chapter.get('memory',[]),list):
        raise ValueError('memory deve ser uma lista')
    if not isinstance(md, str):
        raise ValueError('markdown deve ser texto')
    checks, decisions, blockers = [], {}, []
    defaults = dict(zip(OPTIONS,'ABBAAADABBAAAA'))

    def pick(key):
        v = choices.get(key, defaults[key])
        if not isinstance(v,str) or len(v)!=1 or v not in OPTIONS[key]:
            raise ValueError('Alternativa inválida em ' + key)
        return v

    def check(key, error='', **data):
        status = 'blocked' if error else 'ok'
        checks.append(dict(id=key, choice=pick(key), status=status, message=error or 'Aplicada'))
        decisions[key] = data
        if error:
            blockers.append(key + ' ' + error)

    vol, num = positive(c.get('volume')), positive(c.get('number'))
    code = f'V{vol:02d}-C{num:02d}' if vol and num else ''
    scope = dict(unit=c.get('unit',code), volume=vol, number=num, current_only=True)
    md = illustrations(c, md, pick, check, code)

    divergences = c.get('divergences',[])
    relevant = [d for d in divergences if d.get('relevant',True)]
    policy = pick('6.1')
    pending = [d for d in relevant if not d.get('decision')] if policy=='B' else []
    error = 'Decidir divergências relevantes.' if pending else ''
    if any(not d.get('ja') or not d.get('en') for d in divergences):
        error = 'Faltam os dois trechos para o cotejo.'
    check('6.1', error, primary='ja', investigate=relevant if policy=='A' else [],
          ask=pending, report=divergences if policy=='C' else [])

    policy = pick('6.2')
    own, supplied, official = (c.get(k,{}) for k in ('own_glossary','glossary','official'))
    if any(not isinstance(d,dict) for d in (own,supplied,official)):
        raise ValueError('Glossários devem mapear termo para tradução.')
    base = {'A':own,'B':supplied,'C':official,'D':{**official,**supplied,**own}}[policy]
    conflicting = {}
    if policy=='D':
        for key in list(base):
            values = [d[key] for d in (own,supplied,official) if key in d]
            if len(set(values))>1:
                conflicting[key] = values
                base.pop(key, None)
    missing = (policy=='B' and 'glossary' not in c or policy=='C' and not official or
               policy=='D' and sum(bool(g) for g in (own,supplied,official))<2)
    error = 'Faltam referências terminológicas.' if missing else ''
    check('6.2', 'Resolver termos conflitantes.' if conflicting else error,
          references=base, conflicts=conflicting, advisory=policy=='C')

    ambiguous = c.get('ambiguities',[])
    policy = pick('6.3')
    ask = [a for a in ambiguous if a.get('affects_meaning',True) and not a.get('decision')]
    check('6.3', 'Esclarecer ambiguidade.' if policy=='B' and ask else '',
          preserve=[a.get('text') for a in ambiguous if not a.get('decision')],
          ask=ask if policy=='B' else [], alternatives=ambiguous if policy=='C' else [])

    questions = c.get('questions',[])
    policy = pick('7.4')
    unresolved = [q for q in questions if not q.get('decision') or
                  (policy=='C' and not (q.get('evidence') or q.get('approved') is True))]
    ask = [q for q in unresolved if policy!='B' or q.get('significant',True)]
    resolved = [q for q in questions if q not in unresolved]
    important = c.get('important') or relevant or any(a.get('affects_meaning') for a in ambiguous)
    policy = pick('7.1')
    if policy=='D':
        policy = 'B' if c.get('complex') or important or ask else 'A'
    roles = {'A':['translator'], 'B':['translator','terminology','review'],
             'C':['independent_a','independent_b','compare']}[policy]
    check('7.1', tasks=[dict(unit=scope['unit'],role=r) for r in roles],
          isolated=policy=='C', compare_after_freeze=policy=='C')

    policy = pick('7.2')
    approval = {'A':True,'B':c.get('end_volume') is True,'C':bool(important or any(q.get('significant',True) for q in questions)),'D':False}[policy]
    error = 'Revisão final obrigatória.' if c.get('reviewed') is not True else ''
    if approval and c.get('approved') is not True:
        error += ' Aguardar aprovação.'
    check('7.2', error.strip(), required=approval, final_review=True)

    records = c.get('decisions',[])
    source = c.get('source')
    policy = pick('7.3')
    report = {'A':None, 'B':dict(decisions=[d.get('text') for d in records if d.get('relevant',True)],
                                 unresolved=len(unresolved)),
              'C':dict(decisions=records, questions=questions, divergences=divergences,
                       ambiguities=ambiguous, scope=scope.copy()),
              'D':dict(original=source,translation=md)}[policy]
    check('7.3', 'Falta o texto original para comparar.' if policy=='D' and not source else '',
          report=report)
    check('7.4', 'Responder às dúvidas.' if ask else '', ask=ask,
          deferred=[q for q in unresolved if q not in ask], log=resolved if pick('7.4')=='C' else [])

    policy = pick('8.1')
    glossary = dict(supplied if policy=='C' else (own if pick('6.2')=='C' else base))
    updates, proposals = {}, []
    for term in c.get('terms',[]):
        k,v = term.get('source'),term.get('target')
        if not k or not v or k in conflicting or (k in glossary and glossary[k]!=v):
            proposals.append(term)
        elif k not in glossary:
            if policy=='B' and term.get('approved') is not True:
                proposals.append(term)
            else:
                updates[k] = glossary[k] = v
    error = 'Aprovar ou resolver termos pendentes.' if proposals else ''
    if policy=='C' and 'glossary' not in c:
        error = 'Fornecer glossário.'
        proposals, updates, glossary = c.get('terms',[]), {}, {}
    check('8.1', error, glossary=glossary, updates=updates, proposals=proposals)

    policy = pick('8.2')
    selected = [d for d in records if policy=='C' or
                (d.get('relevant',True) if policy=='A' else d.get('exception'))]
    check('8.2', log=selected, group=scope['unit'] if policy=='C' else None)
    policy, version = pick('8.3'), positive(c.get('version',1))
    stamp = ''
    if policy=='B':
        stamp = '-' + date.fromisoformat(c['date']).isoformat() if 'date' in c else '-' + date.today().isoformat()
    if version and (policy=='A' or policy=='B' and version>1):
        stamp += f'-v{version:03d}'
    valid = bool(code and version)
    check('8.3', '' if valid else 'Conferir volume, capítulo e versão.',
          mode={'A':'numbered','B':'dated','C':'current'}[policy],
          filename=code+stamp+'.md' if valid else None, overwrite=policy=='C',
          history=code+'.history.jsonl' if code and policy=='C' else None,
          sha256=sha256(md.encode()).hexdigest())

    policy = pick('8.4')
    memory, requests = [], []
    for row in prior(chapter):
        if row.get('selected') is True or (policy=='A' and row.get('relevant') is True):
            memory.append(deepcopy(row))
        elif policy=='C' and row.get('relevant') is True:
            if row.get('authorized') is True:
                memory.append(deepcopy(row))
            else:
                requests.append(row.get('id',row.get('unit')))
    check('8.4', 'Autorizar consulta adicional.' if requests else '',
          requests=requests, retrieved=len(memory))
    scope['advance'] = not blockers
    return dict(markdown=md, checks=checks, decisions=decisions,
                blockers=blockers, scope=scope, memory=memory)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('input', nargs='?', default='-',
                     help='Arquivo JSON com choices, details e chapter. Use - para stdin.')
    path = cli.parse_args(argv).input
    try:
        raw = sys.stdin.read() if path == '-' else Path(path).read_text(encoding='utf-8-sig')
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError('O pedido deve ser um objeto JSON.')
        result = flow(data['choices'], data.get('details', {}), data['chapter'])
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, TypeError, OSError, KeyError) as exc:
        cli.error(str(exc))


if __name__ == '__main__':
    # Isolated Python ignores PYTHONUTF8 on redirected Windows streams.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors=stream.errors)
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8-sig")
    main()
