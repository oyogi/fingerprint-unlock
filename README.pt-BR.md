<div align="center">

# Screen-Off Fingerprint

**Desbloqueie o GNOME com o dedo, mesmo com a tela apagada.**

![GNOME 51](https://img.shields.io/badge/GNOME-51-4a86cf?logo=gnome&logoColor=white)
[![Versão](https://img.shields.io/github/v/release/oyogi/screen-off-fingerprint?color=1a5fb4&label=vers%C3%A3o)](https://github.com/oyogi/screen-off-fingerprint/releases/latest)
[![CI](https://github.com/oyogi/screen-off-fingerprint/actions/workflows/ci.yml/badge.svg)](https://github.com/oyogi/screen-off-fingerprint/actions/workflows/ci.yml)
[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-1a5fb4)](LICENSE)

[English](README.md)

</div>

Com a tela bloqueada, o GNOME, a área de trabalho do Ubuntu e do Fedora Workstation, só
liga o leitor de digital depois que você aperta uma tecla ou clica. Este pequeno programa
liga o leitor na hora, então é só encostar o dedo, mesmo com a tela apagada.

Ele não é uma extensão e não precisa da senha de administrador.

## Antes de instalar

Cadastre seu dedo em **Configurações → Sistema → Usuários → Autenticação por impressão
digital**, se ainda não fez isso.

Se essa opção não aparecer, o Linux ainda não
[reconhece o seu leitor](https://fprint.freedesktop.org/supported-devices.html). Para o
Samsung Galaxy Book2 360 e o Book3 360,
[este driver](https://github.com/oyogi/galaxy-book-fingerprint-fedora/blob/main/README.pt-BR.md)
resolve isso no Fedora.

## Instalar

Abra o aplicativo **Terminal**, cole isto e aperte Enter:

```sh
curl -fsSL https://github.com/oyogi/screen-off-fingerprint/releases/latest/download/install.sh | bash
```

## Usar

Bloqueie a tela, com <kbd>Windows</kbd>+<kbd>L</kbd> por exemplo, e encoste o dedo no
leitor quando quiser voltar.

- Se o leitor fica no botão de ligar, encoste **sem apertar**.
- Um dedo errado acende a tela e mostra um aviso. Depois de 5, aperte uma tecla e
  desbloqueie do jeito de sempre.
- Se o notebook suspendeu, acorde-o primeiro. Se o dedo já estiver no leitor, levante e
  encoste de novo.
- A senha continua funcionando. O primeiro login depois de ligar o notebook não muda.

## Atualizar

Rode de novo o comando de instalação.

## Remover

```sh
curl -fsSL https://github.com/oyogi/screen-off-fingerprint/releases/latest/download/install.sh | bash -s remove
```

Se o instalador não conseguir parar ou desativar o serviço, ele mantém os arquivos.
Confira `systemctl --user status screen-off-fingerprint` e tente remover de novo.

## Bom saber

- Ele é uma comodidade. Muitos leitores enxergam só uma parte pequena do dedo e podem ser
  enganados por um dedo falso.
- A tela de senha do GNOME não avisa mais que você pode usar o dedo, mas ele funciona ali
  também.
- O leitor fica ligado enquanto a tela está bloqueada. No notebook do teste, isso usa menos
  de 1% de um núcleo do processador.
- O teste foi feito com o GNOME 51 e o Fedora 45 num Samsung Galaxy Book3 360 (NP730QFG).
  Suspensão, botão de ligar e falhas do leitor foram testados numa máquina virtual, com um
  leitor simulado. No Ubuntu e no Arch Linux, só rodaram os testes automáticos. Tem outro
  notebook?
  [Conte como foi](https://github.com/oyogi/screen-off-fingerprint/issues/new?template=laptop.yml).

## Como funciona

O [`screen-off-fingerprint`](screen-off-fingerprint) é um programa curto em Python que
começa junto com a área de trabalho. Quando a tela bloqueia, ele pede ao fprintd, o serviço
de digitais do Linux, para esperar um dedo. Quando o fprintd reconhece o dedo, o programa
pede ao systemd para desbloquear a sua sessão, como faz o `loginctl unlock-session`. Ele
nunca vê a sua digital. [Mais sobre segurança](SECURITY.md).

Desde 2021 há um pedido para o GNOME
[fazer isso sozinho](https://gitlab.gnome.org/GNOME/gnome-shell/-/issues/4777). Quando isso
acontecer, você não vai mais precisar deste projeto.

[Contribuir](CONTRIBUTING.md) · [Acessibilidade](ACCESSIBILITY.md) · [Mudanças](CHANGELOG.md) · [MIT](LICENSE)

Sem vínculo com o Projeto GNOME.
