# Museu Bit a Bit

Uma visita à história do hardware com dez salas em sequência. O visitante joga, lê a ficha histórica e carimba o passaporte. Pode sair de uma sala pelo mapa e voltar ao ponto em que parou.

## Abrir no Windows 64 bits

1. Extraia **todo o ZIP**.
2. Abra **INICIAR_WINDOWS.bat**. O Python incluído inicia o museu e abre o navegador padrão.
3. Deixe a janela do iniciador aberta enquanto joga. Se o navegador não abrir sozinho, acesse o endereço exibido na janela, normalmente http://127.0.0.1:8765. Para encerrar, pressione Ctrl+C nessa janela.

## Linux e macOS

Com Python 3.9 ou mais recente, execute `python3 main.py` na pasta do jogo. A exposição usa apenas a biblioteca padrão. Se a porta já estiver ocupada, use `python3 main.py --port 8766`.

## Visitar pelo celular ou tablet

No computador que vai receber as visitas, execute `python3 main.py --host 0.0.0.0`. No Windows, use `runtime\win64\python.exe main.py --host 0.0.0.0`. No celular, conectado à mesma rede, abra `http://IP-DO-COMPUTADOR:8765`. No Windows, o comando `ipconfig` mostra o endereço IPv4. Se necessário, permita o acesso do iniciador à rede privada no firewall. Por segurança, o painel de acompanhamento em `http://127.0.0.1:8765/analytics` fica restrito ao computador anfitrião (para liberá-lo na rede local, adicione `--public-analytics`).

## Percorrer as dez salas

Os botões de direção, interação, **Voltar (`Esc`)** e silenciar som ficam no cabeçalho. Cada pressão de `←` ou `→` escolhe uma opção; **Espaço** ou **A** interage; **Esc** retorna à tela anterior. Por toque ou mouse, use diretamente os controles na tela. A engrenagem (disponível fora das bancadas) reúne texto ampliado, alto contraste, reduzir animações, narração por voz, música de fundo e efeitos sonoros.

Comece no tear. Ao terminar a atividade, escolha **Concluir**, leia a ficha histórica e use **Carimbar selo**. O selo aparece no passaporte à esquerda do corredor e libera a porta seguinte. Você pode voltar a uma bancada já visitada ou sair e continuar depois.

As oficinas passam pelo tear de cartões (1804), pelo ENIAC com dois cabos (1945), pelos transistores (1947), pelo Zezinho com painel binário (1961), pelo Patinho Feio com fita perfurada e memória de ferrite (1972), pelo microcomputador (1977), pela rota dos roteadores (1990), pela urna eletrônica brasileira (1996), pelo smartphone (2007) e pela rota do robô autônomo (2020). No Patinho Feio, carregue as três instruções da fita perfurada nas posições 1, 2 e 3 da memória de ferrite e execute o programa passo a passo. Na rede, gire os cabos para levar um arquivo do PC de origem até o roteador, o servidor e o PC de destino. Na urna, registre o Tear, o Chip e um voto em branco e confira o boletim. Na última sala, monte a sequência de setas para guiar o robô até a base de recarga desviando dos obstáculos.

O jogo e os selos funcionam localmente. As fotografias das fichas precisam de internet; quando não carregam, aparece uma ilustração local. O progresso fica em `.museu_bit_a_bit` no computador anfitrião. Use o mesmo navegador e endereço para retomar. A engrenagem permite reiniciar a visita após confirmação.
