"""Catálogo e regras das dez salas da exposição."""
from dataclasses import dataclass
from . import network
from . import brazilian
from . import robot

class Mistake(str):
    """Dica de recuperação para uma tentativa incorreta."""

@dataclass(frozen=True)
class Room:
    era: str
    title: str
    game: str
    mission: str
    lesson: str
    events: tuple
    photo: str
    caption: str

ROOMS = [
    Room("1804", "Engrenagens e cartões", "Tear de Cartões",
         "Perfure o cartão para tecer a estampa do modelo.",
         "Cada furo comanda um fio. Lidas em sequência, as linhas do cartão transformam instruções em tecido.",
         (("1642","Pascal cria uma calculadora de engrenagens."),("1804","O tear de Jacquard usa cartões para controlar os fios."),("1843","Ada Lovelace publica um algoritmo para a Máquina Analítica de Babbage.")),
         "Jacquard.loom.cards.jpg","Cartões de um tear Jacquard no museu de Manchester."),
    Room("1945","A era das válvulas","Operador do ENIAC",
         "Prepare os painéis do ENIAC e imprima a tabela numérica.",
         "Para mudar o cálculo, as programadoras precisavam alterar cabos e chaves. A saída desta simulação segue a regra 2 × entrada + 1.",
         (("1945","O ENIAC fica pronto com cerca de 18 mil válvulas."),("1946","Seis matemáticas participam da programação do ENIAC, apresentado ao público.")),
         "Two women operating ENIAC.gif","Betty Jennings e Frances Bilas nos painéis do ENIAC."),
    Room("1947","Transistores e chips","Encolhe-Máquina",
         "Troque as válvulas mais quentes por transistores, grave as trilhas no silício e integre em um chip.",
         "O transistor ocupa menos espaço e esquenta bem menos que a válvula. O circuito integrado grava componentes e trilhas na mesma pastilha.",
         (("1947","Uma equipe do Bell Labs demonstra o transistor."),("1951","O UNIVAC I começa a ser usado nos Estados Unidos."),("1958–1959","Kilby e Noyce desenvolvem versões do circuito integrado."),("1964","A família IBM System/360 oferece computadores compatíveis.")),
         "A replica of the first working transistor.jpg","Réplica do primeiro transistor de contato pontual."),
    Room("1961","O computador didático brasileiro","Painel binário do Zezinho",
         "Acione as oito chaves para representar cada valor em binário.",
         "Cada bit tem peso posicional. Chaves e lâmpadas ajudam a visualizar como um número é representado em binário.",
         (("1961","Estudantes do ITA constroem o computador didático Zezinho."),),
         "Instituto Tecnológico de Aeronáutica (ITA) main street.JPG", "Instituto Tecnológico de Aeronáutica (ITA), em São José dos Campos, onde o Zezinho foi construído em 1961."),
    Room("1972","O computador nacional","Memória do Patinho Feio",
         "Carregue as três fitas na memória e execute 5 + 3 passo a passo.",
         "Em um computador de programa armazenado, instruções e dados ficam na memória e são executados em sequência.",
         (("1972","O Patinho Feio é apresentado na Escola Politécnica da USP, com memória de ferrite de 4 KB."),),
         "Antonio Hélio Guerra Vieira e o Computador Patinho Feio.jpg", "O professor Antonio Hélio Guerra Vieira ao lado do Patinho Feio na Poli-USP (1972)."),
    Room("1977","O computador pessoal","Monte seu Micro",
         "Arraste cada peça até o encaixe certo na placa-mãe e ligue o micro.",
         "O processador executa instruções. A memória guarda dados em uso. Teclado e monitor permitem conversar com a máquina.",
         (("1971","O microprocessador Intel 4004 reúne a CPU em um chip."),("1977","Micros como o Apple II chegam às casas e escolas."),("1981","A IBM lança o PC que inspira uma família de compatíveis.")),
         "IBM PC 5150 (1).jpg","Um IBM PC 5150 em exposição."),
    Room("1990","Os equipamentos da rede","Rota dos roteadores",
         "Gire os cabos para ligar o PC de origem ao destino pelo servidor.",
         "Cada enlace liga dois equipamentos. No cruzamento, o roteador escolhe por qual conexão o pacote segue.",
         (("1969","A ARPANET conecta seus primeiros computadores."),("1990","Tim Berners-Lee coloca no ar o primeiro servidor Web em uma estação NeXT."),("1992","O backbone da RNP interliga instituições brasileiras.")),
         "First Web Server.jpg","Estação NeXT que serviu as primeiras páginas da Web."),
    Room("1996","O terminal de votação brasileiro","Urna do Museu",
         "Registre dois votos de teste e um em branco, depois confira o boletim.",
         "O teclado recebe a entrada, o visor permite conferi-la e a memória conserva o registro confirmado.",
         (("1996","A urna eletrônica estreia em parte dos municípios brasileiros."),("2000","A votação eletrônica alcança todo o eleitorado.")),
         "Urna Eletrônica Brasileira.jpg","Urna eletrônica brasileira com visor e teclado."),
    Room("2007","O computador de bolso","Por dentro do Smartphone",
         "Toque no componente interno que responde a cada teste.",
         "Sensores transformam luz e movimento em dados. A bateria alimenta o conjunto e o armazenamento conserva os arquivos.",
         (("2007","A Apple apresenta o iPhone, reunindo telefone, acesso à internet e música em um smartphone."),("Captura","A câmera converte a luz em sinais elétricos."),("Gravação","A memória flash mantém a foto mesmo com o aparelho desligado.")),
         "IPhone First Generation.jpg", "Primeira geração do iPhone (2007), marco dos smartphones modernos."),
    Room("2020","Robôs autônomos","Rota do Robô",
         "Monte a sequência de setas para levar o robô até a base.",
         "Robôs autônomos combinam sensores, processadores embarcados e motores para planejar rotas e evitar obstáculos sozinhos.",
         (("2012","Sensores LiDAR e câmeras de profundidade tornam a navegação autônoma mais precisa."),("2020","Robôs autônomos móveis passam a atuar em fábricas, hospitais, entregas e exploração espacial."),("Hoje","Hardware embarcado une sensores, bateria e IA para agir no mundo físico em tempo real.")),
         "Spot by Boston Dynamics.jpg", "Robô autônomo Spot, da Boston Dynamics, equipado com câmeras e sensores de ambiente."),
]
# Identificadores estáveis para preservar as regras e os estilos originais.
ROOM_ORDER = (1, 2, 3, 8, 9, 4, 6, 5, 7, 10)

def room_kind(room):
    return ROOM_ORDER[room - 1]

TUBE_TEMPS = (72, 96, 64, 88)
WAFER_BLOCKS = (
    ("chave", "Chave", "Transistor comuta 0 e 1"),
    ("saida", "Saída", "Entrega o sinal processado"),
    ("energia", "Energia", "Alimenta o circuito"),
    ("entrada", "Entrada", "Recebe o sinal elétrico"),
)
WAFER_ORDER = (2, 3, 0, 1)
PARTS = ["Processador","Memória","Teclado","Monitor"]
SLOTS = ["Soquete da CPU","Banco de RAM","Entrada de teclado","Saída de vídeo"]
SLOT_ORDER = (2, 3, 1, 0)
BALLOTS = ("99", "98", "branco")
PHONE = ("Câmera", "Memória flash", "Bateria", "Acelerômetro")
CHECKS = (
    ("Alimentação", "A bancada retirou o cabo USB. Qual peça mantém o aparelho ligado?", 2, "O aparelho recebeu energia da bateria."),
    ("Captura", "Aponte o componente que converte a luz da vitrine em dados para a fotografia.", 0, "O sensor da câmera capturou a imagem."),
    ("Rotação", "O visitante virou o aparelho de lado. Qual sensor percebe a mudança de orientação pela gravidade?", 3, "O acelerômetro mediu a direção da gravidade."),
    ("Gravação", "Guarde a foto para a próxima visita, mesmo depois de desligar o aparelho.", 1, "A foto ficou gravada na memória flash."),
)
HISTORY = (
    ("Sem remontar o tear", "Uma nova sequência de cartões produzia outra estampa no mesmo mecanismo. Isso tornava um desenho complexo repetível.", "No censo brasileiro de 1920, separadoras e tabuladoras liam registros perfurados para contar pessoas. No tear, o furo comandava um fio; no censo, representava um dado. Décadas depois, o IBGE usou o UNIVAC 1105 na apuração do censo de 1960."),
    ("Calcular com eletrônica", "Válvulas comutavam sinais muito mais depressa que peças mecânicas. Preparar os painéis ainda dava trabalho, mas a máquina podia repetir o cálculo com muitas entradas.", "O mesmo ganho de escala teve valor no Brasil. Ao processar dados do censo de 1960 com um computador de grande porte, o IBGE pôde mecanizar operações sobre uma população inteira."),
    ("Do armário à pastilha", "Transistores dispensavam os filamentos quentes das válvulas. Integrar componentes e ligações em um chip reduziu espaço e conexões externas.", "Em 1961, alunos do ITA construíram o Zezinho como projeto didático. Montar circuitos transistorizados permitia estudar o funcionamento da máquina componente por componente."),
    ("Representar números com chaves", "Cada posição de um registrador binário vale uma potência de dois. Uma lâmpada ligada representa 1 e uma apagada representa 0. A oficina usa oito bits como modelo didático, não como reprodução exata da máquina.", "O Zezinho foi construído no ITA em 1961 como projeto didático de computação."),
    ("Programa na memória", "No Patinho Feio, programas entravam por chaves no painel frontal e fita de papel perfurada, ficando guardados em uma memória de núcleos de ferrite. O contador de programa (PC) apontava cada instrução, e o acumulador (ACC) realizava as operações. Esta oficina usa três instruções didáticas.", "Apresentado na Poli-USP em 1972, o Patinho Feio foi o primeiro computador projetado e construído no Brasil, ajudando a formar uma geração de engenheiros."),
    ("O computador chega à mesa", "Com o microprocessador, uma CPU coube em um chip. Um micro de mesa custava menos e podia ficar com uma pessoa, que digitava e via o resultado na hora. Grandes máquinas continuavam vantajosas em capacidade e atendimento simultâneo.", "Na década de 1980, micros nacionais como o TK90X e modelos compatíveis com o padrão MSX levaram teclado, vídeo e processamento para dentro de casas e escolas brasileiras."),
    ("Compartilhar equipamentos à distância", "Um computador isolado dependia do transporte de mídias. Placas de rede, enlaces e roteadores permitiram acessar um servidor distante e compartilhar sua capacidade.", "A partir de 1992, o backbone da RNP conectou instituições brasileiras por enlaces entre pontos de presença. Na oficina, o primeiro PC envia um arquivo ao servidor pelo roteador. O servidor entrega uma cópia ao PC de destino."),
    ("Uma máquina para uma tarefa", "Reunir teclado, visor, processamento e memória no mesmo terminal permite conferir a escolha antes de gravá-la e obter os totais da seção sem contar cada cédula à mão.", "Na estreia de 1996, somente parte do eleitorado brasileiro usou o terminal. A expansão até 2000 levou o mesmo procedimento de digitar, conferir e confirmar a todo o país."),
    ("Um laboratório no bolso", "O mesmo aparelho pode fotografar, perceber movimento e guardar o resultado. O processador coordena peças especializadas que compartilham espaço e energia.", "Pense em uma visita a um museu brasileiro: mesmo sem sinal de rede, a câmera pode registrar uma peça e a memória flash guardar a foto para uma atividade na escola."),
    ("Computação que se move", "Um robô autônomo reúne todo o hardware das salas anteriores em movimento: sensores percebem paredes e obstáculos, o processador embarcado calcula a rota e os atuadores movem rodas ou pernas com precisão.", "No Brasil, estudantes participam todos os anos da Olimpíada Brasileira de Robótica (OBR) construindo robôs de resgate autônomos, enquanto universidades e empresas desenvolvem drones e robôs móveis para agricultura e indústria."),

)

def illustration(room):
    return f"/assets/web/room{room_kind(room)}.png?v=2"

def initial(room):
    if room in (8, 9): return brazilian.initial(room)
    if room == 10: return robot.initial()
    return {3:dict(modules=[0]*4,etched=[],chip=False),4:dict(parts=[],hand=None,on=False),
            5:dict(digits="",votes=[]),6:dict(turns=list(network.START)),7:dict(tested=0)}[room]

def choices(room,s):
    if room in (8, 9): return brazilian.choices(room, s)
    if room == 10: return robot.choices(s)
    if room==3:
        if not all(s["modules"]):
            return [
                f"Transistor {i+1}" if bit else f"Válvula {i+1} ({TUBE_TEMPS[i]}°C)"
                for i, bit in enumerate(s["modules"])
            ]
        etched = s.get("etched", [])
        if len(etched) < len(WAFER_ORDER):
            return [f"Gravar {name}" for _, name, _ in WAFER_BLOCKS]
        return ["Integrar em 1 chip"]
    if room==4:
        if len(s["parts"])==4: return ["Ligar o micro"]
        return PARTS + [SLOTS[i] for i in SLOT_ORDER]
    if room==6: return [f"Girar cabo {cell+1}" for cell in network.CABLES] + ["Testar conexão"]
    if room==7: return PHONE
    if len(s["votes"]) == len(BALLOTS):
        return [
            "Dois de Tear e um em branco",
            "Um de Tear e dois de Chip",
            "Um de Tear, um de Chip e um em branco",
            "Dois de Chip e um em branco",
        ]
    return list("1234567890") + ["Corrige", "Confirma", "Branco"]


def play(room,s,index):
    if room in (8, 9):
        done, message, wrong = brazilian.play(room, s, index)
        return done, Mistake(message) if wrong else message
    if room == 10:
        done, message, wrong = robot.play(s, index)
        return done, Mistake(message) if wrong else message
    if room==3:
        etched = s.setdefault("etched", [])
        if not all(s["modules"]):
            if s["modules"][index]:
                return False, Mistake("Este módulo já usa transistor. Troque a válvula mais quente.")
            hottest = max(
                (i for i, bit in enumerate(s["modules"]) if not bit),
                key=lambda i: TUBE_TEMPS[i],
            )
            if index != hottest:
                return False, Mistake(
                    f"A válvula {hottest+1} está mais quente ({TUBE_TEMPS[hottest]}°C)! "
                    "Troque sempre a mais quente primeiro para evitar superaquecimento."
                )
            s["modules"][index] = 1
            if all(s["modules"]):
                return False, "Todas as válvulas viraram transistores! Agora grave as trilhas na pastilha de silício."
            return False, f"Válvula de {TUBE_TEMPS[index]}°C trocada por transistor! O calor caiu; procure a próxima mais quente."
        if len(etched) < len(WAFER_ORDER):
            if index in etched:
                return False, Mistake("Este bloco já foi gravado no silício. Escolha o próximo do fluxo.")
            step = len(etched)
            expected = WAFER_ORDER[step]
            if index != expected:
                hints = (
                    "Comece pela Energia para alimentar o circuito na pastilha.",
                    "Com energia pronta, o circuito precisa receber dados: grave Entrada.",
                    "Depois da entrada, o transistor processa o sinal: grave Chave.",
                    "Por fim, leve o resultado para fora: grave Saída.",
                )
                return False, Mistake(hints[step])
            etched.append(index)
            _, name, desc = WAFER_BLOCKS[index]
            if len(etched) == len(WAFER_ORDER):
                return False, "Trilhas gravadas no silício! Agora clique em Integrar em 1 chip."
            return False, f"Bloco {name} gravado na pastilha ({desc.lower()})."
        s["chip"] = True
        return True, "Os quatro módulos e suas trilhas cabem agora em um único circuito integrado!"
    if room==4:
        if len(s["parts"])==4:
            s["on"]=True
            return True,"Micro ligado! O monitor exibe a mensagem de boas-vindas."
        if index < 4:
            if index in s["parts"]:
                return False,Mistake("Essa peça já está instalada na placa-mãe. Escolha outra na prateleira.")
            s["hand"]=index
            return False,f"{PARTS[index]} selecionado. Arraste ou clique no encaixe certo na placa-mãe."
        slot_pos = index - 4
        target_part = SLOT_ORDER[slot_pos]
        if target_part in s["parts"]:
            return False,Mistake(f"O encaixe {SLOTS[target_part]} já está ocupado.")
        if s["hand"] is None:
            return False,Mistake("Primeiro arraste ou clique em uma peça da prateleira abaixo.")
        held=s["hand"]
        if held!=target_part:
            s["hand"]=None
            return False,Mistake(f"{PARTS[held]} não encaixa em {SLOTS[target_part]}. Procure: {SLOTS[held]}.")
        s["parts"].append(held)
        s["hand"]=None
        return False,f"{PARTS[held]} encaixado em {SLOTS[held]}! "+("Todas as peças no lugar — agora ligue o micro!" if len(s["parts"])==4 else "Arraste a próxima peça.")
    if room==6:
        turns = s["turns"]
        if index < len(turns):
            turns[index] = (turns[index] + 1) % 4
            return False, "Peça girada. A linha acesa mostra até onde chega o sinal."
        path = network.trace(turns)
        if network.complete(path):
            return True, "Arquivo entregue ao PC de destino pelo servidor."
        row, col = divmod(path[-1], network.WIDTH)
        return False, Mistake(f"O sinal parou na linha {row+1}, coluna {col+1}. Alinhe as pontas do cabo seguinte.")
    if room==7:
        title, prompt, part, result = CHECKS[s["tested"]]
        if index != part:
            return False, Mistake(f"{PHONE[index]} não passou no teste de {title.lower()}. Examine outra peça.")
        s["tested"] += 1
        return s["tested"] == len(CHECKS), result
    votes = s["votes"]
    if len(votes) == len(BALLOTS):
        if index == 2:
            return True, "Boletim conferido: um Tear, um Chip e um voto em branco."
        return False, Mistake("Confira as três fichas votadas: 99 (Tear), 98 (Chip) e um voto em branco.")
    if index == 10:
        s.update(digits="", blank=False)
        return False, "Visor limpo. Escolha novamente."
    if index == 12:
        s.update(digits="", blank=True)
        return False, "Voto em branco selecionado. Use Confirma para gravar ou Corrige para voltar."
    if index < 10:
        if s.get("blank") or len(s["digits"]) == 2:
            return False, Mistake("Use Corrige para trocar o que está no visor.")
        s["digits"] += "1234567890"[index]
        return False, "Confira o visor antes de confirmar."
    choice = "branco" if s.get("blank") else s["digits"]
    expected = BALLOTS[len(votes)]
    if choice != expected:
        return False, Mistake(f"Esta ficha pede {expected}. Use Corrige para refazer a escolha.")
    votes.append(choice)
    s.update(digits="", blank=False)
    if len(votes) == len(BALLOTS):
        return False, ""
    return False, "Registro gravado na memória da urna."
