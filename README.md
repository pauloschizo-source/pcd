# PoE2 Accessibility Collector — Windows build package

Este repositório está preparado para gerar um executável Windows x64 por GitHub Actions.

## Gerar o EXE (sem instalar Python no seu PC)
1. Crie uma conta gratuita em https://github.com/ (se ainda não tiver).
2. Crie um repositório novo, por exemplo `poe2-accessibility-collector`.
3. Envie **todos os arquivos e a pasta `.github`** deste pacote para a raiz do repositório.
   O jeito mais simples é extrair o ZIP e usar **Add file → Upload files** no GitHub.
4. Abra a aba **Actions**. Se o GitHub pedir, habilite workflows.
5. Selecione **Build Windows EXE** e clique **Run workflow** (o workflow também roda após push na branch principal).
6. Quando terminar com sucesso, abra a execução e baixe o artifact
   `PoE2AccessibilityCollector-Windows-x64`.
7. Extraia o artifact e execute `PoE2AccessibilityCollector.exe`.

## O que o protótipo faz
- Captura a tela e usa OCR para reconhecer nomes de currencies marcadas.
- Clique automático é opcional e vem desligado.
- F8 inicia/pausa; F9 para.
- Não lê memória, não injeta código e não modifica arquivos do jogo.

## Limitação funcional importante
Este build **não é um autoloot por proximidade**. Ele reconhece texto de currency que esteja visível na tela e, se habilitado, clica no centro do rótulo reconhecido. Não sabe se o personagem está perto o suficiente, se o item está acessível ou se o jogo aceitou a interação. OCR pode falhar ou confundir rótulos. Não use em conteúdo competitivo/valioso sem autorização e validação prévia da GGG.

## Segurança e regras
O clique automático está desativado por padrão. Use primeiro o modo de reconhecimento. F9 interrompe o processo; mover o mouse para o canto superior esquerdo aciona o failsafe do PyAutoGUI. Consulte as regras atuais da Grinding Gear Games e obtenha autorização explícita para qualquer teste de automação de entrada no jogo.
