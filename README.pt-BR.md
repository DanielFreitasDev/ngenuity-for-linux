<p align="center">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="docs/images/banner-light.svg">
    <img src="docs/images/banner-dark.svg" alt="NGENUITY for Linux: efeitos de iluminação, remapeamento de teclas e macros para o teclado HyperX Alloy Origins" width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/DanielFreitasDev/ngenuity-for-linux/actions/workflows/ci.yml"><img src="https://github.com/DanielFreitasDev/ngenuity-for-linux/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/latest"><img src="https://img.shields.io/github/v/release/DanielFreitasDev/ngenuity-for-linux?color=8a5cf6&label=vers%C3%A3o" alt="Versão mais recente"></a>
  <img src="https://img.shields.io/badge/Linux-qualquer%20distro-0a84ff?logo=linux&logoColor=white" alt="Linux">
  <img src="https://img.shields.io/badge/Python-3.11%20→%203.14-3776ab?logo=python&logoColor=white" alt="Python 3.11 a 3.14">
  <img src="https://img.shields.io/badge/depend%C3%AAncias-nenhuma-30d158" alt="Sem dependências">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licen%C3%A7a-GPL--3.0-ff9f0a" alt="Licença GPL-3.0"></a>
</p>

<p align="center">
  <a href="README.md">English</a> · <b>Português (Brasil)</b>
</p>

O **NGENUITY for Linux** é uma alternativa de código aberto ao HyperX NGENUITY para Linux. Ele traz
para o Linux os efeitos de iluminação, os perfis da memória, o remapeamento de teclas e as macros
do teclado **HyperX Alloy Origins**, com uma interface no estilo do NGENUITY 3.x. Sem Windows, sem
máquina virtual, sem root, e sem instalar nada além do Python.

> [!NOTE]
> Este é um projeto não oficial, sem vínculo com a HP Inc. nem com a HyperX, e sem o endosso ou o
> patrocínio delas. HyperX, NGENUITY e Alloy Origins são marcas da HP Inc. O protocolo do teclado
> foi estudado para fins de interoperabilidade. Nenhum arquivo da HyperX é distribuído com este
> projeto: as imagens mostram o visual original, que o programa baixa do site da HyperX quando
> você pede.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="docs/images/lights-light-pt-BR.webp">
    <img src="docs/images/lights-dark-pt-BR.webp" alt="A aba Luzes: o teclado mostra uma onda arco-íris ao vivo e as predefinições aparecem abaixo" width="100%">
  </picture>
</p>

## Recursos

- 🌈 **Iluminação em camadas.** Os 18 efeitos do NGENUITY, entre eles onda, respiração, ciclo de
  cores, varredura, confete, explosão e chama. Empilhe os efeitos, escolha as teclas que cada um
  acende e ajuste velocidade, cores, direção e opacidade.
- 💾 **Memória do teclado.** Grave uma predefinição em um dos 3 perfis do teclado (animações de até
  110 quadros, um efeito ao tocar uma tecla, remapeamentos, macros e modo de jogos). Eles funcionam
  sem o programa e em outros computadores: <kbd>Fn</kbd> + <kbd>1</kbd> / <kbd>2</kbd> /
  <kbd>3</kbd>.
- ⌨️ **Remapeamento de teclas.** Qualquer tecla pode virar outra tecla, um botão do mouse, uma tecla
  de mídia, um atalho, uma macro, ou nada.
- 🎬 **Macros.** Grave teclas, botões do mouse e a roda, com o tempo em que você tocou; reproduza
  uma vez, repita, ou repita enquanto a tecla estiver pressionada.
- 🚀 **Iniciador.** Uma tecla abre um arquivo, uma pasta, um site ou roda um comando.
- 🎮 **Modo de jogos e Game Link.** Bloqueie Alt+Tab, Alt+F4, Shift+Tab e Ctrl+Esc, e troque de
  predefinição sozinho quando um jogo abrir (inclusive jogos pelo Proton).
- 🖥️ **Espelho de tela e captura de vídeo.** O teclado acompanha as cores da sua tela, ao vivo ou a
  partir de um trecho gravado.
- 🧱 **Blocos caindo, feito para este teclado.** Um efeito próprio: peças de quatro teclas caem
  pelo bloco principal e pelo teclado numérico ao mesmo tempo, linhas completas piscam e somem, e
  as teclas de navegação mostram a próxima peça. Ele segue a posição real das teclas e fica em loop
  perfeito num perfil.
- 🎨 **O visual original em um clique.** A foto realista do teclado, as fontes, os ícones e os
  papéis de parede do NGENUITY, baixados dos instaladores oficiais no site da HyperX.
- 🌍 **English, Português (Brasil) e Español.** Segue o idioma do seu sistema, e você pode escolher
  outro em Configurações.
- 🔒 **Seguro desde o projeto.** A interface roda só em `127.0.0.1`, protegida por uma chave de
  sessão que os outros usuários do computador não conseguem ler.
- 🐧 **Leve.** Só a biblioteca padrão do Python, sem serviço em segundo plano e sem root: uma regra
  udev dá ao seu usuário acesso ao teclado.

<p align="center">
  <img src="docs/images/live-preview.webp" alt="Animação: a onda arco-íris passando pela prévia do teclado" width="88%">
</p>

<p align="center">
  <img src="docs/images/falling-blocks.webp" alt="Animação: Blocos caindo, peças de quatro teclas descendo pelo bloco principal e pelo teclado numérico, linhas completas piscando e sumindo" width="88%">
  <br><sub><b>Blocos caindo</b>, um efeito feito para este teclado: uma rodada, como um perfil a repete.</sub>
</p>

## Telas

<table>
  <tr>
    <td width="50%"><img src="docs/images/editor-dark-pt-BR.webp" alt="Editor de predefinição com a biblioteca de efeitos aberta"><br><sub><b>Biblioteca de efeitos</b>: adicione efeitos como camadas de uma predefinição.</sub></td>
    <td width="50%"><img src="docs/images/keys-dark-pt-BR.webp" alt="Aba Teclas: Caps Lock remapeado para Ctrl"><br><sub><b>Remapeamento de teclas</b>: escolha uma tecla e depois o que ela faz.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/macros-dark-pt-BR.webp" alt="Editor de macro com os passos gravados"><br><sub><b>Macros</b>: grave, edite e associe a uma tecla.</sub></td>
    <td><img src="docs/images/memory-dark-pt-BR.webp" alt="Memória do teclado com três perfis"><br><sub><b>Memória do teclado</b>: três perfis que funcionam sem o PC.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/settings-dark-pt-BR.webp" alt="Janela Configurações com a lista de idiomas aberta"><br><sub><b>Configurações</b>: tema, idioma, sobre e sair.</sub></td>
    <td><img src="docs/images/home-dark-pt-BR.webp" alt="Página inicial com o cartão do teclado"><br><sub><b>Página inicial</b>: o teclado, o estado dele e atalhos.</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/images/phone-home-pt-BR.webp" alt="Página inicial no celular" width="24%">
  &nbsp;
  <img src="docs/images/phone-lights-pt-BR.webp" alt="Aba Luzes no celular" width="24%">
  <br><sub>A interface também se adapta a telas pequenas, até 320 px de largura.</sub>
</p>

## Teclados suportados

| Teclado                         | ID USB      | Situação                                                         |
| ------------------------------- | ----------- | ---------------------------------------------------------------- |
| HyperX Alloy Origins (HP)       | `03f0:0591` | ✅ Testado no firmware 21.21                                     |
| HyperX Alloy Origins (Kingston) | `0951:16e5` | ✅ Mesmo protocolo e mesmo código; ainda não testado no aparelho |

O layout físico é detectado pelo teclado: ANSI (EUA), ISO (Reino Unido), ABNT2 (Brasil) e JIS
(Japão). Outros aparelhos da HyperX ainda não são suportados; veja
[Adicionar um aparelho](CONTRIBUTING.md#adding-a-device) se quiser ajudar.

## Instalação

Escolha o pacote da sua distribuição na
[versão mais recente](https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/latest). Os
pacotes do sistema já instalam a regra udev e o atalho no menu.

<details open>
<summary><b>Ubuntu, Debian, Linux Mint, Pop!_OS</b></summary>

Ubuntu 24.04, Debian 12, Linux Mint 22, Pop!_OS 24.04 ou mais novos (o programa precisa do Python
3.11). No Ubuntu 22.04 ou no Linux Mint 21, use o uv, como mostrado em _Qualquer distribuição_ logo
abaixo: ele traz o próprio Python.

```bash
wget https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/download/v1.1.0/ngenuity-for-linux_1.1.0-1_all.deb
sudo apt install ./ngenuity-for-linux_1.1.0-1_all.deb
```

</details>

<details>
<summary><b>Fedora, Nobara, openSUSE Tumbleweed</b></summary>

```bash
sudo dnf install https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/download/v1.1.0/ngenuity-for-linux-1.1.0-1.noarch.rpm                             # Fedora, Nobara
sudo zypper install --allow-unsigned-rpm https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/download/v1.1.0/ngenuity-for-linux-1.1.0-1.noarch.rpm   # openSUSE
```

</details>

<details>
<summary><b>Arch Linux, Manjaro, EndeavourOS, CachyOS</b></summary>

```bash
wget https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/download/v1.1.0/ngenuity-for-linux-1.1.0-1-any.pkg.tar.zst
sudo pacman -U ngenuity-for-linux-1.1.0-1-any.pkg.tar.zst
```

</details>

<details>
<summary><b>Qualquer distribuição, com pipx ou uv</b></summary>

```bash
pipx install https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/download/v1.1.0/ngenuity_for_linux-1.1.0-py3-none-any.whl
# ou com o uv, que funciona também onde o Python do sistema é anterior ao 3.11 (ele baixa o Python 3.12):
uv tool install --python 3.12 https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/download/v1.1.0/ngenuity_for_linux-1.1.0-py3-none-any.whl

ngenuity-for-linux install-udev-rules      # uma vez: dá ao seu usuário acesso ao teclado (pede a sua senha)
ngenuity-for-linux install-desktop-entry   # coloca o NGENUITY for Linux no menu de aplicativos
```

</details>

<details>
<summary><b>Um arquivo só, sem instalar</b></summary>

```bash
wget https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/download/v1.1.0/ngenuity-for-linux-1.1.0.pyz
python3 ngenuity-for-linux-1.1.0.pyz install-udev-rules   # uma vez
python3 ngenuity-for-linux-1.1.0.pyz
```

</details>

<details>
<summary><b>Docker ou Podman (avançado)</b></summary>

A imagem é publicada como pacote do GitHub. Passe para ela os dispositivos do teclado e publique a
porta só na interface local:

```bash
KEYBOARD=$(for node in /sys/class/hidraw/hidraw*; do
  grep -qiE 'HID_ID=0003:0000(03F0:00000591|0951:000016E5)' "$node/device/uevent" && echo "--device /dev/${node##*/}"
done)
docker run -d --name ngenuity-for-linux --restart unless-stopped $KEYBOARD --device /dev/bus/usb \
  -p 127.0.0.1:8765:8765 -v ngenuity-for-linux:/config -v ngenuity-for-linux-assets:/data -e LANG="$LANG" \
  ghcr.io/danielfreitasdev/ngenuity-for-linux:latest
docker logs ngenuity-for-linux   # mostra o link de uso único para abrir a interface
```

As teclas do iniciador e o Game Link precisam do sistema do computador, então não funcionam dentro
de um contêiner.
</details>

Depois de instalar, desconecte o teclado e conecte de novo uma vez, e abra o **NGENUITY for Linux**
pelo menu de aplicativos (ou rode `ngenuity-for-linux`). O navegador abre a interface.

## Como usar

- **Modo ao vivo (PC)** é escolhido na pílula do topo da aba Luzes: o programa desenha os efeitos
  cerca de 30 vezes por segundo enquanto roda. Ao fechar, o teclado volta para um perfil da
  memória.
- **Perfis 1, 2 e 3** rodam da memória do teclado. Grave uma predefinição em um deles em
  _Configurações › Memória_, e ela funciona sem o programa.
- Para sair do programa, abra **Configurações** no rodapé da barra lateral e escolha **Sair**.
  Abrir de novo pelo menu enquanto ele roda só abre uma janela nova.

### O visual original do NGENUITY

Logo depois de instalar, a interface desenha o próprio teclado e usa ícones próprios e a fonte do
seu sistema. Na primeira vez que você abre, a página inicial oferece **Tenha o visual original do
NGENUITY** (também em _Configurações › Recursos visuais_): um clique baixa os instaladores oficiais
do NGENUITY do site da HyperX, cerca de 940 MB, e importa a foto do Alloy Origins, as fontes RBNo3.1
e Inter, os ícones e os papéis de parede. Os dois instaladores são conferidos pelo SHA-256 e
apagados depois.

<table>
  <tr>
    <td width="50%"><img src="docs/images/lights-dark-fresh.webp" alt="A aba Luzes logo depois de instalar, com o teclado desenhado"><br><sub><b>Recém-instalado</b>: teclado desenhado e ícones próprios.</sub></td>
    <td width="50%"><img src="docs/images/lights-dark-pt-BR.webp" alt="A aba Luzes com o visual original: a foto do teclado iluminada por baixo"><br><sub><b>Visual original</b>: a um clique.</sub></td>
  </tr>
</table>

No terminal, o mesmo download é `ngenuity-for-linux import-assets --download`, e
`ngenuity-for-linux import-assets ARQUIVO.exe` importa instaladores que você já tenha. Nada dos
instaladores é executado: eles são lidos como dados. Os arquivos são da HP e ficam no seu
computador, em `~/.local/share/ngenuity-for-linux/assets`.

## Como funciona

```mermaid
flowchart LR
  browser["Seu navegador<br/>interface web"] -- "HTTP + eventos ao vivo<br/>só 127.0.0.1" --> server["Servidor local<br/>chave de sessão"]
  server --> engine["Motor de efeitos<br/>~30 quadros/s"]
  server --> store[("Predefinições, macros<br/>~/.config/ngenuity-for-linux")]
  engine --> usb["USB HID<br/>hidraw ou usbfs"]
  server --> usb
  usb --> keyboard["HyperX Alloy Origins"]
  keyboard -- "teclas, brilho,<br/>modo de jogos" --> server
```

- **Protocolo.** O protocolo USB do teclado, os layouts das teclas e o comportamento de cada efeito
  foram estudados no NGENUITY 2.39 e reimplementados em Python. Os detalhes estão em
  [docs/PROTOCOL.md](docs/PROTOCOL.md) (em inglês).
- **Dois modos.** No modo ao vivo, o programa manda ao teclado um quadro de 144 cores cerca de 30
  vezes por segundo. Para gravar um perfil, ele gera até 110 quadros (5,5 s a 20 quadros por
  segundo) e grava na memória do teclado, junto com a matriz de teclas, as macros e as
  configurações.
- **Interface.** HTML, CSS e módulos JavaScript puros, sem framework nem etapa de build, servidos
  pelo próprio programa.

## Segurança

O programa escuta só em `127.0.0.1`. A API dele pode configurar teclas que rodam programas, por isso
todo pedido precisa de uma chave de sessão guardada na sua pasta de configuração, que só você
consegue ler. O navegador recebe a chave por um link de uso único e a guarda por origem; o servidor
recusa outros endereços e pedidos vindos de outros sites, e nunca usa cookies. Predefinições
importadas mostram os programas que as teclas abririam antes de você mantê-los. Leia o
[SECURITY.md](SECURITY.md) (em inglês) para os detalhes e para saber como relatar uma
vulnerabilidade.

## Linha de comando

| Comando                                       | O que faz                                                                             |
| --------------------------------------------- | ------------------------------------------------------------------------------------- |
| `ngenuity-for-linux`                          | Inicia o programa e abre a interface (ou abre uma janela nova do que já está rodando) |
| `ngenuity-for-linux --demo`                   | Abre a interface sem o teclado; nada é enviado ao USB                                 |
| `ngenuity-for-linux --no-browser`             | Não abre o navegador; mostra o link de uso único                                      |
| `ngenuity-for-linux --port 9000`              | Usa outra porta local (8765 por padrão)                                               |
| `ngenuity-for-linux install-udev-rules`       | Dá ao seu usuário acesso ao teclado (`--print` só mostra as regras)                   |
| `ngenuity-for-linux install-desktop-entry`    | Coloca o programa no menu de aplicativos (`--remove` tira)                            |
| `ngenuity-for-linux import-assets --download` | Baixa o visual original do site da HyperX (ou informe os instaladores)                |

As suas predefinições ficam em `~/.config/ngenuity-for-linux/` e os recursos importados em
`~/.local/share/ngenuity-for-linux/` (as duas pastas seguem `XDG_CONFIG_HOME` e `XDG_DATA_HOME`).

## Solução de problemas

<details>
<summary><b>"Sem permissão em /dev/hidrawN"</b></summary>

Instale a regra udev (`ngenuity-for-linux install-udev-rules`; os pacotes do sistema já fazem
isso) e depois desconecte e conecte o teclado de novo.
</details>

<details>
<summary><b>O teclado não é encontrado</b></summary>

Confira se o `lsusb` mostra `03f0:0591` ou `0951:16e5`. Feche outros programas que controlam a
iluminação do teclado, como o OpenRGB: dois programas não conseguem comandar o teclado ao mesmo
tempo.
</details>

<details>
<summary><b>"Esta janela não está autenticada"</b></summary>

Por segurança, só janelas abertas pelo próprio programa podem usá-lo. Abra pelo menu de aplicativos
(ou rode `ngenuity-for-linux`) e uma janela autenticada se abrirá.
</details>

<details>
<summary><b>Funciona no Wayland?</b></summary>

Sim. Tudo roda no navegador, e o espelho de tela usa a janela de compartilhamento de tela do seu
ambiente gráfico.
</details>

## Desenvolvimento

```bash
git clone https://github.com/DanielFreitasDev/ngenuity-for-linux.git
cd ngenuity-for-linux
make demo      # a interface sem o teclado
make test      # testes em Python (unittest)
npm ci && npx playwright install --with-deps && make e2e   # testes no navegador
make help      # todo o resto: lint, formatação, pacotes, contêiner…
```

O [CONTRIBUTING.md](CONTRIBUTING.md) (em inglês) explica a organização do projeto, as convenções e
como adicionar traduções ou aparelhos.

## Licença

O NGENUITY for Linux é software livre, distribuído sob a
[GNU General Public License v3.0 ou posterior](LICENSE). Alguns desenhos de ícones foram adaptados do
Feather Icons (MIT); veja [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
