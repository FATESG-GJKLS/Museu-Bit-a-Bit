# Museu Bit a Bit

Uma visita à história do hardware com nove salas em sequência. O visitante joga, lê a ficha histórica e carimba o passaporte. Pode sair de uma sala pelo mapa e voltar ao ponto em que parou.

## Abrir no Windows 64 bits

1. Extraia **todo o ZIP**.
2. Abra **INICIAR_WINDOWS.bat**. O Python incluído inicia o museu e abre o navegador padrão.
3. Deixe a janela do iniciador aberta enquanto joga. Se o navegador não abrir sozinho, acesse o endereço exibido na janela, normalmente http://127.0.0.1:8765. Para encerrar, pressione Ctrl+C nessa janela.

## Linux e macOS

Com Python 3.9 ou mais recente, execute `python3 main.py` na pasta do jogo. A exposição usa apenas a biblioteca padrão. Se a porta já estiver ocupada, use `python3 main.py --port 8766`.

## Visitar pelo celular ou tablet

No computador que vai receber as visitas, execute `python3 main.py --host 0.0.0.0`. No Windows, use `runtime\win64\python.exe main.py --host 0.0.0.0`. No celular, conectado à mesma rede, abra `http://IP-DO-COMPUTADOR:8765`. No Windows, o comando `ipconfig` mostra o endereço IPv4. Se necessário, permita o acesso do iniciador à rede privada no firewall.

## Percorrer as nove salas

Os botões de direção e interação ficam no cabeçalho. Cada pressão de ← ou → escolhe uma porta; A ou espaço entra. Por toque ou mouse, use diretamente os controles na tela. A engrenagem reúne texto ampliado, contraste, animações e voz fora das bancadas.

Comece no tear. Ao terminar a atividade, escolha **Concluir**, leia a ficha histórica e use **Carimbar selo**. O selo aparece no passaporte à esquerda do corredor e libera a porta seguinte. Você pode voltar a uma bancada já visitada ou sair e continuar depois.

As oficinas passam pelo tear de cartões, pelo ENIAC com dois cabos, pelos transistores, pelo Zezinho (painel binário), pelo Patinho Feio (teletipo), pelo microcomputador, pela urna eletrônica brasileira, pelo roteador e pelo smartphone. Na urna, registre o Tear, o Chip e um voto em branco e confira o boletim. Na rede, gire os cabos para levar um arquivo do PC de origem até o roteador, o servidor e o PC de destino.

O jogo e os selos funcionam localmente. As fotografias das fichas precisam de internet; quando não carregam, aparece uma ilustração local. O progresso fica em `.museu_bit_a_bit` no computador anfitrião. Use o mesmo navegador e endereço para retomar. A engrenagem permite reiniciar a visita após confirmação.
