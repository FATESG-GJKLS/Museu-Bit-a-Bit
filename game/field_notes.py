"""Diálogos da guia e experiências de observação das seis salas."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Note:
    pages: tuple
    question: str
    answers: tuple
    correct: int
    explanation: str
    source: str
    url: str

NOTES = (
    Note((
        ("Siga um fio","Imagine duas camadas de fios esticados. Para passar o fio transversal, o tear abre um espaço entre elas. O cartão ajuda a selecionar quais fios serão levantados naquele passo."),
        ("Leia a próxima linha","Um cartão descreve uma etapa do desenho. Uma sequência de cartões permite repetir o motivo no tecido. Na bancada, cada linha pronta vira uma faixa da sua amostra."),
        ("Da oficina ao papel","Babbage imaginou cartões para comandar a Máquina Analítica. Ada Lovelace descreveu como organizar operações para calcular números de Bernoulli. A mesma ideia de sequência servia agora a outro trabalho.")),
        "O tear repetiu a primeira faixa no lugar da segunda. O que você investigaria?",
        ("A ordem dos cartões","A cor da manivela"),0,"Um cartão correto na posição errada muda a sequência do desenho.",
        "Science Museum · máquina analítica","https://www.sciencemuseum.org.uk/objects-and-stories/charles-babbages-inventions"),
    Note((
        ("Onde fica o programa?","Olhe os cabos entre os painéis. Na configuração original do ENIAC, parte do programa estava justamente nessas ligações e nas posições das chaves."),
        ("Guarde uma soma","Um acumulador conserva um número e pode somar outro a ele. Num cálculo com várias etapas, o resultado precisa chegar à unidade certa antes da operação seguinte."),
        ("Antes de executar","As programadoras dividiam o problema em operações e planejavam a sequência. Na nossa bancada simplificada, a entrada 4 deve produzir 9 pela regra 2 × entrada + 1. Vale conferir o papel que sai da impressora.")),
        "A válvula acende, mas o resultado não chega à saída. Qual pista seguir?",
        ("Trocar todas as válvulas","Conferir o cabo que sai do cálculo"),1,"Ter energia permite calcular. O cabo leva o resultado até a unidade de saída.",
        "Computer History Museum · computadores","https://www.computerhistory.org/timeline/computers/"),
    Note((
        ("Uma chave minúscula","Uma válvula e um transistor podem controlar a passagem de corrente. Em circuitos digitais, esse controle permite construir operações lógicas."),
        ("Sinta o calor","A válvula termiônica aquece um elemento para liberar elétrons. O transistor usa material semicondutor e pode realizar a comutação em muito menos espaço."),
        ("Conexões no próprio chip","Montar peças separadas exige ligar seus terminais um a um. Um circuito integrado fabrica componentes e conexões sobre uma mesma pastilha. Os indicadores da bancada comparam etapas em escala ilustrativa.")),
        "O que mudou quando você integrou os módulos?",
        ("Cada ligação passou a exigir um cabo externo","Vários componentes e ligações passaram a compartilhar uma pastilha"),1,
        "A integração aproxima os componentes e reduz a quantidade de ligações entre peças separadas.",
        "Computer History Museum · história dos semicondutores","https://www.computerhistory.org/siliconengine/"),
    Note((
        ("Percurso de uma tecla","Ao apertar uma tecla, você envia uma entrada. O programa interpreta o código e pode pedir que uma letra apareça no monitor."),
        ("A bancada de trabalho","A CPU executa instruções. A RAM mantém instruções e dados em uso enquanto há energia. Um disco ou outro armazenamento conserva arquivos para a próxima sessão."),
        ("Um micro na mesa","Combinar processador, memória e dispositivos de entrada e saída permitia usar a mesma máquina para escrever, calcular e jogar. O programa carregado mudava a tarefa.")),
        "Você digitou um texto e desligou o micro antes de salvar. Onde estava a cópia de trabalho?",
        ("Na RAM","No vidro do monitor"),0,"A RAM guarda o documento durante a edição. Para conservá-lo depois de desligar é preciso gravá-lo.",
        "Computer History Museum · computadores pessoais","https://www.computerhistory.org/timeline/computers/"),
    Note((
        ("Abra o envelope","Um pacote leva uma parte dos dados e informações de controle. Um roteador consulta o destino para decidir o próximo salto."),
        ("Caminhos independentes","Dois pacotes da mesma mensagem podem chegar em ordem diferente. Em protocolos como o TCP, números de sequência permitem organizar os dados e detectar trechos ausentes."),
        ("Uma página atravessa a rede","A internet conecta redes. A Web usa essa infraestrutura para buscar recursos e seguir links entre documentos. Aqui você entrega separadamente título, imagem e legenda para reconstruir uma página.")),
        "A legenda chegou antes do título. Como montar a página?",
        ("Usar a ordem em que chegaram","Usar a identificação de cada parte"),1,"A posição de cada parte na mensagem independe de qual caminho ela percorreu.",
        "CERN · nascimento da Web","https://home.cern/science/computing/birth-web"),
    Note((
        ("Um exemplo com nome","No treinamento supervisionado, cada exemplo traz características e um rótulo conhecido. Aqui o rótulo é gato ou cachorro, e as medidas aparecem na ficha."),
        ("Quem se parece com quem?","O robô compara as duas medidas do novo cartão com as dos exemplos guardados. Ele escolhe o vizinho mais próximo e usa o rótulo desse exemplo."),
        ("Teste às cegas","Separar exemplos de teste ajuda a observar como o classificador se sai com dados novos. Dois acertos neste pequeno conjunto ainda dizem pouco sobre animais de outros tamanhos e raças.")),
        "Qual cartão testa melhor o que o robô aprendeu?",
        ("Um cartão novo, separado do treino","Uma cópia exata do primeiro exemplo"),0,"Com um exemplo novo você observa se a regra consegue generalizar.",
        "Google · introdução ao aprendizado de máquina","https://developers.google.com/machine-learning/intro-to-ml/understanding"),
)
