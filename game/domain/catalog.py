"""Catálogo imutável das dez salas, eixos temáticos e fichas históricas."""

from .base import RoomSpec

# Eixo temático oficial escolhido para a exposição do Museu Bit a Bit.
THEME_AXIS: str = "Hardware"

# Identificadores internos estáveis para compatibilidade com saves e arquivos room{kind}.png.
ROOM_ORDER: tuple[int, ...] = (1, 2, 3, 8, 9, 4, 6, 5, 7, 10)

# Subtemas específicos de cada sala dentro do eixo Hardware.
ROOM_SUBTHEMES: tuple[str, ...] = (
    "Mecanização e Algoritmos",
    "Eletrônica a Válvulas",
    "Miniaturização e Silício",
    "Computação Brasileira",
    "Computação Brasileira",
    "Computação Pessoal",
    "Redes e Conectividade",
    "Computação Brasileira",
    "Computação Móvel e Sensores",
    "Robótica e Automação",
)

ERA_THEMES: tuple[str, ...] = (
    "mono",
    "mono",
    "dmg",
    "dmg",
    "color",
    "color",
    "rede",
    "urna",
    "mobile",
    "robot",
)

HISTORY: tuple[tuple[str, str, str], ...] = (
    (
        "Sem remontar o tear",
        "Uma nova sequência de cartões produzia outra estampa no mesmo mecanismo. Isso tornava um desenho complexo repetível.",
        "No censo brasileiro de 1920, separadoras e tabuladoras liam registros perfurados para contar pessoas. No tear, o furo comandava um fio; no censo, representava um dado. Décadas depois, o IBGE usou o UNIVAC 1105 na apuração do censo de 1960.",
    ),
    (
        "Calcular com eletrônica",
        "Válvulas comutavam sinais muito mais depressa que peças mecânicas. Preparar os painéis ainda dava trabalho, mas a máquina podia repetir o cálculo com muitas entradas.",
        "O mesmo ganho de escala teve valor no Brasil. Ao processar dados do censo de 1960 com um computador de grande porte, o IBGE pôde mecanizar operações sobre uma população inteira.",
    ),
    (
        "Do armário à pastilha",
        "Transistores dispensavam os filamentos quentes das válvulas. Integrar componentes e ligações em um chip reduziu espaço e conexões externas.",
        "Em 1961, alunos do ITA construíram o Zezinho como projeto didático. Montar circuitos transistorizados permitia estudar o funcionamento da máquina componente por componente.",
    ),
    (
        "Representar números com chaves",
        "Cada posição de um registrador binário vale uma potência de dois. Uma lâmpada ligada representa 1 e uma apagada representa 0. A oficina usa oito bits como modelo didático, não como reprodução exata da máquina.",
        "O Zezinho foi construído no ITA em 1961 como projeto didático de computação.",
    ),
    (
        "Programa na memória",
        "No Patinho Feio, programas entravam por chaves no painel frontal e fita de papel perfurada, ficando guardados em uma memória de núcleos de ferrite. O contador de programa (PC) apontava cada instrução, e o acumulador (ACC) realizava as operações. Esta oficina usa três instruções didáticas.",
        "Apresentado na Poli-USP em 1972, o Patinho Feio foi o primeiro computador projetado e construído no Brasil, ajudando a formar uma geração de engenheiros.",
    ),
    (
        "O computador chega à mesa",
        "Com o microprocessador, uma CPU coube em um chip. Um micro de mesa custava menos e podia ficar com uma pessoa, que digitava e via o resultado na hora. Grandes máquinas continuavam vantajosas em capacidade e atendimento simultâneo.",
        "Na década de 1980, micros nacionais como o TK90X e modelos compatíveis com o padrão MSX levaram teclado, vídeo e processamento para dentro de casas e escolas brasileiras.",
    ),
    (
        "Compartilhar equipamentos à distância",
        "Um computador isolado dependia do transporte de mídias. Placas de rede, enlaces e roteadores permitiram acessar um servidor distante e compartilhar sua capacidade.",
        "A partir de 1992, o backbone da RNP conectou instituições brasileiras por enlaces entre pontos de presença. Na oficina, o primeiro PC envia um arquivo ao servidor pelo roteador. O servidor entrega uma cópia ao PC de destino.",
    ),
    (
        "Uma máquina para uma tarefa",
        "Reunir teclado, visor, processamento e memória no mesmo terminal permite conferir a escolha antes de gravá-la e obter os totais da seção sem contar cada cédula à mão.",
        "Na estreia de 1996, somente parte do eleitorado brasileiro usou o terminal. A expansão até 2000 levou o mesmo procedimento de digitar, conferir e confirmar a todo o país.",
    ),
    (
        "Um laboratório no bolso",
        "O mesmo aparelho pode fotografar, perceber movimento e guardar o resultado. O processador coordena peças especializadas que compartilham espaço e energia.",
        "Pense em uma visita a um museu brasileiro: mesmo sem sinal de rede, a câmera pode registrar uma peça e a memória flash guardar a foto para uma atividade na escola.",
    ),
    (
        "Computação que se move",
        "Um robô autônomo reúne todo o hardware das salas anteriores em movimento: sensores percebem paredes e obstáculos, o processador embarcado calcula a rota e os atuadores movem rodas ou pernas com precisão.",
        "No Brasil, estudantes participam todos os anos da Olimpíada Brasileira de Robótica (OBR) construindo robôs de resgate autônomos, enquanto universidades e empresas desenvolvem drones e robôs móveis para agricultura e indústria.",
    ),
)

_RAW_ROOMS = (
    (
        "1804",
        "Engrenagens e cartões",
        "Tear de Cartões",
        "Perfure o cartão para tecer a estampa do modelo.",
        "Cada furo comanda um fio. Lidas em sequência, as linhas do cartão transformam instruções em tecido.",
        (
            ("1642", "Pascal cria uma calculadora de engrenagens."),
            ("1804", "O tear de Jacquard usa cartões para controlar os fios."),
            ("1843", "Ada Lovelace publica um algoritmo para a Máquina Analítica de Babbage."),
        ),
        "Jacquard.loom.cards.jpg",
        "Cartões de um tear Jacquard no museu de Manchester.",
    ),
    (
        "1945",
        "A era das válvulas",
        "Operador do ENIAC",
        "Prepare os painéis do ENIAC e imprima a tabela numérica.",
        "Para mudar o cálculo, as programadoras precisavam alterar cabos e chaves. A saída desta simulação segue a regra 2 × entrada + 1.",
        (
            ("1945", "O ENIAC fica pronto com cerca de 18 mil válvulas."),
            ("1946", "Seis matemáticas participam da programação do ENIAC, apresentado ao público."),
        ),
        "Two women operating ENIAC.gif",
        "Betty Jennings e Frances Bilas nos painéis do ENIAC.",
    ),
    (
        "1947",
        "Transistores e chips",
        "Encolhe-Máquina",
        "Troque as válvulas mais quentes por transistores, grave as trilhas no silício e integre em um chip.",
        "O transistor ocupa menos espaço e esquenta bem menos que a válvula. O circuito integrado grava componentes e trilhas na mesma pastilha.",
        (
            ("1947", "Uma equipe do Bell Labs demonstra o transistor."),
            ("1951", "O UNIVAC I começa a ser usado nos Estados Unidos."),
            ("1958–1959", "Kilby e Noyce desenvolvem versões do circuito integrado."),
            ("1964", "A família IBM System/360 oferece computadores compatíveis."),
        ),
        "A replica of the first working transistor.jpg",
        "Réplica do primeiro transistor de contato pontual.",
    ),
    (
        "1961",
        "O computador didático brasileiro",
        "Painel binário do Zezinho",
        "Acione as oito chaves para representar cada valor em binário.",
        "Cada bit tem peso posicional. Chaves e lâmpadas ajudam a visualizar como um número é representado em binário.",
        (("1961", "Estudantes do ITA constroem o computador didático Zezinho."),),
        "Instituto Tecnológico de Aeronáutica (ITA) main street.JPG",
        "Instituto Tecnológico de Aeronáutica (ITA), em São José dos Campos, onde o Zezinho foi construído em 1961.",
    ),
    (
        "1972",
        "O computador nacional",
        "Memória do Patinho Feio",
        "Carregue as três fitas na memória e execute 5 + 3 passo a passo.",
        "Em um computador de programa armazenado, instruções e dados ficam na memória e são executados em sequência.",
        (("1972", "O Patinho Feio é apresentado na Escola Politécnica da USP, com memória de ferrite de 4 KB."),),
        "Antonio Hélio Guerra Vieira e o Computador Patinho Feio.jpg",
        "O professor Antonio Hélio Guerra Vieira ao lado do Patinho Feio na Poli-USP (1972).",
    ),
    (
        "1977",
        "O computador pessoal",
        "Monte seu Micro",
        "Arraste cada peça até o encaixe certo na placa-mãe e ligue o micro.",
        "O processador executa instruções. A memória guarda dados em uso. Teclado e monitor permitem conversar com a máquina.",
        (
            ("1971", "O microprocessador Intel 4004 reúne a CPU em um chip."),
            ("1977", "Micros como o Apple II chegam às casas e escolas."),
            ("1981", "A IBM lança o PC que inspira uma família de compatíveis."),
        ),
        "IBM PC 5150 (1).jpg",
        "Um IBM PC 5150 em exposição.",
    ),
    (
        "1990",
        "Os equipamentos da rede",
        "Rota dos roteadores",
        "Gire os cabos para ligar o PC de origem ao destino pelo servidor.",
        "Cada enlace liga dois equipamentos. No cruzamento, o roteador escolhe por qual conexão o pacote segue.",
        (
            ("1969", "A ARPANET conecta seus primeiros computadores."),
            ("1990", "Tim Berners-Lee coloca no ar o primeiro servidor Web em uma estação NeXT."),
            ("1992", "O backbone da RNP interliga instituições brasileiras."),
        ),
        "First Web Server.jpg",
        "Estação NeXT que serviu as primeiras páginas da Web.",
    ),
    (
        "1996",
        "O terminal de votação brasileiro",
        "Urna do Museu",
        "Registre dois votos de teste e um em branco, depois confira o boletim.",
        "O teclado recebe a entrada, o visor permite conferi-la e a memória conserva o registro confirmado.",
        (
            ("1996", "A urna eletrônica estreia em parte dos municípios brasileiros."),
            ("2000", "A votação eletrônica alcança todo o eleitorado."),
        ),
        "Urna Eletrônica Brasileira.jpg",
        "Urna eletrônica brasileira com visor e teclado.",
    ),
    (
        "2007",
        "O computador de bolso",
        "Por dentro do Smartphone",
        "Toque no componente interno que responde a cada teste.",
        "Sensores transformam luz e movimento em dados. A bateria alimenta o conjunto e o armazenamento conserva os arquivos.",
        (
            ("2007", "A Apple apresenta o iPhone, reunindo telefone, acesso à internet e música em um smartphone."),
            ("Captura", "A câmera converte a luz em sinais elétricos."),
            ("Gravação", "A memória flash mantém a foto mesmo com o aparelho desligado."),
        ),
        "IPhone First Generation.jpg",
        "Primeira geração do iPhone (2007), marco dos smartphones modernos.",
    ),
    (
        "2020",
        "Robôs autônomos",
        "Rota do Robô",
        "Monte a sequência de setas para levar o robô até a base.",
        "Robôs autônomos combinam sensores, processadores embarcados e motores para planejar rotas e evitar obstáculos sozinhos.",
        (
            ("2012", "Sensores LiDAR e câmeras de profundidade tornam a navegação autônoma mais precisa."),
            ("2020", "Robôs autônomos móveis passam a atuar em fábricas, hospitais, entregas e exploração espacial."),
            ("Hoje", "Hardware embarcado une sensores, bateria e IA para agir no mundo físico em tempo real."),
        ),
        "Spot by Boston Dynamics.jpg",
        "Robô autônomo Spot, da Boston Dynamics, equipado com câmeras e sensores de ambiente.",
    ),
)

ROOMS: tuple[RoomSpec, ...] = tuple(
    RoomSpec(
        number=index,
        kind=ROOM_ORDER[index - 1],
        era=era,
        theme_axis=THEME_AXIS,
        subtheme=ROOM_SUBTHEMES[index - 1],
        title=title,
        game=game,
        mission=mission,
        lesson=lesson,
        events=events,
        photo=photo,
        caption=caption,
    )
    for index, (era, title, game, mission, lesson, events, photo, caption) in enumerate(_RAW_ROOMS, 1)
)


def room_kind(room_number: int) -> int:
    """Converte o número cronológico da sala (1..10) no identificador interno estável."""
    return ROOM_ORDER[room_number - 1]


def illustration_url(room_number: int) -> str:
    """Retorna a URL da ilustração local da sala."""
    return f"/assets/web/images/room{room_kind(room_number)}.png?v=2"
