"""Vistas semânticas da exposição. Os botões funcionam também como alvos de varredura."""
from .pocket import room_map, field, sprite
from .exhibits import illustration, HISTORY
from html import escape
from urllib.parse import quote
from hashlib import md5
from .exhibits import ROOMS, PARTS, CHECKS, choices
from .model import PATTERN, PANEL_NAMES, TABLE, Eniac

def button(cmd,label,inside=None,cls=""):
    return f'<button data-act="{cmd}" aria-label="{escape(label,quote=True)}" class="{cls}">{inside or escape(label)}</button>'

def art(i):
    return f'<img class="pixel" src="{illustration(i)}" alt="">'

def tag(t): return f'<span class="tag">{t}</span>'

def photo(file,caption,i):
    if not file:
        return f'<figure class="photo">{art(i)}<figcaption>{caption}</figcaption></figure>'
    file=file.replace(" ","_")
    digest=md5(file.encode()).hexdigest()
    path=quote(file)
    src=f'https://upload.wikimedia.org/wikipedia/commons/thumb/{digest[0]}/{digest[:2]}/{path}/330px-{path}'
    if file in ("Jacquard.loom.cards.jpg","Two_women_operating_ENIAC.gif"):
        src=f'https://upload.wikimedia.org/wikipedia/commons/{digest[0]}/{digest[:2]}/{path}' 
    return (f'<figure class="photo"><img src="{src}" data-fallback="{illustration(i)}" alt="{caption}">'
            f'<figcaption>{caption}</figcaption></figure>')

def board(room,s,done):
    def pick(i,label,inside=None,cls=""):return button(f"pick/{i}",label,inside,cls)
    if room==1:
        def grid(model):
            cells=[]
            for r,row in enumerate(PATTERN if model else s["cells"]):
                for c,val in enumerate(row):
                    symbol="●" if val else "·"
                    cls="hole" if val else "blank"
                    label=f'Linha {r+1}, coluna {c+1}: '+("furada" if val else "fechada")
                    if model or done:cells.append(f'<span class="{cls}" aria-label="{label}">{symbol}</span>')
                    else:cells.append(pick(r*6+c,label,symbol,cls))
            return '<div class="grid6">'+"".join(cells)+'</div>'
        n=sum(tuple(row)==target for row,target in zip(s["cells"],PATTERN))
        return f'<b>{n} / 5 linhas tecidas</b><div class="looms"><section><h3>Modelo</h3>{grid(True)}</section><section><h3>Seu cartão</h3>{grid(False)}</section></div><p>● furo aberto &nbsp; · posição fechada</p>'
    if room==2:
        m=Eniac.restore(s)
        if done:return '<h3>Saída da impressora</h3><table><tr><th>Entrada</th><th>Resultado</th></tr>'+''.join(f'<tr><td>{t}</td><td>{n}</td></tr>' for t,n in TABLE)+'</table>'
        panels=[]
        for i,name in enumerate(PANEL_NAMES):
            inside=f'<img src="/assets/sprites/eniac_panel.png" alt=""><strong>{i+1} · {name.title()}</strong>'
            if i==0:inside+=f'<small>Válvula {"acesa" if m.step else "apagada"}</small>'
            if i==1:inside+=f'<small>Chave em {m.knob}</small>'
            if i==2 and m.step>=3:inside+='<small>Cabo A saiu</small>'
            if i==3 and m.step>=4:inside+='<small>Cabo A ligado</small>'
            if i==4 and m.step>=6:inside+='<small>Cabo B ligado</small>'
            if i==m.task[0]:inside+='<small>Próximo passo</small>'
            if i==m.station:inside+='<small>Você está aqui</small>'
            panels.append(pick(i,name,inside,"panel target" if i==m.task[0] else "panel"))
        return tag(f'Etapa {m.step+1} de 7 · Chave em {m.knob}')+f'<h3>{m.task[1]}</h3><p>Betty · {m.task[2]}</p><div class="panels">{"".join(panels)}</div>'
    if room==3:
        n=sum(s["modules"])
        size=1 if s["chip"] else 12-2*n
        energy=1 if s["chip"] else 16-3*n
        def meter(label,num,total):return f'<label>{label} · {num}/{total}<meter value="{num}" max="{total}">{num}</meter></label>'
        def rack(modules,chip=False):
            pieces='<span class="ic">CI</span>' if chip else ''.join(
                '<span class="transistor" title="Transistor"></span>' if transistor else
                '<img src="/assets/sprites/tube_on.png" alt="Válvula">' for transistor in modules)
            return f'<div class="rack">{pieces}</div>'
        initial=rack([0]*4)+meter("Espaço",12,12)+meter("Energia",16,16)
        current=rack(s["modules"],s["chip"])+meter("Espaço",size,12)+meter("Energia",energy,16)
        display=f'<div class="compare"><section><h3>Antes · 4 válvulas</h3>{initial}</section><section><h3>Agora · {"1 chip" if s["chip"] else str(n)+" transistores"}</h3>{current}</section></div><p>Escala ilustrativa de tamanho e consumo.</p>'
    elif room==4:
        lines="".join(f'<li>{"✓" if i in s["parts"] else "○"} {p}</li>' for i,p in enumerate(PARTS))
        screen="BEM-VINDO AO MICRO!" if s["on"] else "AGUARDANDO ENERGIA"
        display=f'<div class="computer"><samp>{screen}</samp></div><ul class="inventory">{lines}</ul>'
        if not done:display+='<h3>'+("Chave de energia" if len(s["parts"])==4 else "Escolha o encaixe" if s["hand"] is not None else "Prateleira de peças")+'</h3>'
    elif room==6:
        display='<section class="shipment"><h3>Arquivo entregue</h3><p>PC de origem → Roteador → Servidor → PC de destino</p></section>'
    elif room==7:
        logs="".join(f"<li>{check[3]}</li>" for check in CHECKS[:s["tested"]])
        display=f'<section class="shipment"><h3>Laudo do smartphone</h3><ul>{logs}</ul></section>'
    else:
        blank = "<br>Branco · 1 registro" if "branco" in s["votes"] else ""
        display=f'<div class="ballotscreen"><h3>Boletim do ensaio</h3><p>Tear · 1 registro<br>Chip · 1 registro{blank}</p><b>Total conferido: {len(s["votes"])}</b></div>'
    if done:return display
    buttons=[]
    for i,name in enumerate(choices(room,s)):
        if room==3 and not all(s["modules"]):name+=" · "+("transistor" if s["modules"][i] else "válvula")
        buttons.append(pick(i,name))
    return display+'<div class="choices">'+"".join(buttons)+'</div>'

def render(v):
    page=v["page"]
    i=v["room"]
    r=ROOMS[i-1]
    count=len(v["stamps"])
    badge=tag(f'Sala {i:02} &nbsp; / &nbsp; {r.era}')
    title=f'{badge}<h1>{r.game}</h1>'
    if page=="home":
        body='<div class="hero"><div>'+tag("Exposição permanente · História da computação")+'<h1>Museu<br>Bit a Bit<span>.</span></h1><p>Do tear de cartões ao smartphone, descubra o que muda quando o hardware muda.</p>'+button("map","Entrar no museu →",cls="primary")+'</div><div class="heroart">'+'<img class="title-scene" src="/assets/web/galeria.webp" alt="Galeria com tear, painéis de válvulas, micro de mesa e urna eletrônica.">'+'</div></div>'
    elif page=="guide":
        heading,importance,brazil=HISTORY[i-1]
        body=(badge+f'<div class="dialog">{sprite("guia")}<section><h2>{heading}</h2><p>{importance}</p>'
              f'<h3>No Brasil</h3><p>{brazil}</p></section></div>'+button("resume","Voltar à bancada" if v["guide_from"]=="game" else "Voltar à sala"))
    elif page=="map":
        body=tag(f"Visita · {count}/{len(ROOMS)} selos")+f'<h1>Corredor das invenções</h1>'+room_map(v)
    elif page=="settings":
        body=tag("Preferências da visita")+'<h1>Configurações</h1><p>Use as setas para escolher e espaço para interagir. Por toque, você também pode escolher diretamente.</p><fieldset class="accessbox"><legend>Acessibilidade</legend><div class="choices">'
        for key,label in [("large","Texto ampliado"),("contrast","Alto contraste"),("quiet","Reduzir animações")]:
            body+=button(key,label+(" · ligado" if v[key] else " · desligado"))
        body+='</div></fieldset><div class="settingsactions">'+button("return","Voltar")+button("reset","Reiniciar toda a visita")+'</div>'
    elif page=="reset":
        body=('<h1>Reiniciar a visita?</h1><p>Você perderá os selos, o progresso das sete salas e as preferências deste navegador.</p>'
              +button("cancel","Manter minha visita")+button("erase","Apagar e recomeçar"))
    elif page=="intro":
        body=f'<div class="intro">{art(i)}<div>{title}<p>{r.mission}</p></div></div>'
        body+=button("start","Ver resultado" if i in v["finished"] else "Jogar →",cls="primary")
        if i in v["stamps"]:body+=button("replay","Jogar de novo")
    elif page in ("result","game"):
        done=page=="result"
        state=v["states"][i-1]
        stage=board(i,state,True) if done else field(i,state)
        body=title+f'<p>{r.mission}</p><div class="work">{stage}</div>' 
        if done:body+=button("learn","Concluir",cls="primary")
    else:
        heading,importance,brazil=HISTORY[i-1]
        timeline="".join(f'<dt>{year}</dt><dd>{event}</dd>' for year,event in r.events)
        body=(badge+f'<h1>{r.title}</h1><div class="story"><section><h2>{heading}</h2><p>{importance}</p>'
              f'<h2>No Brasil</h2><p>{brazil}</p><dl>{timeline}</dl></section>'
              +photo(r.photo,r.caption,i)+'</div>'+button("stamp","Carimbar selo",cls="primary"))
    if v["hint"]:
        mistake = page=="game" and v.get("mistake")
        style = "hint mistake" if mistake else "hint"
        prefix = "<strong>Tente de novo.</strong> " if mistake else ""
        body+=f'<p class="{style}" role="status">{prefix}{escape(v["hint"])}</p>'
    if page in ("intro","game"):
        body+=button("talk","Conversar com a guia",sprite("guia")+"Conversar com a guia","guidebtn")
    if page in ("intro","game","result","learn"):
        body+='<nav>'+button("map","Voltar ao corredor")+'</nav>'
    return body
