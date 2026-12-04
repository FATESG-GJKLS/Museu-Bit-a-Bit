"""Uma visita independente por navegador. As ações alteram apenas o estado em Python."""
from .exhibits import ROOMS, ROOM_ORDER, room_kind, Mistake, initial, choices, play
from .model import Eniac, Loom, PATTERN, TASKS

def fresh(room):
    if room==1: return Loom().export()
    if room==2: return Eniac().export()
    return initial(room_kind(room))

def new_visit(legacy=None):
    legacy=legacy or {}
    saves=[Loom.restore(legacy.get("loom")),Eniac.restore(legacy.get("eniac"))]
    stamps=legacy.get("stamps",[])
    return dict(page="home",room=1,states=[g.export() for g in saves]+[fresh(i) for i in range(3,len(ROOMS)+1)],
                stamps=[i for i,g in enumerate(saves,1) if g.complete or isinstance(stamps,list) and i in stamps],
                finished=[i for i,g in enumerate(saves,1) if g.complete],
                large=legacy.get("large_text") is True,contrast=False,quiet=True,
                hint="",focus="map",source="home")

def unlocked(v, room):
    return all(i in v["stamps"] for i in range(1, room))

def migrate(v):
    if len(v["states"]) == 6:
        old_ballot = v["states"][5]
        had_ballot = "votes" in old_ballot
        ballot = initial(5)
        if had_ballot:
            ballot["votes"] = ["99", "98"][:len(old_ballot["votes"])]
        network = initial(6)
        v["states"][4:] = [ballot, network, initial(7)]
        for key in ("finished", "stamps"):
            old = v[key]
            v[key] = sorted([i for i in old if i < 5] + ([5] if had_ballot and 6 in old else []) + ([6] if 5 in old else []))
        if v["room"] >= 5:
            v.update(room=5,page="map",focus="room/4",hint="")
    if len(v["states"]) == 7:
        if "turns" not in v["states"][5]:
            v["states"][5] = initial(6)
        old_states = v["states"]
        v["states"] = [old_states[k-1] if k <= 7 else initial(k) for k in ROOM_ORDER]
        for key in ("finished", "stamps"):
            v[key] = sorted(ROOM_ORDER.index(i)+1 for i in v[key] if i in range(1, 8))
        v["room"] = ROOM_ORDER.index(v["room"])+1
        if v["page"] == "map":
            v["focus"] = f'room/{v["room"]-1}' 
    if len(v["states"]) == 9 and "votes" in v["states"][6] and "turns" in v["states"][7]:
        v["states"][6], v["states"][7] = v["states"][7], v["states"][6]
        swap = {7: 8, 8: 7}
        for key in ("finished", "stamps"):
            v[key] = sorted(swap.get(i, i) for i in v[key])
        v["room"] = swap.get(v["room"], v["room"])
        if v["page"] == "map":
            v["focus"] = f'room/{v["room"]-1}'
    if len(v["states"]) == 9 and "mem" not in v["states"][4]:
        v["states"][4] = initial(9)
        if 5 in v["finished"] and 5 not in v["stamps"]:
            v["finished"].remove(5)
    if len(v["states"]) == 9:
        v["states"].append(initial(10))
    if len(v["states"]) == 10 and "assign" not in v["states"][9]:
        v["states"][9] = initial(10)
        if 10 in v["finished"] and 10 not in v["stamps"]:
            v["finished"].remove(10)
    if v["page"]=="guide" and "guide_from" not in v:
        v.update(page="intro",hint="")
    if v["page"]=="passport" or (v["page"]=="complete" and len(v["stamps"])<len(ROOMS)) or not unlocked(v,v["room"]):
        v.update(page="map",room=next((i for i in range(1,len(ROOMS)+1) if i not in v["stamps"]),len(ROOMS)),hint="")
        v["focus"] = f'room/{v["room"]-1}' 
    if v["page"]=="settings" and v.get("source") not in ("home","map","intro","learn","complete"):
        v["source"]="map"
    v.pop("notes",None)

def action(v,cmd):
    page=v["page"]
    room=v["room"]
    state=v["states"][room-1]
    key,_,arg=cmd.partition("/")
    idx=int(arg) if arg.isascii() and arg.isdigit() and len(arg)<3 else -1
    v["focus"]=""
    v["mistake"]=False
    if key=="talk" and page in ("game","intro"):
        v.update(page="guide",guide_from=page,hint="")
    elif key=="resume" and page=="guide":
        v.update(page=v["guide_from"],hint="",focus="talk")
    elif key=="map":
        v.update(page="map",hint="",focus=f"room/{room-1}")
    elif key=="complete" and len(v["stamps"])==len(ROOMS):
        v.update(page="complete",hint="",focus="map")
    elif key=="settings" and page in ("home","map","intro","learn","complete"):
        v.update(page="settings",source=page,hint="")
    elif key=="reset" and page in ("settings","complete"):
        v.update(page="reset",reset_from=page,focus="cancel",hint="")
    elif key=="cancel" and page=="reset":
        back=v.get("reset_from","settings")
        if back=="complete" and len(v["stamps"])<len(ROOMS):
            back="map"
        v.update(page=back,focus="reset")
    elif key=="erase" and page=="reset":
        v.clear()
        v.update(new_visit())
        v["hint"]="Visita reiniciada."
    elif key=="return" and page=="settings":
        v.update(page=v["source"],hint="")
    elif page=="settings" and key in ("large","contrast","quiet"):
        v[key]=not v[key]
        v["focus"]=key
    elif page=="map" and key=="room" and 0<=idx<len(ROOMS):
        if unlocked(v,idx+1):
            v.update(room=idx+1,page="intro",hint="")
        else:
            v.update(hint=f"Para abrir esta porta, carimbe as salas anteriores.",focus=cmd)
    elif page=="intro" and key=="start":
        if room in v["finished"]:
            v["page"]="result"
        else:
            v["page"]="game"
    elif page=="intro" and key=="replay" and room in v["stamps"]:
        v["states"][room-1]=fresh(room)
        if room in v["finished"]:v["finished"].remove(room)
        v.update(page="game",hint="")
    elif page=="result" and key=="learn":
        v.update(page="learn",hint="")
    elif page=="learn" and key=="stamp":
        if room not in v["stamps"]: v["stamps"].append(room)
        if len(v["stamps"])==len(ROOMS):
            v.update(page="complete",focus="map",hint="")
        else:
            v.update(page="map",focus=f"room/{min(room,len(ROOMS)-1)}",
                     hint=f"Selo da sala {room:02} conquistado. A porta {room+1:02} está aberta.")
    elif page=="game" and key=="pick":
        if room==1 and 0<=idx<30:
            model=Loom.restore(state)
            model.cursor=idx
            outcome,msg=model.interact()
            v["mistake"]=outcome=="hint"
            done=model.complete
            next_choice=model.cursor
        elif room==2 and 0<=idx<5:
            model=Eniac.restore(state)
            model.station=idx
            outcome,msg=model.interact()
            v["mistake"]=outcome=="hint"
            done=model.complete
            next_choice=idx
        elif room>=3 and 0<=idx<len(choices(room_kind(room),state)):
            kind = room_kind(room)
            done,msg=play(kind,state,idx)
            v["mistake"]=isinstance(msg,Mistake)
            next_choice=0 if done else min(idx,len(choices(kind,state))-1)
        else: return
        if room<3: v["states"][room-1]=model.export()
        v.update(hint=msg,focus=f"pick/{next_choice}")
        if done:
            if room not in v["finished"]:
                v["finished"].append(room)
            v.update(page="result",focus="learn",hint="")
